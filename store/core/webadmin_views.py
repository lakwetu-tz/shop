import csv
import json
from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, DecimalField, Max, Q, Sum
from django.db.models.functions import Coalesce
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from product.models import (
    Product, Category, Cart, Order, Slide, DealOfDay, BlogPost,
    NewsletterSubscriber, Reviews, Comment, promocode, offers, SiteConfig,
)
from .webadmin_forms import (
    ProductForm, CategoryForm, CouponForm, BlogForm, SlideForm,
    DealForm, OfferForm, SiteConfigForm, FeatureFormSet, ProductImageFormSet,
)


def staff_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not request.user.is_staff:
            messages.error(request, "Unauthorized access.")
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return wrapper


def wa_render(request, template, context=None):
    context = context or {}
    toasts = []
    for m in messages.get_messages(request):
        kind = {'success': 'success', 'error': 'error', 'danger': 'error',
                'warning': 'warning', 'info': 'info'}.get(m.level_tag, 'info')
        toasts.append({'kind': kind, 'text': str(m)})
    context['wa_messages_json'] = json.dumps(toasts)
    context['wa_active'] = wa_active(request)
    return render(request, template, context)


def wa_active(request):
    """Map the resolved url_name to a sidebar section key."""
    name = request.resolver_match.url_name if request.resolver_match else ''
    mapping = [
        ('webadmin', 'dashboard'),
        ('wa_product', 'products'),
        ('wa_category', 'categories'),
        ('wa_order', 'orders'),
        ('wa_customer', 'customers'),
        ('wa_coupon', 'coupons'),
        ('wa_blog', 'blog'),
        ('wa_slide', 'homepage'),
        ('wa_deal', 'homepage'),
        ('wa_offer', 'homepage'),
        ('wa_review', 'reviews'),
        ('wa_comment', 'comments'),
        ('wa_newsletter', 'newsletter'),
        ('wa_settings', 'settings'),
    ]
    for prefix, section in mapping:
        if name.startswith(prefix):
            return section
    return ''


def paginate(request, queryset, per_page=25):
    paginator = Paginator(queryset, per_page)
    return paginator.get_page(request.GET.get('page'))


def order_amount(order):
    """Display amount: prefer stored total, fall back to live computation."""
    if order.total:
        return order.total
    return Decimal(order.get_totals() or 0)


def ref_display(order):
    return order.order_id or f"#KMB-{order.pk:06d}"


# =====================================================================
# DASHBOARD
# =====================================================================
@staff_required
def dashboard(request):
    placed = Order.objects.filter(ordered=True)
    active_orders = placed.exclude(status=Order.STATUS_CANCELLED)
    revenue = sum(order_amount(o) for o in active_orders.iterator())
    low_stock = Product.objects.filter(stock__gte=1, stock__lte=5).count()
    out_of_stock = Product.objects.filter(stock=0).count()
    pending_reviews = Reviews.objects.filter(active=False).count()

    recent_orders = placed.select_related('user').order_by('-created')[:8]
    top_products = (Product.objects.filter(cart_item__purchase=True)
                    .annotate(sold=Sum('cart_item__quantity'))
                    .order_by('-sold')[:5])

    context = {
        'revenue': revenue,
        'orders_count': placed.count(),
        'pending_count': placed.filter(status=Order.STATUS_PENDING).count(),
        'customers_count': User.objects.count(),
        'products_count': Product.objects.count(),
        'low_stock_count': low_stock,
        'out_of_stock_count': out_of_stock,
        'pending_reviews_count': pending_reviews,
        'recent_orders': recent_orders,
        'top_products': top_products,
    }
    return wa_render(request, 'webadmin/dashboard.html', context)


@staff_required
def chart_data(request):
    days = int(request.GET.get('days', 30))
    days = min(max(days, 7), 365)
    since = timezone.now() - timezone.timedelta(days=days - 1)
    placed = Order.objects.filter(ordered=True, created__gte=since)

    day_map = {}
    for o in placed.iterator():
        key = o.created.date().isoformat()
        entry = day_map.setdefault(key, {'orders': 0, 'revenue': 0})
        entry['orders'] += 1
        if o.status != Order.STATUS_CANCELLED:
            entry['revenue'] += float(order_amount(o))

    labels, orders_series, revenue_series = [], [], []
    cursor = since.date()
    for _ in range(days):
        key = cursor.isoformat()
        labels.append(key)
        entry = day_map.get(key, {'orders': 0, 'revenue': 0})
        orders_series.append(entry['orders'])
        revenue_series.append(entry['revenue'])
        cursor += timezone.timedelta(days=1)

    return JsonResponse({'labels': labels, 'orders': orders_series, 'revenue': revenue_series})


