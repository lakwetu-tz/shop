from product.models import Cart, Order

def cart_count(request):
    if request.user.is_authenticated:
        order_qs = Order.objects.filter(user=request.user, ordered=False)
        if order_qs.exists():
            order = order_qs[0]
            # Sum up quantities of all items in the active order
            count = sum(item.quantity for item in order.orderitems.all())
            return {'cart_count': count}
    return {'cart_count': 0}
