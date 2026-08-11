from django import forms
from django.forms import inlineformset_factory
from product.models import (
    Product, Category, ProductImage, Feature, Order, promocode,
    BlogPost, Slide, DealOfDay, offers, SiteConfig,
)


class AdminFormMixin:
    """Add Kamba admin CSS classes to every widget automatically."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            w = field.widget
            if isinstance(w, forms.Select):
                cls = 'wa-select'
            elif isinstance(w, forms.Textarea):
                cls = 'wa-textarea'
            elif isinstance(w, forms.CheckboxInput):
                cls = 'wa-check'
            else:
                cls = 'wa-input'
            existing = w.attrs.get('class', '')
            w.attrs['class'] = (existing + ' ' + cls).strip()


class ProductForm(AdminFormMixin, forms.ModelForm):
    slug = forms.SlugField(required=False, help_text="Leave blank to auto-generate from the name.")

    class Meta:
        model = Product
        fields = ['name', 'slug', 'category', 'description', 'image',
                  'price', 'old_price', 'discount', 'stock',
                  'tutorial_title', 'tutorial_content', 'code_snippet', 'inspiration_text']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['image'].widget.attrs['data-image-preview'] = 'wa-image-preview'

    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price is None or price < 0:
            raise forms.ValidationError("Price must be zero or greater.")
        return price

    def clean(self):
        cleaned = super().clean()
        price = cleaned.get('price')
        old_price = cleaned.get('old_price')
        if price and old_price and old_price <= price:
            self.add_error('old_price', "Sale price (old_price) should be higher than the current price.")
        return cleaned


class CategoryForm(AdminFormMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ['title', 'slug', 'logo', 'top_three_cat', 'more', 'disc', 'hit']


class CouponForm(AdminFormMixin, forms.ModelForm):
    class Meta:
        model = promocode
        fields = ['code', 'valid_from', 'valid_to', 'amount', 'active']

    def clean(self):
        cleaned = super().clean()
        valid_from = cleaned.get('valid_from')
        valid_to = cleaned.get('valid_to')
        if valid_from and valid_to and valid_to <= valid_from:
            self.add_error('valid_to', "End date must be after the start date.")


class BlogForm(AdminFormMixin, forms.ModelForm):
    class Meta:
        model = BlogPost
        fields = ['title', 'slug', 'image', 'excerpt', 'content', 'active']


class SlideForm(AdminFormMixin, forms.ModelForm):
    class Meta:
        model = Slide
        fields = ['title', 'subtitle', 'text', 'image', 'link', 'order', 'active']


class DealForm(AdminFormMixin, forms.ModelForm):
    class Meta:
        model = DealOfDay
        fields = ['product', 'ends_at', 'active']
        widgets = {'ends_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M')}


class OfferForm(AdminFormMixin, forms.ModelForm):
    class Meta:
        model = offers
        fields = ['off', 'title', 'subtitle', 'price', 'desc', 'button_text', 'button_url',
                  'small_desc', 'active']


class SiteConfigForm(AdminFormMixin, forms.ModelForm):
    class Meta:
        model = SiteConfig
        fields = ['site_name', 'phone', 'support_phone', 'email', 'address', 'about_text',
                  'facebook', 'twitter', 'instagram', 'copyright_text']


FeatureFormSet = inlineformset_factory(
    Product, Feature,
    fields=('title', 'content'),
    extra=1, can_delete=True,
)

ProductImageFormSet = inlineformset_factory(
    Product, ProductImage,
    fields=('image',),
    extra=1, can_delete=True,
)