@staff_required
def global_search(request):
    q = (request.GET.get('q') or '').strip()
    if len(q) < 2:
        return JsonResponse({'products': [], 'customers': [], 'orders': []})
    products = (Product.objects.filter(name__icontains=q)[:6]
                if q else Product.objects.none())
    customers = (User.objects.filter(Q(username__icontains=q) | Q(email__icontains=q) |
                                     Q(first_name__icontains=q) | Q(last_name__icontains=q))[:6]
                 if q else User.objects.none())
    orders = (Order.objects.filter(ordered=True, order_id__icontains=q)[:6]
              if q else Order.objects.none())

    def p_url(p): return f"/webadmin/products/{p.pk}/edit/"
    def c_url(c): return f"/webadmin/customers/{c.pk}/"
    def o_url(o): return f"/webadmin/orders/{o.pk}/"

    return JsonResponse({
        'products': [{'name': p.name, 'price': f"TZS {p.price:,}" if p.price else '—', 'url': p_url(p)} for p in products],
        'customers': [{'name': (c.get_full_name() or c.username), 'email': c.email, 'url': c_url(c)} for c in customers],
        'orders': [{'ref': ref_display(o), 'total': f"TZS {order_amount(o):,.0f}", 'url': o_url(o)} for o in orders],
    })


# =====================================================================
# PRODUCTS + CATEGORIES
# =====================================================================
@staff_required
def product_list(request):
    products = Product.objects.select_related('category').all()
    q = request.GET.get('q', '').strip()
    category = request.GET.get('category', '')
    stock = request.GET.get('stock', '')
    sort = request.GET.get('sort', '-id')

    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if category:
        products = products.filter(category_id=category)
    if stock == 'in':
        products = products.filter(stock__gt=5)
    elif stock == 'low':
        products = products.filter(stock__gte=1, stock__lte=5)
    elif stock == 'out':
        products = products.filter(stock=0)

    allowed_sort = {'name', '-name', 'price', '-price', 'stock', '-stock', '-id', 'id', '-hit'}
    if sort not in allowed_sort:
        sort = '-id'
    products = products.order_by(sort)

    page = paginate(request, products)
    context = {
        'products': page,
        'categories': Category.objects.all(),
        'q': q, 'category': category, 'stock': stock, 'sort': sort,
        'active_filters': bool(q or category or stock),
    }
    return wa_render(request, 'webadmin/products_list.html', context)


def _save_product_forms(request, product=None):
    form = ProductForm(request.POST, request.FILES, instance=product)
    feature_formset = FeatureFormSet(request.POST, instance=product if product else None)
    image_formset = ProductImageFormSet(request.POST, request.FILES, instance=product if product else None)
    valid = form.is_valid() and feature_formset.is_valid() and image_formset.is_valid()
    return form, feature_formset, image_formset, valid


@staff_required
def product_create(request):
    if request.method == 'POST':
        form, feature_formset, image_formset, valid = _save_product_forms(request)
        if valid:
            with transaction.atomic():
                product = form.save()
                feature_formset.instance = product
                image_formset.instance = product
                feature_formset.save()
                image_formset.save()
            messages.success(request, "Product created successfully.")
            return redirect('wa_products')
    else:
        form = ProductForm()
        feature_formset = FeatureFormSet()
        image_formset = ProductImageFormSet()
    context = {'form': form, 'feature_formset': feature_formset, 'image_formset': image_formset,
               'title': 'Create product', 'is_edit': False}
    return wa_render(request, 'webadmin/product_form.html', context)


@staff_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form, feature_formset, image_formset, valid = _save_product_forms(request, product)
        if valid:
            with transaction.atomic():
                form.save()
                feature_formset.save()
                image_formset.save()
            messages.success(request, "Product updated successfully.")
            return redirect('wa_products')
    else:
        form = ProductForm(instance=product)
        feature_formset = FeatureFormSet(instance=product)
        image_formset = ProductImageFormSet(instance=product)
    context = {'form': form, 'feature_formset': feature_formset, 'image_formset': image_formset,
               'product': product, 'title': f"Edit: {product.name}", 'is_edit': True}
    return wa_render(request, 'webadmin/product_form.html', context)


