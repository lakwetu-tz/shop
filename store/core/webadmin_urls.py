from django.urls import path
from . import webadmin_views as v

urlpatterns = [
    path('', v.dashboard, name='webadmin'),
    path('chart-data/', v.chart_data, name='wa_chart_data'),
    path('search/', v.global_search, name='wa_search'),

    # Catalog
    path('products/', v.product_list, name='wa_products'),
    path('products/export/', v.product_export_csv, name='wa_products_export'),
    path('products/bulk/', v.product_bulk, name='wa_products_bulk'),
    path('products/new/', v.product_create, name='wa_product_create'),
    path('products/<int:pk>/', v.product_detail, name='wa_product_detail'),
    path('products/<int:pk>/edit/', v.product_edit, name='wa_product_edit'),
    path('products/<int:pk>/delete/', v.product_delete, name='wa_product_delete'),
    path('categories/', v.category_list, name='wa_categories'),
    path('categories/new/', v.category_create, name='wa_category_create'),
    path('categories/<int:pk>/edit/', v.category_edit, name='wa_category_edit'),
    path('categories/<int:pk>/delete/', v.category_delete, name='wa_category_delete'),

    # Sales
    path('orders/', v.order_list, name='wa_orders'),
    path('orders/export/', v.order_export_csv, name='wa_orders_export'),
    path('orders/bulk/', v.order_bulk, name='wa_orders_bulk'),
    path('orders/<int:pk>/', v.order_detail, name='wa_order_detail'),
    path('orders/<int:pk>/status/', v.order_update_status, name='wa_order_status'),
    path('customers/', v.customer_list, name='wa_customers'),
    path('customers/export/', v.customer_export_csv, name='wa_customers_export'),
    path('customers/<int:pk>/', v.customer_detail, name='wa_customer_detail'),
    path('coupons/', v.coupon_list, name='wa_coupons'),
    path('coupons/new/', v.coupon_create, name='wa_coupon_create'),
    path('coupons/<int:pk>/edit/', v.coupon_edit, name='wa_coupon_edit'),
    path('coupons/<int:pk>/delete/', v.coupon_delete, name='wa_coupon_delete'),

    # Content
    path('blog/', v.blog_list, name='wa_blog'),
    path('blog/new/', v.blog_create, name='wa_blog_create'),
    path('blog/<int:pk>/edit/', v.blog_edit, name='wa_blog_edit'),
    path('blog/<int:pk>/delete/', v.blog_delete, name='wa_blog_delete'),
    path('homepage/slides/', v.slide_list, name='wa_slides'),
    path('homepage/slides/new/', v.slide_create, name='wa_slide_create'),
    path('homepage/slides/<int:pk>/edit/', v.slide_edit, name='wa_slide_edit'),
    path('homepage/slides/<int:pk>/delete/', v.slide_delete, name='wa_slide_delete'),
    path('homepage/deals/', v.deal_list, name='wa_deals'),
    path('homepage/deals/new/', v.deal_create, name='wa_deal_create'),
    path('homepage/deals/<int:pk>/edit/', v.deal_edit, name='wa_deal_edit'),
    path('homepage/deals/<int:pk>/delete/', v.deal_delete, name='wa_deal_delete'),
    path('homepage/offers/', v.offer_list, name='wa_offers'),
    path('homepage/offers/new/', v.offer_create, name='wa_offer_create'),
    path('homepage/offers/<int:pk>/edit/', v.offer_edit, name='wa_offer_edit'),
    path('homepage/offers/<int:pk>/delete/', v.offer_delete, name='wa_offer_delete'),

    # Community + Newsletter
    path('reviews/', v.review_list, name='wa_reviews'),
    path('reviews/<int:pk>/toggle/', v.review_toggle, name='wa_review_toggle'),
    path('reviews/<int:pk>/delete/', v.review_delete, name='wa_review_delete'),
    path('comments/', v.comment_list, name='wa_comments'),
    path('comments/<int:pk>/delete/', v.comment_delete, name='wa_comment_delete'),
    path('newsletter/', v.newsletter_list, name='wa_newsletter'),
    path('newsletter/export/', v.newsletter_export, name='wa_newsletter_export'),

    # System
    path('settings/', v.settings_edit, name='wa_settings'),
]
