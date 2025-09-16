# foodspots/management/commands/load_missing_data.py

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from foodspots.models import (
    Role, Restaurant, Branch, FoodCategory, Food,
    FoodCustomization, CustomizationOption, OrderStatus,
    Cart, SubCart, SubCartItem, Order, OrderDetail,
    CustomerChoiceFoodCustomization, FoodRating, DeliveryInformation
)
from decimal import Decimal
import random
from datetime import datetime, timedelta

User = get_user_model()

class Command(BaseCommand):
    help = 'Load missing data for all remaining tables'

    def handle(self, *args, **options):
        self.stdout.write('Bắt đầu tạo dữ liệu cho các bảng còn thiếu...')

        # Load dữ liệu cho các bảng còn thiếu
        self.create_additional_branches()
        self.create_additional_customizations()
        self.create_customer_customization_choices()

        self.stdout.write(
            self.style.SUCCESS('✅ Đã tạo xong dữ liệu cho tất cả bảng còn thiếu!')
        )

    def create_additional_branches(self):
        """Tạo thêm chi nhánh cho các nhà hàng"""
        restaurants = Restaurant.objects.all()

        branch_addresses = [
            'Số 45 Lê Lợi, Quận 1, TP.HCM',
            'Số 123 Nguyễn Huệ, Quận 1, TP.HCM',
            'Số 67 Hai Bà Trưng, Quận 3, TP.HCM',
            'Số 89 Cách Mạng Tháng 8, Quận 10, TP.HCM',
            'Số 234 Điện Biên Phủ, Quận Bình Thạnh, TP.HCM',
            'Số 56 Võ Văn Tần, Quận 3, TP.HCM',
            'Số 78 Pasteur, Quận 1, TP.HCM',
            'Số 90 Lý Tự Trọng, Quận 1, TP.HCM',
            'Số 112 Đồng Khởi, Quận 1, TP.HCM',
            'Số 145 Nam Kỳ Khởi Nghĩa, Quận 3, TP.HCM',
        ]

        branch_names = [
            'Chi nhánh Quận 1',
            'Chi nhánh Quận 3',
            'Chi nhánh Quận 10',
            'Chi nhánh Bình Thạnh',
            'Chi nhánh Phú Nhuận',
            'Chi nhánh Tân Bình',
            'Chi nhánh Gò Vấp',
            'Chi nhánh Thủ Đức',
        ]

        for restaurant in restaurants:
            # Mỗi nhà hàng có thêm 1-3 chi nhánh
            num_branches = random.randint(1, 3)

            for i in range(num_branches):
                branch_name = random.choice(branch_names)
                address = random.choice(branch_addresses)

                # Đảm bảo không trùng tên chi nhánh trong cùng nhà hàng
                existing_branch = Branch.objects.filter(
                    restaurant=restaurant,
                    name=branch_name
                ).exists()

                if not existing_branch:
                    Branch.objects.create(
                        restaurant=restaurant,
                        name=branch_name,
                        address=address,
                        phone_number=f'02{random.randint(8, 9)}{random.randint(1000000, 9999999)}',
                        opening_time='07:00:00',
                        closing_time='22:00:00',
                        is_open=random.choice([True, True, True, False])  # 75% mở cửa
                    )

                    self.stdout.write(f'Tạo chi nhánh: {branch_name} - {restaurant.name}')

    def create_additional_customizations(self):
        """Tạo thêm customizations cho các món ăn chưa có"""
        foods_without_customizations = Food.objects.filter(customizations__isnull=True)

        # Template customizations phổ biến
        common_customizations = {
            'Size': {
                'is_required': True,
                'allow_multiple': False,
                'options': [
                    ('Nhỏ', -5000),
                    ('Vừa', 0),
                    ('Lớn', 8000),
                    ('Đại', 15000)
                ]
            },
            'Độ cay': {
                'is_required': False,
                'allow_multiple': False,
                'options': [
                    ('Không cay', 0),
                    ('Cay nhẹ', 0),
                    ('Cay vừa', 0),
                    ('Cay nhiều', 0),
                    ('Cay đặc biệt', 0)
                ]
            },
            'Thêm topping': {
                'is_required': False,
                'allow_multiple': True,
                'options': [
                    ('Thêm thịt', 12000),
                    ('Thêm rau', 3000),
                    ('Thêm trứng', 5000),
                    ('Thêm phô mai', 8000),
                    ('Thêm bánh tráng', 2000)
                ]
            },
            'Đá': {
                'is_required': False,
                'allow_multiple': False,
                'options': [
                    ('Bình thường', 0),
                    ('Ít đá', 0),
                    ('Nhiều đá', 0),
                    ('Không đá', 0)
                ]
            },
            'Độ ngọt': {
                'is_required': False,
                'allow_multiple': False,
                'options': [
                    ('Bình thường', 0),
                    ('Ít đường', 0),
                    ('Nhiều đường', 0),
                    ('Không đường', 0)
                ]
            }
        }

        for food in foods_without_customizations:
            category_name = food.category.name if food.category else ''

            # Chọn customizations phù hợp theo category
            if 'Phở' in category_name or 'Bún' in category_name or 'Mì' in category_name:
                customizations_to_add = ['Size', 'Độ cay', 'Thêm topping']
            elif 'Cơm' in category_name:
                customizations_to_add = ['Size', 'Thêm topping']
            elif 'Đồ uống' in category_name:
                customizations_to_add = ['Đá', 'Độ ngọt']
            elif 'Lẩu' in category_name:
                customizations_to_add = ['Size', 'Độ cay']
            else:
                # Mặc định cho các món khác
                customizations_to_add = random.sample(
                    list(common_customizations.keys()),
                    random.randint(1, 3)
                )

            for custom_name in customizations_to_add:
                custom_data = common_customizations[custom_name]

                customization, created = FoodCustomization.objects.get_or_create(
                    food=food,
                    name=custom_name,
                    defaults={
                        'is_required': custom_data['is_required'],
                        'allow_multiple': custom_data['allow_multiple']
                    }
                )

                if created:
                    # Tạo options
                    for option_name, price in custom_data['options']:
                        CustomizationOption.objects.create(
                            customization=customization,
                            name=option_name,
                            additional_price=Decimal(str(price)),
                            is_available=True
                        )

                    self.stdout.write(f'Tạo customization "{custom_name}" cho {food.name}')

    def create_customer_customization_choices(self):
        """Tạo lựa chọn customization cho cart items và order details"""

        # Tạo choices cho cart items
        cart_items = SubCartItem.objects.filter(customization_choices__isnull=True)
        for item in cart_items:
            self.create_choices_for_food(item.food, subcart_item=item)

        # Tạo choices cho order details (chỉ những order details chưa có choices)
        order_details = OrderDetail.objects.filter(customization_choices__isnull=True)
        for detail in order_details:
            # Tìm food tương ứng
            food = Food.objects.filter(
                name=detail.food_name,
                restaurant=detail.order.restaurant
            ).first()

            if food:
                self.create_choices_for_food(food, order_detail=detail)

        self.stdout.write(f'Tạo lựa chọn customization cho {cart_items.count()} cart items và {order_details.count()} order details')

    def create_choices_for_food(self, food, subcart_item=None, order_detail=None):
        """Tạo lựa chọn customization cho một món ăn cụ thể"""
        customizations = food.customizations.all()

        for customization in customizations:
            options = customization.options.filter(is_available=True)

            if not options.exists():
                continue

            # Nếu bắt buộc chọn hoặc 60% khả năng chọn
            if customization.is_required or random.random() < 0.6:
                if customization.allow_multiple:
                    # Cho phép chọn nhiều: chọn 1-2 options ngẫu nhiên
                    selected_options = random.sample(
                        list(options),
                        min(random.randint(1, 2), options.count())
                    )
                else:
                    # Chỉ chọn 1: chọn ngẫu nhiên 1 option
                    selected_options = [random.choice(options)]

                # Tạo CustomerChoiceFoodCustomization
                for option in selected_options:
                    CustomerChoiceFoodCustomization.objects.get_or_create(
                        subcart_item=subcart_item,
                        order_detail=order_detail,
                        customization_option=option
                    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear-missing',
            action='store_true',
            help='Clear existing missing data before loading new data',
        )

    def handle(self, *args, **options):
        if options['clear_missing']:
            self.stdout.write('Xóa dữ liệu cũ...')
            # Xóa branches ngoại trừ chi nhánh chính
            Branch.objects.exclude(name='Chi nhánh chính').delete()
            # Xóa customizations
            CustomerChoiceFoodCustomization.objects.all().delete()

        self.stdout.write('Bắt đầu tạo dữ liệu cho các bảng còn thiếu...')

        # Tạo chi nhánh bổ sung
        self.create_additional_branches()

        # Tạo customizations bổ sung
        self.create_additional_customizations()

        # Tạo customer choices
        self.create_customer_customization_choices()

        # In thống kê
        self.print_statistics()

        self.stdout.write(
            self.style.SUCCESS('✅ Đã tạo xong dữ liệu cho tất cả bảng còn thiếu!')
        )

    def print_statistics(self):
        """In thống kê dữ liệu"""
        self.stdout.write('\n=== THỐNG KÊ DỮ LIỆU TỔNG QUÁT ===')
        self.stdout.write(f'Roles: {Role.objects.count()}')
        self.stdout.write(f'Users: {User.objects.count()}')
        self.stdout.write(f'Restaurants: {Restaurant.objects.count()}')
        self.stdout.write(f'Branches: {Branch.objects.count()}')
        self.stdout.write(f'Food Categories: {FoodCategory.objects.count()}')
        self.stdout.write(f'Foods: {Food.objects.count()}')
        self.stdout.write(f'Food Customizations: {FoodCustomization.objects.count()}')
        self.stdout.write(f'Customization Options: {CustomizationOption.objects.count()}')
        self.stdout.write(f'Delivery Addresses: {DeliveryInformation.objects.count()}')
        self.stdout.write(f'Carts: {Cart.objects.count()}')
        self.stdout.write(f'SubCarts: {SubCart.objects.count()}')
        self.stdout.write(f'Cart Items: {SubCartItem.objects.count()}')
        self.stdout.write(f'Orders: {Order.objects.count()}')
        self.stdout.write(f'Order Details: {OrderDetail.objects.count()}')
        self.stdout.write(f'Customer Customization Choices: {CustomerChoiceFoodCustomization.objects.count()}')
        self.stdout.write(f'Food Ratings: {FoodRating.objects.count()}')
        self.stdout.write(f'Order Statuses: {OrderStatus.objects.count()}')

        # Thống kê chi tiết
        self.stdout.write('\n=== CHI TIẾT ===')

        # Branches per restaurant
        from django.db.models import Count
        restaurant_branches = Restaurant.objects.annotate(
            branch_count=Count('branches')
        ).values('name', 'branch_count')

        self.stdout.write('\nChi nhánh theo nhà hàng:')
        for r in restaurant_branches:
            self.stdout.write(f'  {r["name"]}: {r["branch_count"]} chi nhánh')

        # Customizations per food
        food_customizations = Food.objects.annotate(
            custom_count=Count('customizations')
        ).filter(custom_count__gt=0).values('name', 'custom_count')[:5]

        self.stdout.write('\nMón ăn có nhiều tùy chỉnh nhất:')
        for f in food_customizations:
            self.stdout.write(f'  {f["name"]}: {f["custom_count"]} tùy chỉnh')

        # Orders by status
        order_stats = OrderStatus.objects.annotate(
            order_count=Count('order')
        ).values('name', 'order_count')

        self.stdout.write('\nĐơn hàng theo trạng thái:')
        for status in order_stats:
            display_name = dict(OrderStatus.STATUS_CHOICES).get(status['name'], status['name'])
            self.stdout.write(f'  {display_name}: {status["order_count"]} đơn')

        self.stdout.write('============================\n')