@staff_required
def product_detail(request, pk):
    product = get_object_or_404(Product.objects.select_related('category'), pk=pk)
    ordered_qty = (Cart.objects.filter(item=product, purchase=True)
                   .aggregate(total=Sum('quantity'))['total'] or 0)
    context = {'product': product, 'ordered_qty': ordered_qty}
    return wa_render(request, 'webadmin/product_detail.html', context)


@staff_required
@require_POST
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    historical = (Cart.objects.filter(item=product, purchase=True).exists()
                  or Order.objects.filter(ordered=True, orderitems__item=product).exists())
    if historical:
        messages.error(request, "This product is associated with historical orders and cannot be "
                                "permanently deleted. Remove it from sale by setting stock to 0.")
    else:
        product.delete()
        messages.success(request, f"Product \"{product.name}\" deleted.")
    return redirect('wa_products')


def _product_qs_with_filters(request, queryset=None):
    products = queryset if queryset is not None else Product.objects.select_related('category')
    q = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    stock = request.GET.get('stock', '').strip()
    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if category:
        products = products.filter(category_id=category)
    if stock == 'in':
        products = products.filter(stock__gt=0)
    elif stock == 'low':
        products = products.filter(stock__lte=5, stock__gt=0)
    elif stock == 'out':
        products = products.filter(stock__lte=0)
    return products


def product_export_csv(request):
    """CSV export honoring the same filters as product_list; export selected ids if provided."""
    products = _product_qs_with_filters(request)
    ids = request.GET.get('ids') or request.POST.get('ids')
    if ids:
        products = products.filter(id__in=[i for i in ids.split(',') if i.isdigit()])

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="products.csv"'
    writer = csv.writer(response)
    writer.writerow(['name', 'slug', 'category', 'price', 'old_price', 'discount', 'stock', 'description'])
    for p in products.order_by('id'):
        writer.writerow([p.name, p.slug, p.category.title if p.category else '', p.price, p.old_price, p.discount, p.stock, p.description])
    return response


@require_POST
def product_bulk(request):
    action = request.POST.get('action', '')
    ids = [i for i in request.POST.get('ids', '').split(',') if i.isdigit()]
    if not ids:
        messages.warning(request, "No items selected.")
        return redirect('wa_products')
    if action == 'delete':
        targets = Product.objects.filter(id__in=ids)
        kept, removed = [], 0
        for p in targets:
            if Cart.objects.filter(item=p, purchase=True).exists() or Order.objects.filter(
                    ordered=True, orderitems__item=p).exists():
                kept.append(str(p.pk))
            else:
                p.delete()
                removed += 1
        if removed:
            messages.success(request, f"{removed} product(s) deleted.")
        if kept:
            messages.warning(request, f"{len(kept)} product(s) have order history and were kept.")
    elif action == 'export':
        return product_export_csv(request)
    else:
        messages.error(request, "Unknown bulk action.")
    return redirect('wa_products')


@staff_required
def category_list(request):
    categories = Category.objects.annotate(product_count=Count('product')).order_by('title', 'id')
    page = paginate(request, categories)
    return wa_render(request, 'webadmin/categories.html', {'categories': page})


@staff_required
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Category created.")
            return redirect('wa_categories')
    else:
        form = CategoryForm()
    return wa_render(request, 'webadmin/category_form.html', {'form': form, 'title': 'Create category'})


@staff_required
def category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, "Category updated.")
            return redirect('wa_categories')
    else:
        form = CategoryForm(instance=category)
    return wa_render(request, 'webadmin/category_form.html', {'form': form, 'title': f"Edit: {category.title}"})


@staff_required
@require_POST
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    count = category.product_set.count()
    if count:
        messages.error(request, f"This category has {count} product(s). Reassign or delete them "
                                "before deleting the category.")
    else:
        category.delete()
        messages.success(request, f"Category \"{category.title}\" deleted.")
    return redirect('wa_categories')


