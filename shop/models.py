from django.db import models
class Category(models.Model):
    name = models.CharField(max_length=100); slug = models.SlugField(unique=True)
    def __str__(self): return self.name
class Product(models.Model):
    category = models.ForeignKey(Category, related_name='products', on_delete=models.CASCADE)
    name = models.CharField(max_length=200); slug = models.SlugField(unique=True)
    description = models.TextField(blank=True); price = models.DecimalField(max_digits=10, decimal_places=2)
    gst_percent = models.PositiveIntegerField(default=18); stock = models.PositiveIntegerField(default=0)
    image = models.CharField(max_length=200, default='https://via.placeholder.com/300')
    def __str__(self): return self.name
class Order(models.Model):
    first_name = models.CharField(max_length=50); last_name = models.CharField(max_length=50)
    email = models.EmailField(); address = models.CharField(max_length=250)
    city = models.CharField(max_length=100); postal_code = models.CharField(max_length=20)
    created = models.DateTimeField(auto_now_add=True); paid = models.BooleanField(default=False)
    razorpay_order_id = models.CharField(max_length=100, blank=True); razorpay_payment_id = models.CharField(max_length=100, blank=True)
    def get_total(self): return sum(item.get_total() for item in self.items.all())
    def __str__(self): return f'Order {self.id}'
class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, related_name='+', on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=10, decimal_places=2); quantity = models.PositiveIntegerField(default=1)
    def get_total(self): return self.price * self.quantity
