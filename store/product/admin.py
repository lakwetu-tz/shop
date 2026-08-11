from django.contrib import admin
from .models import (Product, Category, Cart, Feature, Order, promocode, Customer,
                     ProductImage, Reviews, Slide, DealOfDay, BlogPost,
                     NewsletterSubscriber, SiteConfig)

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 3

class FeatureInline(admin.TabularInline):
    model = Feature
    extra = 3

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'price', 'category', 'hit']
    list_filter = ['category']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductImageInline, FeatureInline]
    fieldsets = (
        ('General Information', {
            'fields': ('name', 'slug', 'category', 'description', 'image', 'price', 'old_price', 'discount', 'stock')
        }),
        ('Tutorial / Engineering Blog', {
            'fields': ('tutorial_title', 'tutorial_content', 'code_snippet', 'inspiration_text'),
            'classes': ('collapse',),
        }),
    )

admin.site.register(Category)
admin.site.register(Cart)
admin.site.register(Order)
admin.site.register(promocode)
admin.site.register(Customer)
admin.site.register(Reviews)
admin.site.register(Slide)
admin.site.register(DealOfDay)

@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ['title', 'created', 'active']
    prepopulated_fields = {'slug': ('title',)}

admin.site.register(NewsletterSubscriber)
admin.site.register(SiteConfig)
