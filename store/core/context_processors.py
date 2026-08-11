from product.models import Cart, Order, Category, SiteConfig

def cart_count(request):
    if request.user.is_authenticated:
        order_qs = Order.objects.filter(user=request.user, ordered=False)
        if order_qs.exists():
            order = order_qs[0]
            count = sum(item.quantity for item in order.orderitems.all())
            return {'cart_count': count}
    return {'cart_count': 0}

def categories_processor(request):
    return {
        'all_categories': Category.objects.all()
    }

def site_config_processor(request):
    return {
        'site_config': SiteConfig.get_config()
    }
