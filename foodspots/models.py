from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
from cloudinary.models import CloudinaryField

class Role(models.Model):
    """Vai trò của người dùng trong hệ thống"""
    ROLE_CHOICES = [
        ('CUSTOMER', 'Khách hàng'),
        ('RESTAURANT_OWNER', 'Chủ cửa hàng'),
        ('ADMIN', 'Quản trị viên'),
    ]

    name = models.CharField(max_length=50, choices=ROLE_CHOICES, unique=True, verbose_name="Tên vai trò")
    description = models.TextField(blank=True, verbose_name="Mô tả")

    class Meta:
        verbose_name = "Vai trò"
        verbose_name_plural = "Vai trò"

    def __str__(self):
        return self.get_name_display()

class User(AbstractUser):
    """Người dùng hệ thống - mở rộng từ AbstractUser"""
    GENDER_CHOICES = [
        ('M', 'Nam'),
        ('F', 'Nữ'),
        ('O', 'Khác'),
    ]

    full_name = models.CharField(max_length=255, verbose_name="Họ và tên")
    phone_number = models.CharField(max_length=15, unique=True, verbose_name="Số điện thoại")
    date_of_birth = models.DateField(null=True, blank=True, verbose_name="Ngày sinh")
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, null=True, blank=True, verbose_name="Giới tính")
    avatar = CloudinaryField('image', null=True, blank=True,
                             folder="avatars/",
                             transformation={'width': 200, 'height': 200, 'crop': 'fill'},
                             verbose_name="Ảnh đại diện")
    role = models.ForeignKey(Role, on_delete=models.PROTECT, verbose_name="Vai trò")
    is_active = models.BooleanField(default=True, verbose_name="Kích hoạt")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Ngày tạo")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Ngày cập nhật")

    class Meta:
        verbose_name = "Người dùng"
        verbose_name_plural = "Người dùng"

    def __str__(self):
        return f"{self.full_name} ({self.username})"

