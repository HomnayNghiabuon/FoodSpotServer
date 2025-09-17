from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
from cloudinary.models import CloudinaryField

class Role(models.Model):
    ROLE_CHOICES = [
        ('CUSTOMER', 'Khách hàng'),
        ('RESTAURANT_OWNER', 'Chủ cửa hàng'),
        ('ADMIN', 'Quản trị viên'),
    ]

    name = models.CharField(max_length=50, choices=ROLE_CHOICES, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.get_name_display()

class User(AbstractUser):
    GENDER_CHOICES = [
        ('M', 'Nam'),
        ('F', 'Nữ'),
        ('O', 'Khác'),
    ]

    full_name = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=15, unique=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, null=True, blank=True)
    avatar = CloudinaryField(null=True, blank=True)
    role = models.ForeignKey(Role, on_delete=models.PROTECT, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.full_name} ({self.username})"

class DeliveryInformation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='delivery_addresses')
    address_name = models.CharField(max_length=100)
    full_address = models.TextField()
    phone_number = models.CharField(max_length=15)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.address_name} - {self.user.full_name}"

class Restaurant(models.Model):
    owner = models.OneToOneField(User, on_delete=models.CASCADE, related_name='restaurant')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    avatar = CloudinaryField(null=True, blank=True)
    phone_number = models.CharField(max_length=15)
    email = models.EmailField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

class Branch(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='branches')
    name = models.CharField(max_length=255)
    address = models.TextField()
    phone_number = models.CharField(max_length=15, blank=True)
    opening_time = models.TimeField(null=True, blank=True)
    closing_time = models.TimeField(null=True, blank=True)
    is_open = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.restaurant.name} - {self.name}"

class FoodCategory(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    image = CloudinaryField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='categories', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['name', 'restaurant']
        ordering = ['display_order', 'name']

    def __str__(self):
        return f"{self.name} - {self.restaurant.name if self.restaurant else 'Global'}"

class Food(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='foods')
    category = models.ForeignKey(FoodCategory, on_delete=models.SET_NULL, null=True)
    name = models.CharField(max_length=255)
    description = models.TextField()
    image = CloudinaryField(blank=True, null=True)
    base_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    preparation_time = models.PositiveIntegerField()
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.restaurant.name}"

class FoodCustomization(models.Model):
    CUSTOMIZATION_TYPES = [
        ('SINGLE_CHOICE', 'Chọn một'),
        ('MULTIPLE_CHOICE', 'Chọn nhiều'),
        ('TEXT_INPUT', 'Nhập văn bản'),
    ]

    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='customizations')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    customization_type = models.CharField(max_length=20, choices=CUSTOMIZATION_TYPES, default='SINGLE_CHOICE')
    is_required = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['restaurant', 'name']
        ordering = ['display_order', 'name']

    def __str__(self):
        return f"{self.restaurant.name} - {self.name}"

class CustomizationOption(models.Model):
    customization = models.ForeignKey(FoodCustomization, on_delete=models.CASCADE, related_name='options')
    name = models.CharField(max_length=100)
    price_adjustment = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    display_order = models.PositiveIntegerField(default=0)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', 'name']
        unique_together = ['customization', 'name']

    def __str__(self):
        return f"{self.customization.name} - {self.name}"

class FoodCustomizationAssignment(models.Model):
    food = models.ForeignKey(Food, on_delete=models.CASCADE, related_name='customization_assignments')
    customization = models.ForeignKey(FoodCustomization, on_delete=models.CASCADE)
    is_required = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['food', 'customization']

    def __str__(self):
        return f"{self.food.name} - {self.customization.name}"

class BranchFood(models.Model):
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name='branch_foods')
    food = models.ForeignKey(Food, on_delete=models.CASCADE, related_name='branch_assignments')
    is_available = models.BooleanField(default=True)
    stock_quantity = models.PositiveIntegerField(null=True, blank=True)
    daily_limit = models.PositiveIntegerField(null=True, blank=True)
    price_override = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['branch', 'food']

    def __str__(self):
        return f"{self.branch.name} - {self.food.name}"

    @property
    def effective_price(self):
        return self.price_override if self.price_override else self.food.base_price

class Cart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Giỏ hàng - {self.user.full_name}"

class SubCart(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='subcarts')
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['cart', 'restaurant']

    def __str__(self):
        return f"{self.cart.user.full_name} - {self.restaurant.name}"

class SubCartItem(models.Model):
    subcart = models.ForeignKey(SubCart, on_delete=models.CASCADE, related_name='items')
    food = models.ForeignKey(Food, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.food.name} x{self.quantity}"

class OrderStatus(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Chờ xác nhận'),
        ('CONFIRMED', 'Đã xác nhận'),
        ('PREPARING', 'Đang chuẩn bị'),
        ('READY', 'Sẵn sàng'),
        ('DELIVERING', 'Đang giao hàng'),
        ('DELIVERED', 'Đã giao'),
        ('CANCELLED', 'Đã hủy'),
        ('RETURNED', 'Đã hoàn hàng'),
    ]

    name = models.CharField(max_length=20, choices=STATUS_CHOICES, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.get_name_display()

class Order(models.Model):
    PAYMENT_METHODS = [
        ('CASH', 'Tiền mặt'),
        ('MOMO', 'Ví MoMo'),
        ('BANK_TRANSFER', 'Chuyển khoản'),
    ]

    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='orders')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True)
    order_code = models.CharField(max_length=20, unique=True)

    delivery_name = models.CharField(max_length=255)
    delivery_phone = models.CharField(max_length=15)
    delivery_address = models.TextField()

    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='CASH')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)

    status = models.ForeignKey(OrderStatus, on_delete=models.PROTECT)
    note = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['restaurant', 'created_at']),
            models.Index(fields=['restaurant', 'status']),
            models.Index(fields=['customer', 'created_at']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"Đơn hàng {self.order_code}"

class OrderDetail(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='details')
    food_name = models.CharField(max_length=255)
    food_image = CloudinaryField(null=True, blank=True)
    food_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()
    customizations = models.TextField(blank=True)
    note = models.TextField(blank=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        indexes = [
            models.Index(fields=['order', 'food_name']),
            models.Index(fields=['food_name']),
        ]

    def __str__(self):
        return f"{self.food_name} x{self.quantity}"

class CustomerChoiceFoodCustomization(models.Model):
    subcart_item = models.ForeignKey(SubCartItem, on_delete=models.CASCADE, null=True, blank=True, related_name='customization_choices')
    order_detail = models.ForeignKey(OrderDetail, on_delete=models.CASCADE, null=True, blank=True, related_name='customization_choices')
    customization_option = models.ForeignKey(CustomizationOption, on_delete=models.CASCADE)

    def __str__(self):
        if self.subcart_item:
            return f"Giỏ hàng - {self.customization_option}"
        else:
            return f"Đơn hàng - {self.customization_option}"

class FoodRating(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='ratings')
    customer = models.ForeignKey(User, on_delete=models.CASCADE)
    food_name = models.CharField(max_length=255)
    rating = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['order', 'customer', 'food_name']

    def __str__(self):
        return f"{self.food_name} - {self.rating} sao"