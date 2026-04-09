from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from product.models import *
from django.contrib import messages
from django.contrib.auth.decorators import login_required


# Create your views here.
def home(request):
    products = Product.objects.all().order_by('-hit')[:8]
    context = {'products': products}
    return render(request, 'core/index.html', context)

def shop(request):
    products = Product.objects.all()
    categories = Category.objects.all()
    context = {'products': products, 'categories': categories}
    return render(request, 'core/shop.html', context)

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    # Increment hit count
    product.hit += 1
    product.save()
    return render(request, 'core/product_detail.html', {'product': product})

def search(request):
    query = request.GET.get('search')
    if query:
        totalposts = Product.objects.filter(name__icontains=query)
    else:
        totalposts = []
    context = {'totalposts': totalposts, 'search': query}
    return render(request, 'core/search.html', context)

@login_required
def add_to_cart(request, id):
    product = get_object_or_404(Product, id=id)
    order_item, created = Cart.objects.get_or_create(item=product, user=request.user, purchase=False)
    order_qs = Order.objects.filter(user=request.user, ordered=False)

    if order_qs.exists():
        order = order_qs[0]
        if order.orderitems.filter(item__id=product.id).exists():
            # If item already in cart, increment quantity
            order_item.quantity += 1
            order_item.save()
            messages.success(request, "Product quantity updated.")
            return redirect('cart')
        else:
            order.orderitems.add(order_item)
            messages.success(request, "Product added to your cart.")
            return redirect('cart')
    else:
        order = Order.objects.create(user=request.user)
        order.orderitems.add(order_item)
        messages.success(request, "Product added to your cart.")
        return redirect('cart')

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
def checkout(request):
    orders = Order.objects.filter(user=request.user, ordered=False)
    if orders.exists():
        order = orders.first()
        return render(request, 'core/checkout.html', {'order': order})
    return redirect('home')

def contact(request):
    return render(request, 'core/contact.html')

@login_required
def webadmin(request):
    if not request.user.is_staff:
        messages.error(request, "Unauthorized access.")
        return redirect('home')
    return render(request, 'webadmin/index.html')
