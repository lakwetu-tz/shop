from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.utils.text import slugify

class Customer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    email = models.EmailField()
    mobile = models.CharField(max_length=20,null=False)
    Country = models.CharField(max_length=20,null=False, blank=True)
    Company = models.CharField(max_length=20,null=False, blank=True)
    Division =  models.CharField(max_length=20,null=False, blank=True)
    Zip_Code =  models.IntegerField(blank=True, default=1)
    Telephone =  models.IntegerField(blank=True, default=1)

    @property
    def get_name(self):
        return self.user.get_full_name()
    
    @property
    def get_id(self):
        return self.user.id
    
    def __str__(self):
        return self.user.username


class Category(models.Model):
    title = models.CharField(max_length=200, null=True, blank=True)
    slug = models.SlugField(max_length=50, blank=True, null=True, unique=True)
    logo = models.ImageField(upload_to='catlogo', blank=True, null=True, help_text='Optional')
    top_three_cat = models.BooleanField(default=False)
    more = models.BooleanField(default=False, blank=True, verbose_name="For Add In Right Menu")
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    disc = models.BooleanField(default=False, verbose_name='Add In Disclaimer')
    hit = models.PositiveIntegerField(default=0)

    def __str__(self):
        return str(self.title)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)


class Product(models.Model):
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, blank=True, null=True, unique=True)
    description = models.TextField()
    image = models.ImageField(upload_to='product')
    price = models.IntegerField(null=True, blank=True)
    old_price = models.IntegerField(null=True, blank=True)
    discount = models.IntegerField(null=True, blank=True)
    stock = models.PositiveIntegerField(default=0)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, null=True, blank=True)
    date = models.DateTimeField(auto_now_add=True, null=True)
    hit = models.PositiveIntegerField(default=0) 

    # New Tutorial/Blog fields
    tutorial_title = models.CharField(max_length=255, blank=True, null=True)
    tutorial_content = models.TextField(blank=True, null=True)
    code_snippet = models.TextField(blank=True, null=True)
    inspiration_text = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='product/gallery')

    def __str__(self):
        return f"{self.product.name} Image"


class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cart')
    item = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='cart_item')
    quantity = models.IntegerField(default=1)
    purchase = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.item.name} ({self.quantity})'
    
    def get_total(self):
        return self.item.price * self.quantity

class Feature(models.Model):    
    title = models.CharField(max_length=500)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='features')
    content = models.CharField(max_length=500, blank=True, null=True)

class promocode(models.Model):
    code = models.CharField(max_length=50, unique=True)
    valid_from = models.DateTimeField()
    valid_to = models.DateTimeField()
    amount = models.FloatField()
    active = models.BooleanField()

    def __str__(self):
        return self.code

class Comment(models.Model):
    product = models.ForeignKey(Product,on_delete=models.CASCADE,related_name='comments')
    name = models.CharField(max_length=80)
    email = models.EmailField()
    body = models.TextField()
    created_on = models.DateTimeField(auto_now_add=True)
    active = models.BooleanField(default=False)

    class Meta:
        ordering = ['created_on']

    def __str__(self):
        return 'Comment {} by {}'.format(self.body, self.name) 
    

class Order(models.Model):
    STATUS_PENDING = 'PENDING'
    STATUS_PROCESSING = 'PROCESSING'
    STATUS_SHIPPED = 'SHIPPED'
    STATUS_DELIVERED = 'DELIVERED'
    STATUS_CANCELLED = 'CANCELLED'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PROCESSING, 'Processing'),
        (STATUS_SHIPPED, 'Shipped'),
        (STATUS_DELIVERED, 'Delivered'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]
    ALLOWED_TRANSITIONS = {
        STATUS_PENDING: (STATUS_PROCESSING, STATUS_CANCELLED),
        STATUS_PROCESSING: (STATUS_SHIPPED, STATUS_CANCELLED),
        STATUS_SHIPPED: (STATUS_DELIVERED, STATUS_CANCELLED),
        STATUS_DELIVERED: (),
        STATUS_CANCELLED: (),
    }

    PAYMENT_COD = 'COD'
    PAYMENT_BANK_TRANSFER = 'BANK_TRANSFER'
    PAYMENT_CHOICES = [
        (PAYMENT_COD, 'Cash on Delivery'),
        (PAYMENT_BANK_TRANSFER, 'Bank Transfer'),
    ]

    orderitems = models.ManyToManyField(Cart)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    ordered = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, blank=True)
    full_name = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=15, null = False, default='0')
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=255, blank=True)
    country = models.CharField(max_length=255, blank=True)
    coupon = models.ForeignKey(promocode, on_delete=models.SET_NULL, blank=True, null=True)
    total = models.DecimalField(max_digits=12, default=0, decimal_places=2)
    emailAddress = models.EmailField(max_length=250, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    payment_id = models.CharField(max_length=100, null=True, blank=True)
    order_id =  models.CharField(max_length=100, null=True, blank=True)

    def can_transition_to(self, new_status):
        return new_status in self.ALLOWED_TRANSITIONS.get(self.status, ())

    def get_totals(self):
        total = sum(item.get_total() for item in self.orderitems.all())
        if self.coupon:
            total -= self.coupon.amount
        return total
    
class Reviews(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user_reviews')
    content = models.TextField(blank=True, null=True)
    stars = models.IntegerField()
    active = models.BooleanField(default=True)
    created = models.DateTimeField(auto_now_add=True)

class clients(models.Model):    
    image= models.ImageField(upload_to='clients',null=True,blank=True)

class offers(models.Model):
    off = models.CharField(max_length=100)
    title = models.CharField(max_length=100)
    subtitle = models.CharField(max_length=100)
    price = models.CharField(max_length=100)
    desc = models.CharField(max_length=100)
    button_text = models.CharField(max_length=100)
    button_url = models.URLField(max_length=500, default='')
    small_desc = models.CharField(max_length=100)
    active = models.BooleanField(default=False)

    def __str__(self):
        return self.title


class Slide(models.Model):
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=300, blank=True)
    text = models.CharField(max_length=300, blank=True)
    image = models.ImageField(upload_to='slides', blank=True, null=True)
    link = models.CharField(max_length=200, blank=True, default='shop')
    order = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return self.title


class DealOfDay(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='deal')
    ends_at = models.DateTimeField()
    active = models.BooleanField(default=True)

    def __str__(self):
        return f"Deal: {self.product.name} until {self.ends_at}"


class BlogPost(models.Model):
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, blank=True, null=True, unique=True)
    image = models.ImageField(upload_to='blog', blank=True, null=True)
    excerpt = models.CharField(max_length=300, blank=True)
    content = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)


class NewsletterSubscriber(models.Model):
    email = models.EmailField(unique=True)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email


class SiteConfig(models.Model):
    site_name = models.CharField(max_length=100, default='Kamba Engineering')
    phone = models.CharField(max_length=30, blank=True)
    support_phone = models.CharField(max_length=30, blank=True)
    email = models.CharField(max_length=100, blank=True)
    address = models.CharField(max_length=200, blank=True)
    about_text = models.TextField(blank=True)
    facebook = models.URLField(blank=True)
    twitter = models.URLField(blank=True)
    instagram = models.URLField(blank=True)
    copyright_text = models.CharField(max_length=200, blank=True)

    class Meta:
        verbose_name = 'Site Configuration'

    def __str__(self):
        return self.site_name

    @classmethod
    def get_config(cls):
        config, _ = cls.objects.get_or_create(pk=1)
        return config
