from decimal import Decimal
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Sum, Q
from django.utils import timezone
from product.models import (Product, Category, Cart, Order, Slide, DealOfDay,
                            BlogPost, NewsletterSubscriber)


def home(request):
    trending = Product.objects.all().order_by('-hit')[:8]
    on_sale = (Product.objects.filter(Q(old_price__isnull=False) | Q(discount__gt=0))
               .order_by('-discount', '-hit')[:4])
    top_viewed = Product.objects.all().order_by('-hit')[:4]
    best_sellers = (Product.objects.filter(cart_item__purchase=True)
                    .annotate(sold=Sum('cart_item__quantity'))
                    .order_by('-sold', '-hit')[:4])
    if not best_sellers:
        best_sellers = Product.objects.all().order_by('-hit')[:4]
    slides = Slide.objects.filter(active=True)
    deal = DealOfDay.objects.filter(active=True).select_related('product').first()
    categories = list(Category.objects.filter(product__isnull=False).distinct())
    cat_products = {}
    for product in Product.objects.filter(category__in=categories).order_by('-hit').iterator():
        cat_products.setdefault(product.category_id, [])
        if len(cat_products[product.category_id]) < 8:
            cat_products[product.category_id].append(product)
    posts = BlogPost.objects.filter(active=True)[:3]
    context = {
        'trending': trending,
        'on_sale': on_sale,
        'top_viewed': top_viewed,
        'best_sellers': best_sellers,
        'slides': slides,
        'deal': deal,
        'categories': categories,
        'cat_products': cat_products,
        'posts': posts,
    }
    return render(request, 'core/index.html', context)


def shop(request):
    products = Product.objects.all()
    category_slug = request.GET.get('category')
    min_price = request.GET.get('min')
    max_price = request.GET.get('max')
    if category_slug:
        products = products.filter(category__slug=category_slug)
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)
    products = products.order_by('name')
    paginator = Paginator(products, 12)
    page = request.GET.get('page')
    products_page = paginator.get_page(page)
    categories = Category.objects.all()
    context = {
        'products': products_page,
        'categories': categories,
        'selected_category': category_slug,
        'min_price': min_price,
        'max_price': max_price,
    }
    return render(request, 'core/shop.html', context)


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    product.hit += 1
    product.save(update_fields=['hit'])

    related_products = Product.objects.filter(category=product.category).exclude(id=product.id)[:4]
    features = product.features.all()
    reviews = product.reviews.filter(active=True)

    context = {
        'product': product,
        'related_products': related_products,
        'features': features,
        'reviews': reviews,
        'review_count': reviews.count(),
    }
    return render(request, 'core/product_detail.html', context)


def search(request):
    query = request.GET.get('search')
    if query:
        totalposts = Product.objects.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(category__title__icontains=query)
        )
    else:
        totalposts = Product.objects.none()
    context = {'totalposts': totalposts, 'search': query}
    return render(request, 'core/search.html', context)


@login_required
@require_POST
def add_to_cart(request, id):
    product = get_object_or_404(Product, id=id)
    quantity = int(request.POST.get('quantity', 1) or 1)
    quantity = max(1, quantity)
    if product.stock:
        quantity = min(quantity, product.stock)

    order_qs = Order.objects.filter(user=request.user, ordered=False)
    order_item, created = Cart.objects.get_or_create(
        item=product, user=request.user, purchase=False,
        defaults={'quantity': quantity}
    )
    if not created:
        order_item.quantity += quantity
        if product.stock:
            order_item.quantity = min(order_item.quantity, product.stock)
        order_item.save()

    if order_qs.exists():
        order = order_qs[0]
        if not order.orderitems.filter(item__id=product.id).exists():
            order.orderitems.add(order_item)
        messages.success(request, "Product added to your cart.")
    else:
        order = Order.objects.create(user=request.user)
        order.orderitems.add(order_item)
        messages.success(request, "Product added to your cart.")
    return redirect(request.META.get('HTTP_REFERER') or 'cart')


@login_required
def cart_view(request):
    carts = Cart.objects.filter(user=request.user, purchase=False)
    orders = Order.objects.filter(user=request.user, ordered=False)
    if carts.exists() and orders.exists():
        order = orders.first()
        return render(request, 'core/cart.html', context={'carts': carts, 'orders': orders, 'order': order})
    else:
        messages.warning(request, "You don't have any items in your cart")
        return redirect('home')


@login_required
@require_POST
def remove_from_cart(request, id):
    item = get_object_or_404(Product, id=id)
    order_qs = Order.objects.filter(user=request.user, ordered=False)
    if order_qs.exists():
        order = order_qs[0]
        if order.orderitems.filter(item__id=item.id).exists():
            order_item = Cart.objects.filter(item=item, user=request.user, purchase=False).first()
            order.orderitems.remove(order_item)
            order_item.delete()
            messages.warning(request, "Product removed from your cart")
            return redirect("cart")
        else:
            messages.info(request, "Item not in your cart")
            return redirect("cart")
    else:
        messages.info(request, "You don't have an active order")
        return redirect("home")


