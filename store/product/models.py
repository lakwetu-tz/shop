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
    category = models.ForeignKey(Category, on_delete=models.CASCADE, null=True, blank=True)
    date = models.DateTimeField(auto_now_add=True, null=True)
    hit = models.PositiveIntegerField(default=0) 

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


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
    content = models.CharField( max_length=50, blank=True, null=True)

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
    orderitems = models.ManyToManyField(Cart)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    ordered = models.BooleanField(default=False)
    phone = models.CharField(max_length=15, null = False, default='0')
    coupon = models.ForeignKey(promocode, on_delete=models.SET_NULL, blank=True, null=True)
    total = models.DecimalField(max_digits=12, default=0, decimal_places=2)
    emailAddress = models.EmailField(max_length=250, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    payment_id = models.CharField(max_length=100, null=True, blank=True)
    order_id =  models.CharField(max_length=100, null=True, blank=True)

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