class DeliveryInformation(models.Model):
    """Thông tin giao hàng của khách hàng"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='delivery_addresses', verbose_name="Người dùng")
    address_name = models.CharField(max_length=100, verbose_name="Tên địa chỉ")  # VD: Nhà riêng, Văn phòng
    full_address = models.TextField(verbose_name="Địa chỉ đầy đủ")
    phone_number = models.CharField(max_length=15, verbose_name="Số điện thoại giao hàng")
    is_default = models.BooleanField(default=False, verbose_name="Địa chỉ mặc định")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Ngày tạo")

    class Meta:
        verbose_name = "Thông tin giao hàng"
        verbose_name_plural = "Thông tin giao hàng"

    def __str__(self):
        return f"{self.address_name} - {self.user.full_name}"

class Restaurant(models.Model):
    """Thông tin cửa hàng/nhà hàng"""
    owner = models.OneToOneField(User, on_delete=models.CASCADE, related_name='restaurant', verbose_name="Chủ sở hữu")
    name = models.CharField(max_length=255, verbose_name="Tên cửa hàng")
    description = models.TextField(blank=True, verbose_name="Mô tả")
    avatar = CloudinaryField('image', null=True, blank=True,
                             folder="restaurants/",
                             transformation={'width': 300, 'height': 200, 'crop': 'fill'},
                             verbose_name="Ảnh đại diện")
    phone_number = models.CharField(max_length=15, verbose_name="Số điện thoại")
    email = models.EmailField(verbose_name="Email")
    is_active = models.BooleanField(default=True, verbose_name="Hoạt động")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Ngày tạo")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Ngày cập nhật")

    class Meta:
        verbose_name = "Cửa hàng"
        verbose_name_plural = "Cửa hàng"

    def __str__(self):
        return self.name

class Branch(models.Model):
    """Chi nhánh của cửa hàng"""
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='branches', verbose_name="Cửa hàng")
    name = models.CharField(max_length=255, verbose_name="Tên chi nhánh")
    address = models.TextField(verbose_name="Địa chỉ")
    phone_number = models.CharField(max_length=15, blank=True, verbose_name="Số điện thoại")
    opening_time = models.TimeField(null=True, blank=True, verbose_name="Giờ mở cửa")
    closing_time = models.TimeField(null=True, blank=True, verbose_name="Giờ đóng cửa")
    is_open = models.BooleanField(default=True, verbose_name="Đang mở cửa")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Ngày tạo")

    class Meta:
        verbose_name = "Chi nhánh"
        verbose_name_plural = "Chi nhánh"

    def __str__(self):
        return f"{self.restaurant.name} - {self.name}"

class FoodCategory(models.Model):
    """Danh mục món ăn"""
    name = models.CharField(max_length=100, unique=True, verbose_name="Tên danh mục")
    description = models.TextField(blank=True, verbose_name="Mô tả")
    image = CloudinaryField('image', null=True, blank=True,
                            folder="categories/",
                            transformation={'width': 150, 'height': 150, 'crop': 'fill'},
                            verbose_name="Hình ảnh")
    is_active = models.BooleanField(default=True, verbose_name="Kích hoạt")

    class Meta:
        verbose_name = "Danh mục món ăn"
        verbose_name_plural = "Danh mục món ăn"

    def __str__(self):
        return self.name

class Food(models.Model):
    """Món ăn"""
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='foods', verbose_name="Cửa hàng")
    category = models.ForeignKey(FoodCategory, on_delete=models.SET_NULL, null=True, verbose_name="Danh mục")
    name = models.CharField(max_length=255, verbose_name="Tên món ăn")
    description = models.TextField(verbose_name="Mô tả")
    image = CloudinaryField('image',
                            folder="foods/",
                            transformation={'width': 400, 'height': 300, 'crop': 'fill'},
                            verbose_name="Hình ảnh")
    base_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))], verbose_name="Giá gốc")
    preparation_time = models.PositiveIntegerField(help_text="Thời gian chuẩn bị (phút)", verbose_name="Thời gian chuẩn bị")
    is_available = models.BooleanField(default=True, verbose_name="Còn hàng")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Ngày tạo")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Ngày cập nhật")

    class Meta:
        verbose_name = "Món ăn"
        verbose_name_plural = "Món ăn"

    def __str__(self):
        return f"{self.name} - {self.restaurant.name}"

class FoodCustomization(models.Model):
    """Nhóm tùy chỉnh món ăn (VD: Size, Độ cay, Topping)"""
    food = models.ForeignKey(Food, on_delete=models.CASCADE, related_name='customizations', verbose_name="Món ăn")
    name = models.CharField(max_length=100, verbose_name="Tên nhóm tùy chỉnh")  # VD: Size, Độ cay
    is_required = models.BooleanField(default=False, verbose_name="Bắt buộc chọn")
    allow_multiple = models.BooleanField(default=False, verbose_name="Cho phép chọn nhiều")

    class Meta:
        verbose_name = "Nhóm tùy chỉnh"
        verbose_name_plural = "Nhóm tùy chỉnh"
        unique_together = ['food', 'name']

    def __str__(self):
        return f"{self.food.name} - {self.name}"

class CustomizationOption(models.Model):
    """Các lựa chọn trong nhóm tùy chỉnh (VD: Size S, M, L)"""
    customization = models.ForeignKey(FoodCustomization, on_delete=models.CASCADE, related_name='options', verbose_name="Nhóm tùy chỉnh")
    name = models.CharField(max_length=100, verbose_name="Tên lựa chọn")  # VD: Size S, Cay ít
    additional_price = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Giá thêm")
    is_available = models.BooleanField(default=True, verbose_name="Có sẵn")

    class Meta:
        verbose_name = "Lựa chọn tùy chỉnh"
        verbose_name_plural = "Lựa chọn tùy chỉnh"

    def __str__(self):
        return f"{self.customization.name} - {self.name}"

class Cart(models.Model):
    """Giỏ hàng của khách hàng"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart', verbose_name="Khách hàng")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Ngày tạo")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Ngày cập nhật")

    class Meta:
        verbose_name = "Giỏ hàng"
        verbose_name_plural = "Giỏ hàng"

    def __str__(self):
        return f"Giỏ hàng - {self.user.full_name}"

class SubCart(models.Model):
    """Giỏ hàng phụ theo từng cửa hàng"""
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='subcarts', verbose_name="Giỏ hàng")
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, verbose_name="Cửa hàng")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Ngày tạo")

    class Meta:
        verbose_name = "Giỏ hàng theo cửa hàng"
        verbose_name_plural = "Giỏ hàng theo cửa hàng"
        unique_together = ['cart', 'restaurant']

    def __str__(self):
        return f"{self.cart.user.full_name} - {self.restaurant.name}"

class SubCartItem(models.Model):
    """Món ăn trong giỏ hàng phụ"""
    subcart = models.ForeignKey(SubCart, on_delete=models.CASCADE, related_name='items', verbose_name="Giỏ hàng phụ")
    food = models.ForeignKey(Food, on_delete=models.CASCADE, verbose_name="Món ăn")
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)], verbose_name="Số lượng")
    note = models.TextField(blank=True, verbose_name="Ghi chú")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Ngày thêm")

    class Meta:
        verbose_name = "Món ăn trong giỏ"
        verbose_name_plural = "Món ăn trong giỏ"

    def __str__(self):
        return f"{self.food.name} x{self.quantity}"

class OrderStatus(models.Model):
    """Trạng thái đơn hàng"""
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

    name = models.CharField(max_length=20, choices=STATUS_CHOICES, unique=True, verbose_name="Tên trạng thái")
    description = models.TextField(blank=True, verbose_name="Mô tả")

    class Meta:
        verbose_name = "Trạng thái đơn hàng"
        verbose_name_plural = "Trạng thái đơn hàng"

    def __str__(self):
        return self.get_name_display()