@login_required
@require_POST
def update_cart_quantity(request, id):
    cart = get_object_or_404(Cart, id=id, user=request.user, purchase=False)
    try:
        quantity = int(request.POST.get('quantity', cart.quantity))
    except (TypeError, ValueError):
        quantity = cart.quantity
    if quantity <= 0:
        cart.delete()
        messages.info(request, "Item removed from your cart")
    else:
        if cart.item.stock:
            quantity = min(quantity, cart.item.stock)
        cart.quantity = quantity
        cart.save()
        messages.success(request, "Cart updated.")
    return redirect('cart')


@login_required
def checkout(request):
    order = Order.objects.filter(user=request.user, ordered=False).first()
    if not order:
        messages.info(request, "Your cart is empty.")
        return redirect('cart')
    items = order.orderitems.filter(purchase=False).select_related('item')
    if not items.exists():
        messages.warning(request, "You don't have any items in your cart.")
        return redirect('cart')

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        country = request.POST.get('country_name', '').strip()
        city = request.POST.get('city', '').strip()
        address = request.POST.get('address', '').strip()
        payment_method = request.POST.get('payment_method', '').strip()

        errors = []
        if not first_name or not last_name:
            errors.append("First and last name are required.")
        if not email:
            errors.append("Email address is required.")
        if not phone:
            errors.append("Phone number is required.")
        if not address:
            errors.append("Delivery address is required.")
        if payment_method not in dict(Order.PAYMENT_CHOICES):
            errors.append("Choose a payment method.")

        if not errors:
            try:
                with transaction.atomic():
                    if order.ordered:
                        messages.success(request, "This order was already placed.")
                        return redirect('order-confirmation', order_id=order.pk)
                    for cart in items:
                        if cart.item.stock is not None and cart.item.stock < cart.quantity:
                            raise ValueError(
                                f"Only {cart.item.stock} in stock for {cart.item.name}. "
                                f"You requested {cart.quantity}.")
                    for cart in items:
                        product = cart.item
                        cart.purchase = True
                        cart.save(update_fields=['purchase'])
                        if product.stock is not None:
                            product.stock = product.stock - cart.quantity
                            product.save(update_fields=['stock'])
                    order.full_name = f"{first_name} {last_name}"
                    order.emailAddress = email
                    order.phone = phone
                    order.address = address
                    order.city = city
                    order.country = country
                    order.payment_method = payment_method
                    order.status = Order.STATUS_PENDING
                    order.total = Decimal(order.get_totals() or 0)
                    order.ordered = True
                    if not order.order_id:
                        order.order_id = f"KMB-{timezone.localdate():%Y%m%d}-{order.pk}"
                    order.save()
                messages.success(request, "Your order has been placed.")
                return redirect('order-confirmation', order_id=order.pk)
            except ValueError as exc:
                messages.error(request, str(exc))
            except Exception:
                messages.error(request, "Unable to place your order. Please try again.")
        else:
            for err in errors:
                messages.error(request, err)
        return redirect('checkout')

    context = {'order': order, 'items': items}
    return render(request, 'core/checkout.html', context)


@login_required
def order_confirmation(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user, ordered=True)
    items = order.orderitems.filter(purchase=True).select_related('item')
    context = {
        'order': order,
        'items': items,
        'subtotal': sum(i.get_total() for i in items),
        'ref': order.order_id or f"#KMB-{order.pk:06d}",
    }
    return render(request, 'core/order_confirmation.html', context)


def contact(request):
    return render(request, 'core/contact.html')


def newsletter_subscribe(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        if email:
            _, created = NewsletterSubscriber.objects.get_or_create(email=email)
            if created:
                messages.success(request, "Thank you for subscribing to our newsletter!")
            else:
                messages.info(request, "You are already subscribed.")
        else:
            messages.error(request, "Please enter a valid email address.")
    return redirect(request.META.get('HTTP_REFERER') or 'home')


def blog_list(request):
    posts = BlogPost.objects.filter(active=True)
    return render(request, 'core/blog.html', {'posts': posts})


def blog_detail(request, slug):
    post = get_object_or_404(BlogPost, slug=slug, active=True)
    return render(request, 'core/blog_detail.html', {'post': post})


def quick_view(request, id):
    product = get_object_or_404(Product, id=id)
    data = {
        'id': product.id,
        'name': product.name,
        'price': product.price,
        'old_price': product.old_price,
        'image': product.image.url if product.image else '',
        'description': product.description[:250],
        'slug': product.slug,
        'stock': product.stock,
    }
    return JsonResponse(data)