# =====================================================================
# ORDERS
# =====================================================================
@staff_required
def order_list(request):
    orders = Order.objects.filter(ordered=True).select_related('user').prefetch_related('orderitems')
    status = request.GET.get('status', '')
    payment = request.GET.get('payment', '')
    q = request.GET.get('q', '').strip()
    if status:
        orders = orders.filter(status=status)
    if payment:
        orders = orders.filter(payment_method=payment)
    if q:
        orders = orders.filter(Q(order_id__icontains=q) | Q(full_name__icontains=q) |
                               Q(emailAddress__icontains=q) | Q(user__username__icontains=q))

    sort = request.GET.get('sort', '-created')
    if sort not in {'created', '-created', 'total', '-total', 'full_name', '-full_name', 'status', '-status'}:
        sort = '-created'
    orders = orders.order_by(sort)

    page = paginate(request, orders)
    context = {
        'orders': page,
        'status': status,
        'payment': payment,
        'q': q,
        'sort': sort,
        'status_choices': Order.STATUS_CHOICES,
        'payment_choices': Order.PAYMENT_CHOICES,
        'active_filters': bool(status or payment or q),
        'filter_base': list(request.GET.items()),
    }
    return wa_render(request, 'webadmin/orders_list.html', context)


@staff_required
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.select_related('user'), pk=pk, ordered=True)
    items = order.orderitems.filter(purchase=True).select_related('item__category')
    status_labels = dict(Order.STATUS_CHOICES)
    context = {
        'order': order,
        'ref': ref_display(order),
        'items': items,
        'subtotal': sum(i.get_total() for i in items),
        'transitions': [(s, status_labels[s]) for s in Order.ALLOWED_TRANSITIONS.get(order.status, ())],
    }
    return wa_render(request, 'webadmin/order_detail.html', context)


@staff_required
@require_POST
def order_update_status(request, pk):
    order = get_object_or_404(Order, pk=pk, ordered=True)
    new_status = request.POST.get('status', '')
    valid_statuses = [s for s, _ in Order.STATUS_CHOICES]
    if new_status not in valid_statuses:
        messages.error(request, "Invalid status value.")
        return redirect('wa_order_detail', pk=order.pk)

    if not order.can_transition_to(new_status):
        messages.error(request, f"Invalid transition from {order.get_status_display()} to "
                                f"{dict(Order.STATUS_CHOICES)[new_status]}.")
        return redirect('wa_order_detail', pk=order.pk)

    with transaction.atomic():
        order.status = new_status
        order.save(update_fields=['status'])
        if new_status == Order.STATUS_CANCELLED:
            # Restock exactly once: CANCELLED is terminal so a re-cancel is impossible.
            for cart in order.orderitems.filter(purchase=True).select_related('item'):
                if cart.item is not None:
                    cart.item.stock += cart.quantity
                    cart.item.save(update_fields=['stock'])

    messages.success(request, f"Order {ref_display(order)} is now {dict(Order.STATUS_CHOICES)[new_status]}.")
    return redirect('wa_order_detail', pk=order.pk)


def _order_qs_with_filters(request, queryset=None):
    orders = queryset if queryset is not None else Order.objects.filter(ordered=True)
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    payment = request.GET.get('payment', '').strip()
    if q:
        orders = orders.filter(Q(order_id__icontains=q) | Q(full_name__icontains=q) |
                               Q(emailAddress__icontains=q) | Q(user__username__icontains=q))
    if status:
        orders = orders.filter(status=status)
    if payment:
        orders = orders.filter(payment_method=payment)
    return orders


def order_export_csv(request):
    orders = _order_qs_with_filters(request).select_related('user')
    ids = request.GET.get('ids') or request.POST.get('ids')
    if ids:
        orders = orders.filter(id__in=[i for i in ids.split(',') if i.isdigit()])
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="orders.csv"'
    writer = csv.writer(response)
    writer.writerow(['order_id', 'customer', 'email', 'date', 'total', 'status', 'payment_method'])
    for o in orders.order_by('-created'):
        writer.writerow([
            o.order_id or o.pk,
            o.full_name or o.user.get_full_name() or o.user.username,
            o.user.email,
            o.created.strftime('%Y-%m-%d %H:%M'),
            o.total,
            o.get_status_display(),
            o.get_payment_method_display(),
        ])
    return response


