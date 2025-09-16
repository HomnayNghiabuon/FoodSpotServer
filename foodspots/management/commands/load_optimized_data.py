from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from foodspots.models import (
    Role, Restaurant, Branch, FoodCategory, Food,
    FoodCustomization, CustomizationOption, OrderStatus,
    DeliveryInformation, BranchFood, FoodCustomizationAssignment
)
from decimal import Decimal
import json
import random
from datetime import datetime, timedelta

User = get_user_model()

class Command(BaseCommand):
    help = 'Load optimized data with better structure and error handling'

    def add_arguments(self, parser):
        parser.add_argument(
            '--mode',
            type=str,
            choices=['basic', 'full', 'test'],
            default='basic',
            help='Data loading mode: basic (core data), full (with sample data), test (minimal test data)'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before loading'
        )
        parser.add_argument(
            '--backup',
            action='store_true',
            help='Create backup before loading'
        )

    def handle(self, *args, **options):
        mode = options['mode']
        clear_data = options['clear']
        create_backup = options['backup']

        self.stdout.write(f'🚀 Bắt đầu load data với mode: {mode}')

        try:
            # Tạo backup nếu được yêu cầu
            if create_backup:
                self.create_backup()

            # Xóa dữ liệu cũ nếu được yêu cầu
            if clear_data:
                self.clear_existing_data()

            # Load data theo mode
            with transaction.atomic():
                if mode == 'basic':
                    self.load_basic_data()
                elif mode == 'full':
                    self.load_basic_data()
                    self.load_sample_data()
                elif mode == 'test':
                    self.load_test_data()

            self.stdout.write(
                self.style.SUCCESS(f'✅ Đã load xong data với mode: {mode}')
            )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Lỗi khi load data: {str(e)}')
            )
            raise

    def create_backup(self):
        """Tạo backup dữ liệu hiện tại"""
        from django.core.management import call_command
        import os

        timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
        backup_file = f'backup_data_{timestamp}.json'

        self.stdout.write(f'📦 Tạo backup: {backup_file}')
        call_command('dumpdata', 'foodspots', output=backup_file)

    def clear_existing_data(self):
        """Xóa dữ liệu hiện có (trừ superuser)"""
        self.stdout.write('🧹 Xóa dữ liệu hiện có...')

        # Xóa theo thứ tự dependencies
        models_to_clear = [
            'CustomerChoiceFoodCustomization',
            'FoodRating', 'OrderDetail', 'Order',
            'SubCartItem', 'SubCart', 'Cart',
            'BranchFood', 'FoodCustomizationAssignment',
            'CustomizationOption', 'FoodCustomization',
            'Food', 'FoodCategory', 'Branch',
            'Restaurant', 'DeliveryInformation'
        ]

        for model_name in models_to_clear:
            model = getattr(__import__('foodspots.models', fromlist=[model_name]), model_name)
            count = model.objects.count()
            if count > 0:
                model.objects.all().delete()
                self.stdout.write(f'  - Đã xóa {count} records từ {model_name}')

        # Xóa users trừ superuser
        regular_users = User.objects.filter(is_superuser=False)
        count = regular_users.count()
        if count > 0:
            regular_users.delete()
            self.stdout.write(f'  - Đã xóa {count} regular users')

    def load_basic_data(self):
        """Load dữ liệu cơ bản cần thiết"""
        self.stdout.write('📚 Load dữ liệu cơ bản...')

        # 1. Tạo Roles
        self.create_roles()

        # 2. Tạo Order Status
        self.create_order_statuses()

        # 3. Tạo admin user nếu chưa có
        self.create_admin_user()

    def load_sample_data(self):
        """Load dữ liệu mẫu"""
        self.stdout.write('🏪 Load dữ liệu mẫu...')

        # 1. Tạo restaurant owners và restaurants
        restaurants = self.create_sample_restaurants()

        # 2. Tạo food categories và foods
        self.create_sample_foods(restaurants)

        # 3. Tạo customizations
        self.create_sample_customizations(restaurants)

        # 4. Tạo customers
        customers = self.create_sample_customers()

        # 5. Tạo delivery addresses
        self.create_sample_delivery_addresses(customers)

    def load_test_data(self):
        """Load dữ liệu test tối thiểu"""
        self.stdout.write('🧪 Load dữ liệu test...')

        self.create_roles()
        self.create_order_statuses()

        # Tạo 1 restaurant với ít data
        admin_role = Role.objects.get(name='RESTAURANT_OWNER')

        # Restaurant owner
        owner = User.objects.create_user(
            username='testowner',
            email='testowner@test.com',
            password='testpass123',
            full_name='Test Owner',
            phone_number='0123456789',
            role=admin_role
        )

        # Restaurant
        restaurant = Restaurant.objects.create(
            owner=owner,
            name='Test Restaurant',
            description='Restaurant for testing',
            phone_number='0123456789',
            email='test@restaurant.com'
        )

        # Branch
        Branch.objects.create(
            restaurant=restaurant,
            name='Chi nhánh chính',
            address='123 Test Street, Test City'
        )

        # Food category
        category = FoodCategory.objects.create(
            restaurant=restaurant,
            name='Test Category'
        )

        # Sample food
        Food.objects.create(
            restaurant=restaurant,
            category=category,
            name='Test Food',
            description='Food for testing',
            base_price=Decimal('50000'),
            preparation_time=15
        )

    def create_roles(self):
        """Tạo roles"""
        roles_data = [
            ('CUSTOMER', 'Khách hàng'),
            ('RESTAURANT_OWNER', 'Chủ cửa hàng'),
            ('ADMIN', 'Quản trị viên'),
        ]

        created_count = 0
        for name, description in roles_data:
            role, created = Role.objects.get_or_create(
                name=name,
                defaults={'description': description}
            )
            if created:
                created_count += 1

        self.stdout.write(f'  ✓ Tạo {created_count} roles mới')

    def create_order_statuses(self):
        """Tạo order statuses"""
        statuses = [
            ('PENDING', 'Chờ xác nhận'),
            ('CONFIRMED', 'Đã xác nhận'),
            ('PREPARING', 'Đang chuẩn bị'),
            ('READY', 'Sẵn sàng'),
            ('DELIVERING', 'Đang giao hàng'),
            ('DELIVERED', 'Đã giao'),
            ('CANCELLED', 'Đã hủy'),
            ('RETURNED', 'Đã hoàn hàng'),
        ]

        created_count = 0
        for name, description in statuses:
            status, created = OrderStatus.objects.get_or_create(
                name=name,
                defaults={'description': description}
            )
            if created:
                created_count += 1

        self.stdout.write(f'  ✓ Tạo {created_count} order statuses mới')

    def create_admin_user(self):
        """Tạo admin user nếu chưa có"""
        if not User.objects.filter(username='admin').exists():
            admin_role = Role.objects.get(name='ADMIN')
            admin = User.objects.create_user(
                username='admin',
                email='admin@foodspot.com',
                password='admin123',
                full_name='Administrator',
                phone_number='0999999999',
                role=admin_role,
                is_staff=True,
                is_superuser=True
            )
            self.stdout.write('  ✓ Tạo admin user: admin/admin123')

    def create_sample_restaurants(self):
        """Tạo restaurants mẫu"""
        restaurant_owner_role = Role.objects.get(name='RESTAURANT_OWNER')

        restaurants_data = [
            {
                'owner_info': {
                    'username': 'pho_owner',
                    'email': 'owner@phobo.com',
                    'full_name': 'Nguyễn Văn Phở',
                    'phone_number': '0901234567'
                },
                'restaurant_info': {
                    'name': 'Phở Bò Hà Nội',
                    'description': 'Phở bò truyền thống Hà Nội',
                    'phone_number': '0901234567',
                    'email': 'contact@phobo.com'
                },
                'branches': [
                    {'name': 'Chi nhánh Hai Bà Trưng', 'address': '123 Hai Bà Trưng, Hà Nội'},
                    {'name': 'Chi nhánh Đống Đa', 'address': '456 Đường Láng, Đống Đa, Hà Nội'}
                ]
            },
            {
                'owner_info': {
                    'username': 'banh_mi_owner',
                    'email': 'owner@banhmi.com',
                    'full_name': 'Trần Thị Bánh Mì',
                    'phone_number': '0902345678'
                },
                'restaurant_info': {
                    'name': 'Bánh Mì Sài Gòn',
                    'description': 'Bánh mì thịt nướng Sài Gòn',
                    'phone_number': '0902345678',
                    'email': 'contact@banhmi.com'
                },
                'branches': [
                    {'name': 'Chi nhánh Quận 1', 'address': '789 Nguyễn Huệ, Quận 1, TP.HCM'}
                ]
            }
        ]

        restaurants = []
        for data in restaurants_data:
            # Tạo owner
            owner = User.objects.create_user(
                password='owner123',
                role=restaurant_owner_role,
                **data['owner_info']
            )

            # Tạo restaurant
            restaurant = Restaurant.objects.create(
                owner=owner,
                **data['restaurant_info']
            )

            # Tạo branches
            for branch_data in data['branches']:
                Branch.objects.create(
                    restaurant=restaurant,
                    **branch_data
                )

            restaurants.append(restaurant)

        self.stdout.write(f'  ✓ Tạo {len(restaurants)} restaurants với branches')
        return restaurants

    def create_sample_foods(self, restaurants):
        """Tạo foods mẫu"""
        foods_data = {
            'Phở Bò Hà Nội': [
                {
                    'categories': [
                        {'name': 'Phở', 'foods': [
                            {'name': 'Phở Bò Tái', 'description': 'Phở bò tái nạm', 'price': 65000},
                            {'name': 'Phở Bò Chín', 'description': 'Phở bò chín', 'price': 60000},
                            {'name': 'Phở Gà', 'description': 'Phở gà thơm ngon', 'price': 55000}
                        ]},
                        {'name': 'Món phụ', 'foods': [
                            {'name': 'Nem Chua Rán', 'description': 'Nem chua rán giòn', 'price': 25000},
                            {'name': 'Chả Cá', 'description': 'Chả cá Hà Nội', 'price': 30000}
                        ]}
                    ]
                }
            ],
            'Bánh Mì Sài Gòn': [
                {
                    'categories': [
                        {'name': 'Bánh Mì', 'foods': [
                            {'name': 'Bánh Mì Thịt Nướng', 'description': 'Bánh mì thịt nướng Sài Gòn', 'price': 25000},
                            {'name': 'Bánh Mì Ốp La', 'description': 'Bánh mì trứng ốp la', 'price': 20000},
                            {'name': 'Bánh Mì Gà Nướng', 'description': 'Bánh mì gà nướng', 'price': 30000}
                        ]},
                        {'name': 'Nước uống', 'foods': [
                            {'name': 'Cà Phê Sữa Đá', 'description': 'Cà phê sữa đá truyền thống', 'price': 15000},
                            {'name': 'Trà Đá', 'description': 'Trà đá mát lạnh', 'price': 5000}
                        ]}
                    ]
                }
            ]
        }

        total_foods = 0
        for restaurant in restaurants:
            if restaurant.name in foods_data:
                restaurant_data = foods_data[restaurant.name][0]

                for cat_data in restaurant_data['categories']:
                    # Tạo category
                    category = FoodCategory.objects.create(
                        restaurant=restaurant,
                        name=cat_data['name']
                    )

                    # Tạo foods trong category
                    for food_data in cat_data['foods']:
                        food = Food.objects.create(
                            restaurant=restaurant,
                            category=category,
                            name=food_data['name'],
                            description=food_data['description'],
                            base_price=Decimal(str(food_data['price'])),
                            preparation_time=random.randint(10, 30)
                        )

                        # Assign food to all branches
                        for branch in restaurant.branches.all():
                            BranchFood.objects.create(
                                branch=branch,
                                food=food,
                                stock_quantity=random.randint(50, 200)
                            )

                        total_foods += 1

        self.stdout.write(f'  ✓ Tạo {total_foods} foods với categories')

    def create_sample_customizations(self, restaurants):
        """Tạo customizations mẫu"""
        customizations_data = [
            {
                'name': 'Kích cỡ',
                'type': 'SINGLE_CHOICE',
                'options': [
                    {'name': 'Nhỏ', 'price': 0},
                    {'name': 'Vừa', 'price': 5000},
                    {'name': 'To', 'price': 10000}
                ]
            },
            {
                'name': 'Độ cay',
                'type': 'SINGLE_CHOICE',
                'options': [
                    {'name': 'Không cay', 'price': 0},
                    {'name': 'Ít cay', 'price': 0},
                    {'name': 'Cay vừa', 'price': 0},
                    {'name': 'Cay nhiều', 'price': 0}
                ]
            },
            {
                'name': 'Topping thêm',
                'type': 'MULTIPLE_CHOICE',
                'options': [
                    {'name': 'Thêm thịt', 'price': 15000},
                    {'name': 'Thêm trứng', 'price': 8000},
                    {'name': 'Thêm rau', 'price': 5000}
                ]
            }
        ]

        total_customizations = 0
        for restaurant in restaurants:
            for custom_data in customizations_data:
                customization = FoodCustomization.objects.create(
                    restaurant=restaurant,
                    name=custom_data['name'],
                    customization_type=custom_data['type']
                )

                for option_data in custom_data['options']:
                    CustomizationOption.objects.create(
                        customization=customization,
                        name=option_data['name'],
                        price_adjustment=Decimal(str(option_data['price']))
                    )

                # Assign to some foods
                foods = restaurant.foods.all()[:2]  # Assign to first 2 foods
                for food in foods:
                    FoodCustomizationAssignment.objects.create(
                        food=food,
                        customization=customization
                    )

                total_customizations += 1

        self.stdout.write(f'  ✓ Tạo {total_customizations} customizations với options')

    def create_sample_customers(self):
        """Tạo customers mẫu"""
        customer_role = Role.objects.get(name='CUSTOMER')

        customers_data = [
            {
                'username': 'customer1',
                'email': 'customer1@example.com',
                'full_name': 'Nguyễn Văn A',
                'phone_number': '0912345678'
            },
            {
                'username': 'customer2',
                'email': 'customer2@example.com',
                'full_name': 'Trần Thị B',
                'phone_number': '0923456789'
            },
            {
                'username': 'customer3',
                'email': 'customer3@example.com',
                'full_name': 'Lê Văn C',
                'phone_number': '0934567890'
            }
        ]

        customers = []
        for data in customers_data:
            customer = User.objects.create_user(
                password='customer123',
                role=customer_role,
                **data
            )
            customers.append(customer)

        self.stdout.write(f'  ✓ Tạo {len(customers)} customers')
        return customers

    def create_sample_delivery_addresses(self, customers):
        """Tạo delivery addresses mẫu"""
        addresses_data = [
            'Số 1 Đại Cồ Việt, Hai Bà Trưng, Hà Nội',
            '144 Xuân Thủy, Cầu Giấy, Hà Nội',
            '91 Pasteur, Quận 1, TP.HCM',
            '25 Lê Duẩn, Quận 1, TP.HCM',
            '123 Nguyễn Văn Cừ, Quận 5, TP.HCM'
        ]

        total_addresses = 0
        for customer in customers:
            # Tạo 1-2 địa chỉ cho mỗi customer
            num_addresses = random.randint(1, 2)
            for i in range(num_addresses):
                address = random.choice(addresses_data)
                is_default = (i == 0)  # Địa chỉ đầu tiên là default

                DeliveryInformation.objects.create(
                    user=customer,
                    address_name=f'{'Nhà' if i == 0 else 'Công ty'}',
                    full_address=address,
                    phone_number=customer.phone_number,
                    is_default=is_default
                )
                total_addresses += 1

        self.stdout.write(f'  ✓ Tạo {total_addresses} delivery addresses')