class Order(models.Model):
    """Đơn hàng"""
    PAYMENT_METHODS = [
        ('CASH', 'Tiền mặt'),
        ('MOMO', 'Ví MoMo'),
        ('BANK_TRANSFER', 'Chuyển khoản'),
    ]

    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders', verbose_name="Khách hàng")
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='orders', verbose_name="Cửa hàng")
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, verbose_name="Chi nhánh")
    order_code = models.CharField(max_length=20, unique=True, verbose_name="Mã đơn hàng")

    # Thông tin giao hàng (snapshot tại thời điểm đặt hàng)
    delivery_name = models.CharField(max_length=255, verbose_name="Tên người nhận")
    delivery_phone = models.CharField(max_length=15, verbose_name="Số điện thoại nhận hàng")
    delivery_address = models.TextField(verbose_name="Địa chỉ giao hàng")

    # Thông tin thanh toán
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='CASH', verbose_name="Phương thức thanh toán")
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Tiền món ăn")
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Phí giao hàng")
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Tổng tiền")

    # Trạng thái và thời gian
    status = models.ForeignKey(OrderStatus, on_delete=models.PROTECT, verbose_name="Trạng thái")
    note = models.TextField(blank=True, verbose_name="Ghi chú đơn hàng")
    rejection_reason = models.TextField(blank=True, verbose_name="Lý do từ chối")

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Ngày đặt hàng")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Ngày cập nhật")
    confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name="Thời gian xác nhận")
    delivered_at = models.DateTimeField(null=True, blank=True, verbose_name="Thời gian giao hàng")

    class Meta:
        verbose_name = "Đơn hàng"
        verbose_name_plural = "Đơn hàng"
        ordering = ['-created_at']

    def __str__(self):
        return f"Đơn hàng {self.order_code}"

class OrderDetail(models.Model):
    """Chi tiết đơn hàng - Snapshot của món ăn tại thời điểm đặt hàng"""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='details', verbose_name="Đơn hàng")
    food_name = models.CharField(max_length=255, verbose_name="Tên món ăn")
    food_image = CloudinaryField('image', null=True, blank=True,
                                 folder="order_foods/",
                                 transformation={'width': 300, 'height': 200, 'crop': 'fill'},
                                 verbose_name="Hình ảnh món ăn")
    food_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Giá món ăn")
    quantity = models.PositiveIntegerField(verbose_name="Số lượng")
    customizations = models.TextField(blank=True, verbose_name="Tùy chỉnh (JSON)")  # Lưu dưới dạng JSON
    note = models.TextField(blank=True, verbose_name="Ghi chú")
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Thành tiền")

    class Meta:
        verbose_name = "Chi tiết đơn hàng"
        verbose_name_plural = "Chi tiết đơn hàng"

    def __str__(self):
        return f"{self.food_name} x{self.quantity}"

class CustomerChoiceFoodCustomization(models.Model):
    """Lựa chọn tùy chỉnh của khách hàng cho món ăn trong giỏ hàng hoặc đơn hàng"""
    # Có thể liên kết với SubCartItem (trong giỏ hàng) hoặc OrderDetail (trong đơn hàng)
    subcart_item = models.ForeignKey(SubCartItem, on_delete=models.CASCADE, null=True, blank=True,
                                     related_name='customization_choices', verbose_name="Món trong giỏ hàng")
    order_detail = models.ForeignKey(OrderDetail, on_delete=models.CASCADE, null=True, blank=True,
                                     related_name='customization_choices', verbose_name="Chi tiết đơn hàng")
    customization_option = models.ForeignKey(CustomizationOption, on_delete=models.CASCADE, verbose_name="Lựa chọn tùy chỉnh")

    class Meta:
        verbose_name = "Lựa chọn tùy chỉnh khách hàng"
        verbose_name_plural = "Lựa chọn tùy chỉnh khách hàng"
        # Đảm bảo chỉ một trong hai trường subcart_item hoặc order_detail được điền
        constraints = [
            models.CheckConstraint(
                check=(
                        models.Q(subcart_item__isnull=False, order_detail__isnull=True) |
                        models.Q(subcart_item__isnull=True, order_detail__isnull=False)
                ),
                name='either_subcart_or_order_detail'
            )
        ]

    def __str__(self):
        if self.subcart_item:
            return f"Giỏ hàng - {self.customization_option}"
        else:
            return f"Đơn hàng - {self.customization_option}"

class FoodRating(models.Model):
    """Đánh giá món ăn từ khách hàng"""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='ratings', verbose_name="Đơn hàng")
    customer = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Khách hàng")
    food_name = models.CharField(max_length=255, verbose_name="Tên món ăn")
    rating = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], verbose_name="Đánh giá")
    comment = models.TextField(blank=True, verbose_name="Bình luận")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Ngày đánh giá")

    class Meta:
        verbose_name = "Đánh giá món ăn"
        verbose_name_plural = "Đánh giá món ăn"
        unique_together = ['order', 'customer', 'food_name']  # Mỗi khách hàng chỉ đánh giá một lần cho mỗi món trong đơn hàng

    def __str__(self):
        return f"{self.food_name} - {self.rating} sao"