@require_POST
def order_bulk(request):
    action = request.POST.get('action', '')
    ids = [i for i in request.POST.get('ids', '').split(',') if i.isdigit()]
    if not ids:
        messages.warning(request, "No items selected.")
        return redirect('wa_orders')
    if action == 'export':
        return order_export_csv(request)
    if action == 'status':
        new_status = request.POST.get('status', '').strip()
        valid = {s for s, _ in Order.STATUS_CHOICES}
        if new_status not in valid:
            messages.error(request, "Invalid status value.")
        else:
            Order.objects.filter(id__in=ids).update(status=new_status)
            messages.success(request, "%s order(s) moved to %s." % (
                len(ids), dict(Order.STATUS_CHOICES)[new_status]))
        return redirect('wa_orders')
    messages.error(request, "Unknown bulk action.")
    return redirect('wa_orders')


# =====================================================================
# CUSTOMERS + COUPONS
# =====================================================================
@staff_required
def customer_list(request):
    users = (User.objects
             .annotate(placed_count=Count('order', filter=Q(order__ordered=True)),
                       placed_total=Coalesce(Sum('order__total', filter=Q(order__ordered=True) &
                                        ~Q(order__status=Order.STATUS_CANCELLED)), 0,
                    output_field=DecimalField()),
                       last_order_date=Max('order__created', filter=Q(order__ordered=True)))
             .order_by('-date_joined'))
    q = request.GET.get('q', '').strip()
    if q:
        users = users.filter(Q(username__icontains=q) | Q(email__icontains=q) |
                             Q(first_name__icontains=q) | Q(last_name__icontains=q))
    sort = request.GET.get('sort', '-date_joined')
    allowed = {'date_joined', '-date_joined', 'placed_count', '-placed_count',
               'placed_total', '-placed_total', 'last_order_date', '-last_order_date'}
    if sort not in allowed:
        sort = '-date_joined'
    users = users.order_by(sort)
    page = paginate(request, users)

    month_ago = timezone.now() - timezone.timedelta(days=30)
    for u in page.object_list:
        if u.placed_total >= 500000 or u.placed_count >= 5:
            u.segment = 'VIP'
        elif u.placed_count > 0:
            u.segment = 'Active'
        elif u.date_joined >= month_ago:
            u.segment = 'New'
        else:
            u.segment = 'Viewer'

    return wa_render(request, 'webadmin/customers_list.html', {
        'customers': page,
        'q': q,
        'sort': sort,
        'active_filters': bool(q),
        'filter_base': list(request.GET.items()),
    })


@staff_required
def customer_export_csv(request):
    users = User.objects
    q = request.GET.get('q', '').strip()
    if q:
        users = users.filter(Q(username__icontains=q) | Q(email__icontains=q) |
                             Q(first_name__icontains=q) | Q(last_name__icontains=q))
    users = users.annotate(
        placed_count=Count('order', filter=Q(order__ordered=True)),
        placed_total=Coalesce(Sum('order__total', filter=Q(order__ordered=True) &
                                 ~Q(order__status=Order.STATUS_CANCELLED)), 0,
                              output_field=DecimalField()),
    )
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="customers.csv"'
    writer = csv.writer(response)
    writer.writerow(['name', 'email', 'username', 'joined', 'orders', 'total_spent'])
    for u in users.order_by('-date_joined'):
        writer.writerow([u.get_full_name() or u.username, u.email, u.username,
                         u.date_joined.strftime('%Y-%m-%d'), u.placed_count, u.placed_total])
    return response


@staff_required
def customer_detail(request, pk):
    customer = get_object_or_404(User, pk=pk)
    orders = (Order.objects.filter(user=customer, ordered=True)
              .order_by('-created').select_related('user'))
    active_orders = orders.exclude(status=Order.STATUS_CANCELLED)
    total_spent = sum(order_amount(o) for o in active_orders.iterator())
    context = {
        'customer': customer,
        'orders': orders,
        'orders_count': orders.count(),
        'total_spent': total_spent,
        'last_order': orders.first(),
    }
    return wa_render(request, 'webadmin/customer_detail.html', context)


@staff_required
def coupon_list(request):
    coupons = promocode.objects.all().order_by('-id')
    q = request.GET.get('q', '').strip()
    if q:
        coupons = coupons.filter(code__icontains=q)
    page = paginate(request, coupons)
    now = timezone.now()
    return wa_render(request, 'webadmin/coupons.html', {'coupons': page, 'q': q, 'now': now})


def _coupon_form(request, coupon=None):
    if request.method == 'POST':
        form = CouponForm(request.POST, instance=coupon)
        if form.is_valid():
            form.save()
            messages.success(request, "Coupon saved.")
            return redirect('wa_coupons')
    else:
        form = CouponForm(instance=coupon)
    return form


