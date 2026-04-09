from . import views
from django.urls import path

urlpatterns = [
    path('', views.home, name="home"),
    path('shop/', views.shop, name="shop"),
    path('product/<slug:slug>/', views.product_detail, name="product_detail"),
    path('cart/', views.cart_view, name="cart"),
    path('add-to-cart/<int:id>/', views.add_to_cart, name="add-to-cart"),
    path('remove-from-cart/<int:id>/', views.remove_from_cart, name="remove-from-cart"),
    path('contact/', views.contact, name="contact"),
    path('checkout/', views.checkout, name="checkout"),
    path('search/', views.search, name="search"),

    # admin routes
    path('webadmin/', views.webadmin, name="webadmin")
]
