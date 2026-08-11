from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.home, name="home"),
    path('shop/', views.shop, name="shop"),
    path('product/<slug:slug>/', views.product_detail, name="product_detail"),
    path('product/quick-view/<int:id>/', views.quick_view, name="quick_view"),
    path('cart/', views.cart_view, name="cart"),
    path('add-to-cart/<int:id>/', views.add_to_cart, name="add-to-cart"),
    path('remove-from-cart/<int:id>/', views.remove_from_cart, name="remove-from-cart"),
    path('update-cart/<int:id>/', views.update_cart_quantity, name="update-cart"),
    path('contact/', views.contact, name="contact"),
    path('checkout/', views.checkout, name="checkout"),
    path('order/confirmation/<int:order_id>/', views.order_confirmation, name="order-confirmation"),
    path('search/', views.search, name="search"),
    path('newsletter/', views.newsletter_subscribe, name="newsletter"),
    path('blog/', views.blog_list, name="blog"),
    path('blog/<slug:slug>/', views.blog_detail, name="blog_detail"),

    # webadmin routes
    path('webadmin/', include('core.webadmin_urls')),
]