@staff_required
def coupon_create(request):
    form = _coupon_form(request)
    return wa_render(request, 'webadmin/coupon_form.html', {'form': form, 'title': 'Create coupon'})


@staff_required
def coupon_edit(request, pk):
    coupon = get_object_or_404(promocode, pk=pk)
    form = _coupon_form(request, coupon)
    return wa_render(request, 'webadmin/coupon_form.html', {'form': form, 'title': f"Edit: {coupon.code}"})


@staff_required
@require_POST
def coupon_delete(request, pk):
    coupon = get_object_or_404(promocode, pk=pk)
    coupon.delete()
    messages.success(request, f"Coupon \"{coupon.code}\" deleted.")
    return redirect('wa_coupons')


# =====================================================================
# CONTENT: BLOG, HOMEPAGE (slides / deals / offers)
# =====================================================================
@staff_required
def blog_list(request):
    posts = BlogPost.objects.all().order_by('-created')
    q = request.GET.get('q', '').strip()
    if q:
        posts = posts.filter(Q(title__icontains=q) | Q(excerpt__icontains=q))
    page = paginate(request, posts)
    return wa_render(request, 'webadmin/blog_list.html', {'posts': page, 'q': q})


def _blog_form(request, post=None):
    if request.method == 'POST':
        form = BlogForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, "Blog post saved.")
            return redirect('wa_blog')
    else:
        form = BlogForm(instance=post)
    return form


@staff_required
def blog_create(request):
    form = _blog_form(request)
    return wa_render(request, 'webadmin/blog_form.html', {'form': form, 'title': 'Create blog post'})


@staff_required
def blog_edit(request, pk):
    post = get_object_or_404(BlogPost, pk=pk)
    form = _blog_form(request, post)
    return wa_render(request, 'webadmin/blog_form.html', {'form': form, 'title': f"Edit: {post.title}"})


@staff_required
@require_POST
def blog_delete(request, pk):
    post = get_object_or_404(BlogPost, pk=pk)
    post.delete()
    messages.success(request, f"Blog post \"{post.title}\" deleted.")
    return redirect('wa_blog')


def _content_crud(model, form_cls, template, list_name, title, request, pk=None):
    obj = get_object_or_404(model, pk=pk) if pk else None
    if request.method == 'POST':
        form = form_cls(request.POST, request.FILES, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, f"{title} saved.")
            return redirect(list_name)
    else:
        form = form_cls(instance=obj)
    return form


@staff_required
def slide_list(request):
    slides = Slide.objects.all().order_by('order', 'id')
    return wa_render(request, 'webadmin/slides.html', {'slides': slides})


@staff_required
def slide_create(request):
    form = _content_crud(Slide, SlideForm, None, 'wa_slides', 'Slide', request)
    if isinstance(form, SlideForm):
        return wa_render(request, 'webadmin/slide_form.html', {'form': form, 'title': 'Create slide'})
    return form


@staff_required
def slide_edit(request, pk):
    form = _content_crud(Slide, SlideForm, None, 'wa_slides', 'Slide', request, pk)
    if isinstance(form, SlideForm):
        slide = get_object_or_404(Slide, pk=pk)
        return wa_render(request, 'webadmin/slide_form.html', {'form': form, 'title': f"Edit: {slide.title}"})
    return form


@staff_required
@require_POST
def slide_delete(request, pk):
    obj = get_object_or_404(Slide, pk=pk)
    obj.delete()
    messages.success(request, "Slide deleted.")
    return redirect('wa_slides')


@staff_required
def deal_list(request):
    deals = DealOfDay.objects.select_related('product').all()
    return wa_render(request, 'webadmin/deals.html', {'deals': deals, 'now': timezone.now()})


@staff_required
def deal_create(request):
    form = _content_crud(DealOfDay, DealForm, None, 'wa_deals', 'Deal', request)
    if isinstance(form, DealForm):
        return wa_render(request, 'webadmin/deal_form.html', {'form': form, 'title': 'Create deal'})
    return form


@staff_required
def deal_edit(request, pk):
    form = _content_crud(DealOfDay, DealForm, None, 'wa_deals', 'Deal', request, pk)
    if isinstance(form, DealForm):
        deal = get_object_or_404(DealOfDay, pk=pk)
        return wa_render(request, 'webadmin/deal_form.html', {'form': form, 'title': f"Edit deal: {deal.product.name}"})
    return form


