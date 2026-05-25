from django.contrib.auth.models import AbstractUser, PermissionsMixin
from django.db import models
from .manager import UserManager
from django.core.validators import MinLengthValidator

class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'), 
        ('customer', 'Customer'),
    )
    
    username = None
    stripe_customer_id = models.CharField(max_length=255, blank=True)
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=30, blank=True)
    last_name = models.CharField(max_length=30, blank=True)
    address = models.TextField(validators=[MinLengthValidator(10)])
    device_token = models.CharField(max_length=255, blank=True)
    otp = models.CharField(max_length=6,null=True,blank=True)
    otp_created_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    objects = UserManager()


class Store(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='stores',blank=True, null=True, limit_choices_to={'role': 'admin'})
    name = models.CharField(max_length=255)
    address_line1 = models.CharField(max_length=255,blank=True, null=True)
    address_line2 = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    phone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    country = models.CharField(max_length=100)
    latitude = models.DecimalField(max_digits=20, decimal_places=18, blank=True, null=True)
    longitude = models.DecimalField(max_digits=20, decimal_places=18, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Category(models.Model):
    name = models.CharField(max_length=100)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='subcategories')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    image = models.ImageField(upload_to='category_images/',null=True,blank=True)

    def __str__(self):
        return f"{self.parent.name + ' > ' if self.parent else ''}{self.name}"

class Product(models.Model):
    PRODUCT_TYPE_CHOICE = [
        ('clothing', 'Clothing'),
        ('electronics', 'Electronics'),
        ('medicine', 'Medicine'),
    ]
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    base_price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    # category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    categories = models.ManyToManyField(Category, related_name='products')
    product_store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='product_store',null=True, blank=True)
    product_type = models.CharField(max_length=50, choices=PRODUCT_TYPE_CHOICE,default='electronics')
    gst_charge = models.DecimalField(max_digits=10, decimal_places=2,null=True, blank=True)
    shipping_charge = models.DecimalField(max_digits=10, decimal_places=2,null=True, blank=True)
    total_quantity = models.IntegerField(default=0)
    show_seller_address = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

class ProductImage(models.Model):
    product = models.ForeignKey(Product, related_name='images', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='product_images/')
    color = models.ForeignKey('ProductColor', null=True, blank=True, on_delete=models.SET_NULL)
    is_main = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


    def __str__(self):
        return f"Image of {self.product.name}"


class ProductSize(models.Model):
    SIZE_TYPE_CHOICES = [
        ('clothing', 'Clothing'),
        ('electronics', 'Electronics'),
        ('general', 'General'),
    ]
    name = models.CharField(max_length=50)
    size_type = models.CharField(max_length=20, choices=SIZE_TYPE_CHOICES, default='general')
    categories = models.ManyToManyField('Category', blank=True, help_text="Categories this size applies to")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.name = self.name.lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.size_type})"


class ProductColor(models.Model):
    name = models.CharField(max_length=100)
    hex_code = models.CharField(max_length=7)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def save(self, *args, **kwargs):
        self.name = self.name.lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class ProductVariation(models.Model):
    product = models.ForeignKey(Product, related_name='variations', on_delete=models.CASCADE)
    size = models.ForeignKey(ProductSize, on_delete=models.SET_NULL, null=True, blank=True)
    color = models.ForeignKey(ProductColor, on_delete=models.SET_NULL, null=True, blank=True)
    stock = models.PositiveIntegerField(default=0)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


    def __str__(self):
        return f"{self.product.name} - {self.size} - {self.color}"


class ClothingDetail(models.Model):
    GENDER_CHOICE = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('unisex', 'Unisex')
    ]
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='clothing_details')
    gender = models.CharField(max_length=10, choices=GENDER_CHOICE)
    material = models.CharField(max_length=100)
    brand = models.CharField(max_length=100, blank=True, null=True)
    care_instructions = models.TextField(blank=True, null=True)
    specifications = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


    def __str__(self):
        return f"{self.product.name} - Clothing Info"


class ElectronicsDetail(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='electronics_details')
    brand = models.CharField(max_length=100)
    model_number = models.CharField(max_length=100)
    specifications = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.product.name} - Electronics Info"


class MedicineDetail(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='medicine_details')
    manufacturer = models.CharField(max_length=255)
    expiry_date = models.DateField()
    dosage = models.CharField(max_length=255)
    is_prescription_required = models.BooleanField(default=False)
    specifications = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.product.name} - Medicine Info"

class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    cart_id = models.CharField(max_length=50, null=True, blank=True)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    product_variation = models.ForeignKey(ProductVariation, on_delete=models.CASCADE, blank=True, null=True)
    product_price = models.DecimalField(max_digits=10, decimal_places=2,blank=True, null=True)  
    total_price = models.DecimalField(max_digits=10, decimal_places=2,blank=True, null=True)    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    product_variation = models.ForeignKey(ProductVariation, on_delete=models.CASCADE, blank=True, null=True)
    quantity = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'product')  # Ensure a user can only have one entry per product

    def __str__(self):
        return f"{self.user.username}'s wishlist - {self.product.name}"
    

class ProductReview(models.Model):
    product = models.ForeignKey('Product', related_name='reviews', on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    email = models.EmailField()
    rating = models.IntegerField()
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('product', 'user')  # Prevent duplicate reviews per user

    def __str__(self):
        return f"{self.product.name} review by {self.name}"
    

class AddressDetails(models.Model):
    ADDRESS_TYPE_CHOICES = [
        ('billing', 'Billing'),
        ('shipping', 'Shipping'),
    ]

    # user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    user = models.ForeignKey(User, related_name='addresses', on_delete=models.SET_NULL, null=True, blank=True)
    full_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=10)
    country = models.CharField(max_length=100, default="India")
    address_type = models.CharField(max_length=20, choices=ADDRESS_TYPE_CHOICES)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name}, {self.city} ({self.address_type})"
    

class Order(models.Model):
    ORDER_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    PAYMENT_METHOD_CHOICES = [
        ('razorpay', 'Razorpay'),
        ('cod', 'Cash on Delivery'),
        ('offline', 'Offline Store'),
    ]

    STORE_TYPE_CHOICES = [
        ('online', 'Online Store'),
        ('offline', 'Offline Store'),
    ]

    user = models.ForeignKey(User, related_name='orders', on_delete=models.SET_NULL, null=True, blank=True)
    billing_address = models.ForeignKey(AddressDetails, related_name='billing_orders', on_delete=models.SET_NULL, null=True)
    shipping_address = models.ForeignKey(AddressDetails, related_name='shipping_orders', on_delete=models.SET_NULL, null=True)

    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    payment_id = models.CharField(max_length=100, blank=True, null=True)
    order_id = models.CharField(max_length=6, blank=True, null=True)
    payment_status = models.CharField(max_length=50, blank=True, null=True)
    
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    order_status = models.CharField(max_length=20, choices=ORDER_STATUS_CHOICES, default='pending')
    store_type = models.CharField(max_length=10, choices=STORE_TYPE_CHOICES, default='online')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order #{self.id} by {self.user}"



class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    variation = models.ForeignKey(ProductVariation, on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)  # unit price

    def subtotal(self):
        return self.quantity * self.price

    def __str__(self):
        return f"{self.product.name} (x{self.quantity})"
    

class InvoiceFile(models.Model):
    order = models.OneToOneField('Order', on_delete=models.CASCADE, related_name='invoice_file')
    file = models.FileField(upload_to='invoices/')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Invoice for Order #{self.order.id}"
    
class ContactUs(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