@staff_required
@require_POST
def deal_delete(request, pk):
    obj = get_object_or_404(DealOfDay, pk=pk)
    obj.delete()
    messages.success(request, "Deal deleted.")
    return redirect('wa_deals')


@staff_required
def offer_list(request):
    return wa_render(request, 'webadmin/offers.html', {'offers': offers.objects.all().order_by('-id')})


@staff_required
def offer_create(request):
    form = _content_crud(offers, OfferForm, None, 'wa_offers', 'Offer', request)
    if isinstance(form, OfferForm):
        return wa_render(request, 'webadmin/offer_form.html', {'form': form, 'title': 'Create offer'})
    return form


@staff_required
def offer_edit(request, pk):
    form = _content_crud(offers, OfferForm, None, 'wa_offers', 'Offer', request, pk)
    if isinstance(form, OfferForm):
        obj = get_object_or_404(offers, pk=pk)
        return wa_render(request, 'webadmin/offer_form.html', {'form': form, 'title': f"Edit: {obj.title}"})
    return form


@staff_required
@require_POST
def offer_delete(request, pk):
    obj = get_object_or_404(offers, pk=pk)
    obj.delete()
    messages.success(request, "Offer deleted.")
    return redirect('wa_offers')


# =====================================================================
# COMMUNITY + NEWSLETTER
# =====================================================================
@staff_required
def review_list(request):
    reviews = Reviews.objects.select_related('product', 'user').order_by('-created')
    status = request.GET.get('status', '')
    q = request.GET.get('q', '').strip()
    if status == 'active':
        reviews = reviews.filter(active=True)
    elif status == 'inactive':
        reviews = reviews.filter(active=False)
    if q:
        reviews = reviews.filter(Q(product__name__icontains=q) | Q(content__icontains=q) |
                                 Q(user__username__icontains=q))
    page = paginate(request, reviews)
    return wa_render(request, 'webadmin/reviews.html', {'reviews': page, 'status': status, 'q': q})


@staff_required
@require_POST
def review_toggle(request, pk):
    review = get_object_or_404(Reviews, pk=pk)
    review.active = not review.active
    review.save(update_fields=['active'])
    state = "approved" if review.active else "hidden"
    messages.success(request, f"Review marked as {state}.")
    return redirect(request.META.get('HTTP_REFERER') or 'wa_reviews')


@staff_required
@require_POST
def review_delete(request, pk):
    review = get_object_or_404(Reviews, pk=pk)
    review.delete()
    messages.success(request, "Review deleted.")
    return redirect('wa_reviews')


@staff_required
def comment_list(request):
    comments = Comment.objects.select_related('product').order_by('-created_on')
    q = request.GET.get('q', '').strip()
    if q:
        comments = comments.filter(Q(body__icontains=q) | Q(name__icontains=q) |
                                   Q(product__name__icontains=q))
    page = paginate(request, comments)
    return wa_render(request, 'webadmin/comments.html', {'comments': page, 'q': q})


@staff_required
@require_POST
def comment_delete(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    comment.delete()
    messages.success(request, "Comment deleted.")
    return redirect('wa_comments')


@staff_required
def newsletter_list(request):
    subs = NewsletterSubscriber.objects.all().order_by('-created')
    q = request.GET.get('q', '').strip()
    if q:
        subs = subs.filter(email__icontains=q)
    page = paginate(request, subs)
    return wa_render(request, 'webadmin/newsletter.html', {'subscribers': page, 'q': q})


@staff_required
def newsletter_export(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="newsletter-subscribers.csv"'
    writer = csv.writer(response)
    writer.writerow(['email', 'subscribed_on'])
    for sub in NewsletterSubscriber.objects.all().order_by('-created'):
        writer.writerow([sub.email, sub.created.isoformat()])
    return response


# =====================================================================
# SETTINGS
# =====================================================================
@staff_required
def settings_edit(request):
    config = SiteConfig.get_config()
    if request.method == 'POST':
        form = SiteConfigForm(request.POST, instance=config)
        if form.is_valid():
            form.save()
            messages.success(request, "Settings saved.")
            return redirect('wa_settings')
    else:
        form = SiteConfigForm(instance=config)
    return wa_render(request, 'webadmin/settings.html', {'form': form})
