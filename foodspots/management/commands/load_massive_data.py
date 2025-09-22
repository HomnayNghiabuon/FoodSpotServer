from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from foodspots.models import (
    Role, Restaurant, Branch, FoodCategory, Food,
    FoodCustomization, CustomizationOption, OrderStatus,
    Cart, SubCart, SubCartItem, Order, OrderDetail,
    CustomerChoiceFoodCustomization, FoodRating, DeliveryInformation,
    FoodCustomizationAssignment, BranchFood
)
from decimal import Decimal
import random
from datetime import datetime, timedelta
import json
import time

User = get_user_model()

class Command(BaseCommand):
    help = 'Load massive amount of realistic data for stress testing and analytics'

    def add_arguments(self, parser):
        parser.add_argument(
            '--customers',
            type=int,
            default=100,
            help='Number of customers to create (default: 100)',
        )
        parser.add_argument(
            '--restaurants',
            type=int,
            default=25,
            help='Number of restaurants to create (default: 25)',
        )
        parser.add_argument(
            '--days',
            type=int,
            default=180,
            help='Number of days of order history (default: 180)',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before loading',
        )

    def handle(self, *args, **options):
        self.num_customers = options['customers']
        self.num_restaurants = options['restaurants']
        self.num_days = options['days']

        if options['clear']:
            self.clear_data()

        self.stdout.write(f'Bắt đầu tạo dữ liệu khủng: {self.num_customers} khách hàng, {self.num_restaurants} nhà hàng, {self.num_days} ngày lịch sử...')

        # Tạo dữ liệu cơ bản
        self.create_basic_data()

        # Tạo nhiều nhà hàng
        restaurants = self.create_massive_restaurants()

        # Tạo nhiều món ăn
        self.create_massive_foods(restaurants)

        # Tạo nhiều khách hàng
        customers = self.create_massive_customers()

        # Tạo lịch sử đơn hàng dài
        orders = self.create_massive_orders(customers, restaurants)

        # Tạo đánh giá
        self.create_massive_ratings(orders)

        self.print_final_statistics()
        self.stdout.write(
            self.style.SUCCESS('✅ Đã tạo xong dữ liệu khủng!')
        )

    def clear_data(self):
        self.stdout.write('Xóa toàn bộ dữ liệu cũ...')
        models_to_clear = [
            FoodRating, CustomerChoiceFoodCustomization, OrderDetail, Order,
            SubCartItem, SubCart, Cart, DeliveryInformation, BranchFood,
            FoodCustomizationAssignment, CustomizationOption, FoodCustomization,
            Food, Branch, Restaurant
        ]

        for model in models_to_clear:
            count = model.objects.count()
            model.objects.all().delete()
            self.stdout.write(f'Xóa {count} {model.__name__}')

        # Xóa users trừ superuser
        user_count = User.objects.filter(is_superuser=False).count()
        User.objects.filter(is_superuser=False).delete()
        self.stdout.write(f'Xóa {user_count} Users')

    def create_basic_data(self):
        """Tạo dữ liệu cơ bản cần thiết"""
        # Roles
        roles_data = [
            ('CUSTOMER', 'Khách hàng'),
            ('RESTAURANT_OWNER', 'Chủ cửa hàng'),
            ('ADMIN', 'Quản trị viên'),
        ]

        for role_name, description in roles_data:
            Role.objects.get_or_create(
                name=role_name,
                defaults={'description': description}
            )

        # Order statuses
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

        for status_name, description in statuses:
            OrderStatus.objects.get_or_create(
                name=status_name,
                defaults={'description': description}
            )

        # Food categories
        categories_data = [
            ('Cơm', 'Các món cơm truyền thống và hiện đại'),
            ('Phở', 'Phở bò, phở gà và các loại phở khác'),
            ('Bún', 'Bún bò Huế, bún chả, bún riêu...'),
            ('Bánh mì', 'Bánh mì Sài Gòn, bánh mì pate...'),
            ('Mì', 'Mì Quảng, mì xào, mì tôm...'),
            ('Gỏi/Nộm', 'Gỏi cuốn, nộm đu đủ, gỏi ngó sen...'),
            ('Lẩu', 'Lẩu thái, lẩu cá, lẩu gà...'),
            ('Nướng/Quay', 'Thịt nướng, cá nướng, vịt quay...'),
            ('Đồ uống', 'Cà phê, trà, nước ép, sinh tố...'),
            ('Tráng miệng', 'Chè, bánh flan, kem...'),
            ('Món chay', 'Các món ăn chay đa dạng'),
            ('Fast Food', 'Burger, pizza, gà rán...'),
            ('Dimsum', 'Há cảo, síu mại, bánh bao...'),
            ('Hotpot', 'Lẩu Nhật, lẩu Hàn, lẩu Thái...'),
            ('BBQ', 'Thịt nướng kiểu Hàn, Nhật...'),
            ('Seafood', 'Hải sản tươi sống'),
            ('Vegetarian', 'Món chay healthy'),
            ('Dessert', 'Bánh ngọt, kem, chè...'),
        ]

        for name, description in categories_data:
            FoodCategory.objects.get_or_create(
                name=name,
                defaults={'description': description, 'is_active': True}
            )

    def create_massive_restaurants(self):
        """Tạo nhiều nhà hàng với đa dạng thể loại"""
        restaurant_owner_role = Role.objects.get(name='RESTAURANT_OWNER')

        # Template tên nhà hàng theo thể loại
        restaurant_templates = {
            'Phở': [
                'Phở Hà Nội {}', 'Phở Bò {}', 'Phở Gà {}', 'Phở Sài Gòn {}',
                'Phở Thìn {}', 'Phở Lệ {}', 'Phở 24h {}', 'Phở Cổ Truyền {}'
            ],
            'Cơm': [
                'Cơm Tấm {}', 'Cơm Gà {}', 'Cơm Sườn {}', 'Cơm Niêu {}',
                'Cơm Việt {}', 'Cơm Ngon {}', 'Cơm Mẹ Nấu {}', 'Cơm Đậm Đà {}'
            ],
            'Bún': [
                'Bún Bò Huế {}', 'Bún Chả {}', 'Bún Riêu {}', 'Bún Mắm {}',
                'Bún Thịt Nướng {}', 'Bún Đậu {}', 'Bún Cá {}', 'Bún Măng Vịt {}'
            ],
            'Fast Food': [
                'Pizza {}', 'Burger {}', 'KFC {}', 'McDonald {}',
                'Subway {}', 'Domino {}', 'Lotteria {}', 'Jollibee {}'
            ],
            'Lẩu': [
                'Lẩu Thái {}', 'Lẩu Hải Sản {}', 'Lẩu Cá {}', 'Lẩu Gà {}',
                'Lẩu Riêu Cua {}', 'Lẩu Dê {}', 'Lẩu Nấm {}', 'Lẩu Kim Chi {}'
            ],
            'BBQ': [
                'Korean BBQ {}', 'Thịt Nướng {}', 'Sumo BBQ {}', 'Gogi House {}',
                'Seoul Garden {}', 'King BBQ {}', 'Tokyo Deli {}', 'Sumo BBQ {}'
            ]
        }

        districts = [
            'Quận 1', 'Quận 2', 'Quận 3', 'Quận 4', 'Quận 5',
            'Quận 6', 'Quận 7', 'Quận 8', 'Quận 9', 'Quận 10',
            'Quận 11', 'Quận 12', 'Bình Thạnh', 'Tân Bình', 'Phú Nhuận'
        ]

        restaurants = []
        restaurant_count = 0

        # Use timestamp to ensure unique identifiers for restaurant owners
        base_timestamp = int(time.time()) % 1000000

        for category, templates in restaurant_templates.items():
            # Số lượng nhà hàng cho mỗi category
            category_count = self.num_restaurants // len(restaurant_templates)
            if category in ['Phở', 'Cơm', 'Fast Food']:  # Popular categories get more
                category_count = int(category_count * 1.5)

            for i in range(category_count):
                if restaurant_count >= self.num_restaurants:
                    break

                # Chọn template và tạo tên
                template = random.choice(templates)
                restaurant_name = template.format(random.choice([
                    'Ngon', 'Sài Gòn', 'Hà Nội', 'Miền Nam', 'Truyền Thống',
                    'Cổ Điển', 'Hiện Đại', 'Authentic', 'Premium', 'Special',
                    'Golden', 'Royal', 'Fresh', 'Delicious', 'Famous'
                ]))

                # Thời gian tạo (phân phối trong 2 năm qua)
                created_at = timezone.now() - timedelta(
                    days=random.randint(1, 730)  # 1-730 ngày trước
                )

                # Tạo owner
                username = f'owner_{base_timestamp}_{restaurant_count:03d}'
                owner_names = [
                    'Nguyễn Văn', 'Trần Thị', 'Lê Văn', 'Phạm Thị', 'Hoàng Văn',
                    'Vũ Thị', 'Đặng Văn', 'Bùi Thị', 'Dương Văn', 'Lý Thị'
                ]
                owner_name = f'{random.choice(owner_names)} {chr(65 + restaurant_count % 26)}'

                # Generate unique phone number for restaurant owner
                phone_number = f'091{(base_timestamp + restaurant_count) % 10000000:07d}'
                while User.objects.filter(phone_number=phone_number).exists():
                    base_timestamp += 1
                    phone_number = f'091{(base_timestamp + restaurant_count) % 10000000:07d}'

                user, created = User.objects.get_or_create(
                    username=username,
                    defaults={
                        'full_name': owner_name,
                        'phone_number': phone_number,
                        'email': f'{username}@gmail.com',
                        'role': restaurant_owner_role,
                        'created_at': created_at
                    }
                )

                if created:
                    user.set_password('123456')
                    user.save()

                # Tạo restaurant
                restaurant, created = Restaurant.objects.get_or_create(
                    owner=user,
                    defaults={
                        'name': restaurant_name,
                        'description': f'{restaurant_name} - Món {category.lower()} ngon, giá hợp lý, phục vụ tận tình',
                        'phone_number': user.phone_number,
                        'email': user.email,
                        'is_active': random.choice([True, True, True, False]),  # 75% active
                        'created_at': created_at
                    }
                )

                # Tạo 1-3 chi nhánh
                num_branches = random.choices([1, 2, 3], weights=[60, 30, 10])[0]
                for branch_idx in range(num_branches):
                    branch_name = 'Chi nhánh chính' if branch_idx == 0 else f'Chi nhánh {branch_idx + 1}'
                    district = random.choice(districts)

                    Branch.objects.get_or_create(
                        restaurant=restaurant,
                        name=branch_name,
                        defaults={
                            'address': f'{random.randint(1, 999)} Đường {random.choice(["Nguyễn Trãi", "Lê Lợi", "Hai Bà Trưng", "Cách Mạng Tháng 8"])}, {district}, TP.HCM',
                            'phone_number': user.phone_number,
                            'is_open': True,
                            'opening_time': '08:00',
                            'closing_time': '22:00',
                            'created_at': created_at + timedelta(days=random.randint(0, 30))
                        }
                    )

                restaurants.append(restaurant)
                restaurant_count += 1

                if restaurant_count % 10 == 0:
                    self.stdout.write(f'Đã tạo {restaurant_count}/{self.num_restaurants} nhà hàng')

        self.stdout.write(f'✅ Tạo {len(restaurants)} nhà hàng')
        return restaurants

    def create_massive_foods(self, restaurants):
        """Tạo nhiều món ăn cho các nhà hàng"""
        categories = {cat.name: cat for cat in FoodCategory.objects.all()}

        # Templates món ăn theo category
        food_templates = {
            'Phở': [
                ('Phở Bò Tái', 45000, 'Phở bò với thịt tái mềm, nước dùng thanh ngọt'),
                ('Phở Bò Chín', 45000, 'Phở bò với thịt chín mềm, thơm ngon'),
                ('Phở Gà', 40000, 'Phở gà truyền thống, thịt gà ta thơm ngon'),
                ('Phở Đặc Biệt', 55000, 'Phở đầy đủ tái, chín, gân, sách, viên bò'),
                ('Phở Cuốn', 35000, 'Bánh phở cuốn với thịt bò, rau thơm'),
                ('Phở Xào', 38000, 'Bánh phở xào với thịt bò, rau cải'),
            ],
            'Cơm': [
                ('Cơm Tấm Sườn', 35000, 'Cơm tấm với sườn nướng thơm, chả trứng'),
                ('Cơm Gà Nướng', 38000, 'Cơm với gà nướng mật ong'),
                ('Cơm Bì Chả', 30000, 'Cơm tấm với bì, chả trứng'),
                ('Cơm Đặc Biệt', 45000, 'Cơm tấm đầy đủ sườn, chả, bì'),
                ('Cơm Gà Teriyaki', 42000, 'Cơm với gà sốt teriyaki'),
                ('Cơm Cá Nướng', 40000, 'Cơm với cá nướng la-lot'),
            ],
            'Bún': [
                ('Bún Bò Huế', 48000, 'Bún bò Huế chuẩn vị cố đô'),
                ('Bún Chả Hà Nội', 45000, 'Bún chả truyền thống Hà Nội'),
                ('Bún Riêu Cua', 42000, 'Bún riêu cua đồng ngon ngọt'),
                ('Bún Thịt Nướng', 40000, 'Bún với thịt nướng thơm lừng'),
                ('Bún Mắm', 38000, 'Bún mắm đậm đà miền Tây'),
                ('Bún Đậu Mắm Tôm', 35000, 'Bún đậu với mắm tôm đặc biệt'),
            ],
            'Fast Food': [
                ('Burger Bò', 45000, 'Burger bò với phô mai, rau sống'),
                ('Burger Gà', 40000, 'Burger gà giòn với sốt đặc biệt'),
                ('Pizza Pepperoni', 120000, 'Pizza với pepperoni, phô mai'),
                ('Pizza Hải Sản', 140000, 'Pizza với tôm, mực, cua'),
                ('Gà Rán (2 miếng)', 35000, 'Gà rán giòn tan, cay nồng'),
                ('Khoai Tây Chiên', 20000, 'Khoai tây chiên giòn rụm'),
            ],
            'Lẩu': [
                ('Lẩu Thái Tom Yum', 180000, 'Lẩu Thái chua cay đặc trưng'),
                ('Lẩu Hải Sản', 220000, 'Lẩu hải sản tươi ngon'),
                ('Lẩu Gà Lá É', 160000, 'Lẩu gà lá é thơm nức'),
                ('Lẩu Cá Hú', 200000, 'Lẩu cá hú đậm đà'),
                ('Lẩu Riêu Cua', 170000, 'Lẩu riêu cua đồng'),
                ('Lẩu Kim Chi', 150000, 'Lẩu kim chi chua cay Hàn Quốc'),
            ],
            'BBQ': [
                ('Thịt Bò Nướng', 160000, 'Thịt bò Mỹ nướng than hoa'),
                ('Thịt Heo Nướng', 140000, 'Thịt heo ba chỉ nướng'),
                ('Sườn Nướng BBQ', 180000, 'Sườn bò nướng sốt BBQ'),
                ('Gà Nướng Mật Ong', 120000, 'Gà ta nướng mật ong'),
                ('Combo BBQ', 250000, 'Combo thịt nướng đa dạng'),
                ('Tôm Nướng', 200000, 'Tôm sú nướng muối ớt'),
            ]
        }

        # Đồ uống chung
        common_drinks = [
            ('Cà Phê Đen', 15000, 'Cà phê phin truyền thống'),
            ('Cà Phê Sữa', 18000, 'Cà phê sữa đá thơm ngon'),
            ('Trà Đá', 0, 'Trà đá miễn phí'),
            ('Nước Cam', 25000, 'Nước cam tươi ép'),
            ('Coca Cola', 12000, 'Nước ngọt có gas'),
            ('Pepsi', 12000, 'Nước ngọt có gas'),
            ('Nước Suối', 8000, 'Nước suối tinh khiết'),
            ('Trà Sữa', 35000, 'Trà sữa trân châu'),
        ]

        foods_created = 0

        for restaurant in restaurants:
            # Xác định category chính của nhà hàng
            main_category = None
            for cat_name in food_templates.keys():
                if cat_name.lower() in restaurant.name.lower():
                    main_category = cat_name
                    break

            if not main_category:
                main_category = random.choice(list(food_templates.keys()))

            # Tạo món ăn chính (4-8 món)
            if main_category in food_templates:
                main_foods = food_templates[main_category]
                num_main_foods = random.randint(4, min(8, len(main_foods)))
                selected_foods = random.sample(main_foods, num_main_foods)

                for name, base_price, description in selected_foods:
                    # Biến đổi giá một chút
                    price_variation = random.uniform(0.8, 1.2)
                    final_price = int(base_price * price_variation / 1000) * 1000

                    food_created_at = restaurant.created_at + timedelta(
                        days=random.randint(1, 60)
                    )

                    food, created = Food.objects.get_or_create(
                        restaurant=restaurant,
                        name=name,
                        defaults={
                            'category': categories[main_category],
                            'description': description,
                            'base_price': Decimal(str(final_price)),
                            'preparation_time': random.randint(10, 30),
                            'is_available': random.choice([True, True, True, False]),  # 75% available
                            'created_at': food_created_at
                        }
                    )

                    if created:
                        foods_created += 1
                        # Tạo customizations
                        self.create_food_customizations(food)

            # Thêm đồ uống (3-6 món)
            num_drinks = random.randint(3, 6)
            selected_drinks = random.sample(common_drinks, num_drinks)

            for name, price, description in selected_drinks:
                food, created = Food.objects.get_or_create(
                    restaurant=restaurant,
                    name=name,
                    defaults={
                        'category': categories['Đồ uống'],
                        'description': description,
                        'base_price': Decimal(str(price)),
                        'preparation_time': random.randint(2, 8),
                        'is_available': True,
                        'created_at': restaurant.created_at + timedelta(days=random.randint(1, 30))
                    }
                )
                if created:
                    foods_created += 1

            if foods_created % 50 == 0:
                self.stdout.write(f'Đã tạo {foods_created} món ăn')

        self.stdout.write(f'✅ Tạo {foods_created} món ăn')

    def create_food_customizations(self, food):
        """Tạo customizations cho món ăn"""
        restaurant = food.restaurant

        # Size customization (80% món có)
        if random.random() < 0.8:
            size_custom, created = FoodCustomization.objects.get_or_create(
                restaurant=restaurant,
                name='Size',
                defaults={
                    'customization_type': 'SINGLE_CHOICE',
                    'is_required': True,
                    'is_active': True
                }
            )

            if created:
                size_options = [
                    ('Nhỏ (S)', -5000),
                    ('Vừa (M)', 0),
                    ('Lớn (L)', 8000),
                    ('Siêu lớn (XL)', 15000),
                ]

                for option_name, price_adj in size_options:
                    CustomizationOption.objects.create(
                        customization=size_custom,
                        name=option_name,
                        price_adjustment=Decimal(str(price_adj)),
                        is_available=True
                    )

            FoodCustomizationAssignment.objects.get_or_create(
                food=food,
                customization=size_custom,
                defaults={'is_required': True}
            )

        # Độ cay (60% món có)
        if random.random() < 0.6:
            spice_custom, created = FoodCustomization.objects.get_or_create(
                restaurant=restaurant,
                name='Độ cay',
                defaults={
                    'customization_type': 'SINGLE_CHOICE',
                    'is_required': False,
                    'is_active': True
                }
            )

            if created:
                spice_options = [
                    ('Không cay', 0),
                    ('Cay nhẹ', 0),
                    ('Cay vừa', 2000),
                    ('Cay nhiều', 5000),
                ]

                for option_name, price_adj in spice_options:
                    CustomizationOption.objects.create(
                        customization=spice_custom,
                        name=option_name,
                        price_adjustment=Decimal(str(price_adj)),
                        is_available=True
                    )

            FoodCustomizationAssignment.objects.get_or_create(
                food=food,
                customization=spice_custom,
                defaults={'is_required': False}
            )

    def create_massive_customers(self):
        """Tạo nhiều khách hàng"""
        customer_role = Role.objects.get(name='CUSTOMER')

        # Vietnamese names
        first_names = [
            'Nguyễn', 'Trần', 'Lê', 'Phạm', 'Hoàng', 'Huỳnh', 'Phan', 'Vũ',
            'Võ', 'Đặng', 'Bùi', 'Đỗ', 'Hồ', 'Ngô', 'Dương', 'Lý'
        ]

        middle_names_male = ['Văn', 'Đức', 'Quang', 'Minh', 'Thành', 'Hữu', 'Công', 'Xuân']
        middle_names_female = ['Thị', 'Thu', 'Kim', 'Hồng', 'Lan', 'Mai', 'Linh', 'Phương']

        last_names = [
            'An', 'Bình', 'Cường', 'Dũng', 'Đức', 'Giang', 'Hải', 'Hùng',
            'Khoa', 'Long', 'Minh', 'Nam', 'Phong', 'Quang', 'Sơn', 'Thành',
            'Tùng', 'Vũ', 'Anh', 'Bảo', 'Chi', 'Dung', 'Giang', 'Hà',
            'Hương', 'Linh', 'Mai', 'Nga', 'Oanh', 'Phương', 'Quyên', 'Thảo',
            'Trang', 'Uyên', 'Vân', 'Yến'
        ]

        customers = []
        domains = ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com']

        # Use timestamp to ensure unique identifiers for customers (different from restaurant owners)
        base_timestamp = int(time.time()) % 1000000 + 100000  # Offset to avoid conflicts with restaurant owners

        for i in range(self.num_customers):
            # Random gender
            gender = random.choice(['M', 'F'])

            # Generate name
            first_name = random.choice(first_names)
            if gender == 'M':
                middle_name = random.choice(middle_names_male)
            else:
                middle_name = random.choice(middle_names_female)
            last_name = random.choice(last_names)

            full_name = f'{first_name} {middle_name} {last_name}'
            username = f'user_{base_timestamp}_{i:05d}'

            # Random registration time (trong 2 năm qua)
            created_at = timezone.now() - timedelta(
                days=random.randint(1, 730)
            )

            # Generate unique phone number for customer
            phone_number = f'092{(base_timestamp + i) % 10000000:07d}'
            while User.objects.filter(phone_number=phone_number).exists():
                base_timestamp += 1
                phone_number = f'092{(base_timestamp + i) % 10000000:07d}'

            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'full_name': full_name,
                    'email': f'{username}@{random.choice(domains)}',
                    'phone_number': phone_number,
                    'gender': gender,
                    'role': customer_role,
                    'date_of_birth': datetime(
                        1980 + random.randint(0, 25),
                        random.randint(1, 12),
                        random.randint(1, 28)
                    ).date(),
                    'created_at': created_at
                }
            )

            if created:
                user.set_password('123456')
                user.save()
                customers.append(user)

                # Tạo địa chỉ giao hàng
                self.create_delivery_addresses(user, created_at)

                if len(customers) % 50 == 0:
                    self.stdout.write(f'Đã tạo {len(customers)}/{self.num_customers} khách hàng')

        self.stdout.write(f'✅ Tạo {len(customers)} khách hàng')
        return customers

    def create_delivery_addresses(self, customer, created_at):
        """Tạo địa chỉ giao hàng"""
        districts = [
            'Quận 1', 'Quận 2', 'Quận 3', 'Quận 4', 'Quận 5',
            'Quận 7', 'Bình Thạnh', 'Tân Bình', 'Phú Nhuận'
        ]

        streets = [
            'Nguyễn Trãi', 'Lê Lợi', 'Hai Bà Trưng', 'Cách Mạng Tháng 8',
            'Nguyễn Huệ', 'Đồng Khởi', 'Lý Tự Trọng', 'Pasteur'
        ]

        # Địa chỉ nhà
        home_address = f'{random.randint(1, 999)} {random.choice(streets)}, {random.choice(districts)}, TP.HCM'

        DeliveryInformation.objects.create(
            user=customer,
            address_name='Nhà riêng',
            full_address=home_address,
            phone_number=customer.phone_number,
            is_default=True,
            created_at=created_at + timedelta(days=random.randint(0, 7))
        )

        # 50% có địa chỉ văn phòng
        if random.random() < 0.5:
            office_address = f'Tầng {random.randint(1, 20)}, Tòa nhà {random.choice(["ABC", "XYZ", "DEF"])}, {random.randint(1, 999)} {random.choice(streets)}, {random.choice(districts)}, TP.HCM'

            DeliveryInformation.objects.create(
                user=customer,
                address_name='Văn phòng',
                full_address=office_address,
                phone_number=customer.phone_number,
                is_default=False,
                created_at=created_at + timedelta(days=random.randint(7, 60))
            )

    def create_massive_orders(self, customers, restaurants):
        """Tạo số lượng lớn đơn hàng với pattern thực tế"""
        statuses = {status.name: status for status in OrderStatus.objects.all()}
        orders = []

        # Pattern đơn hàng theo từng ngày
        for days_ago in range(self.num_days):
            current_date = timezone.now() - timedelta(days=days_ago)
            weekday = current_date.weekday()

            # Số đơn hàng theo ngày trong tuần
            if weekday < 5:  # Thứ 2-6
                base_orders = random.randint(20, 40)
            elif weekday == 5:  # Thứ 7
                base_orders = random.randint(30, 50)
            else:  # Chủ nhật
                base_orders = random.randint(25, 45)

            # Tăng đơn hàng theo thời gian (business growth)
            growth_factor = 1 + (self.num_days - days_ago) / (self.num_days * 2)
            daily_orders = int(base_orders * growth_factor)

            # Phân phối theo giờ
            hourly_distribution = {
                11: 0.10, 12: 0.20, 13: 0.15,  # Trưa
                17: 0.08, 18: 0.15, 19: 0.20, 20: 0.12  # Tối
            }

            for hour, percentage in hourly_distribution.items():
                hour_orders = int(daily_orders * percentage)

                for _ in range(hour_orders):
                    # Chọn khách hàng và nhà hàng
                    customer = self.weighted_customer_choice(customers, current_date)
                    restaurant = self.weighted_restaurant_choice(restaurants, current_date)

                    if not customer or not restaurant:
                        continue

                    # Tạo đơn hàng
                    order = self.create_realistic_order(
                        customer, restaurant, current_date, hour, days_ago, statuses
                    )

                    if order:
                        orders.append(order)

            if len(orders) % 1000 == 0:
                self.stdout.write(f'Đã tạo {len(orders)} đơn hàng')

        self.stdout.write(f'✅ Tạo {len(orders)} đơn hàng')
        return orders

    def weighted_customer_choice(self, customers, order_date):
        """Chọn khách hàng có trọng số"""
        eligible_customers = [c for c in customers if c.created_at <= order_date]
        if not eligible_customers:
            return None

        # Khách cũ có khả năng order cao hơn
        weights = []
        for customer in eligible_customers:
            days_registered = (order_date - customer.created_at).days
            weight = min(days_registered / 30 + 1, 6)
            weights.append(weight)

        return random.choices(eligible_customers, weights=weights)[0]

    def weighted_restaurant_choice(self, restaurants, order_date):
        """Chọn nhà hàng có trọng số"""
        eligible_restaurants = [r for r in restaurants if r.created_at <= order_date and r.is_active]
        if not eligible_restaurants:
            return None

        # Nhà hàng cũ và có rating cao hơn được ưu tiên
        weights = []
        for restaurant in eligible_restaurants:
            days_open = (order_date - restaurant.created_at).days
            weight = min(days_open / 30 + 1, 5)
            weights.append(weight)

        return random.choices(eligible_restaurants, weights=weights)[0]

    def create_realistic_order(self, customer, restaurant, order_date, hour, days_ago, statuses):
        """Tạo một đơn hàng thực tế"""
        # Lấy địa chỉ giao hàng
        delivery_info = customer.delivery_addresses.filter(is_default=True).first()
        if not delivery_info:
            return None

        # Tạo mã đơn hàng
        import time
        order_code = f'FS{int(time.time() * 1000000) % 1000000:06d}'
        while Order.objects.filter(order_code=order_code).exists():
            order_code = f'FS{int(time.time() * 1000000) % 1000000:06d}'

        # Thời gian đặt hàng
        order_time = order_date.replace(
            hour=hour,
            minute=random.randint(0, 59),
            second=random.randint(0, 59)
        )

        # Chọn trạng thái
        if days_ago == 0:
            status = random.choice([
                statuses['PENDING'], statuses['CONFIRMED'],
                statuses['PREPARING'], statuses['READY']
            ])
        elif days_ago <= 2:
            status = random.choices(
                [statuses['DELIVERED'], statuses['CANCELLED']],
                weights=[85, 15]
            )[0]
        else:
            status = random.choices(
                [statuses['DELIVERED'], statuses['CANCELLED']],
                weights=[90, 10]
            )[0]

        # Tạo đơn hàng
        order = Order.objects.create(
            customer=customer,
            restaurant=restaurant,
            branch=restaurant.branches.first(),
            order_code=order_code,
            delivery_name=customer.full_name,
            delivery_phone=delivery_info.phone_number,
            delivery_address=delivery_info.full_address,
            payment_method=random.choices(
                ['CASH', 'MOMO', 'BANK_TRANSFER'],
                weights=[45, 35, 20]
            )[0],
            subtotal=Decimal('0'),
            delivery_fee=Decimal('15000'),
            total_amount=Decimal('0'),
            status=status,
            note='',
            created_at=order_time
        )

        # Tạo chi tiết đơn hàng
        subtotal = self.create_order_details(order)

        # Cập nhật tổng tiền
        delivery_fee = Decimal('15000') if subtotal < 100000 else Decimal('0')
        order.subtotal = subtotal
        order.delivery_fee = delivery_fee
        order.total_amount = subtotal + delivery_fee

        # Cập nhật thời gian
        if status.name in ['CONFIRMED', 'PREPARING', 'READY', 'DELIVERING', 'DELIVERED']:
            order.confirmed_at = order_time + timedelta(minutes=random.randint(5, 30))

        if status.name == 'DELIVERED':
            order.delivered_at = order_time + timedelta(minutes=random.randint(30, 120))

        order.save()
        return order

    def create_order_details(self, order):
        """Tạo chi tiết đơn hàng"""
        restaurant_foods = Food.objects.filter(
            restaurant=order.restaurant,
            is_available=True
        )

        if not restaurant_foods.exists():
            return Decimal('0')

        # Số món (1-4, thiên về 1-2)
        num_items = random.choices([1, 2, 3, 4], weights=[45, 35, 15, 5])[0]
        selected_foods = random.sample(
            list(restaurant_foods),
            min(num_items, restaurant_foods.count())
        )

        total_subtotal = Decimal('0')

        for food in selected_foods:
            quantity = random.choices([1, 2, 3], weights=[70, 25, 5])[0]
            item_price = food.base_price

            # Áp dụng customizations (60% chance)
            customizations_data = []
            if random.random() < 0.6:
                assignments = FoodCustomizationAssignment.objects.filter(food=food)
                for assignment in assignments:
                    if assignment.is_required or random.random() < 0.4:
                        options = assignment.customization.options.filter(is_available=True)
                        if options.exists():
                            option = random.choice(list(options))
                            item_price += option.price_adjustment
                            customizations_data.append({
                                'group': assignment.customization.name,
                                'option': option.name,
                                'price': float(option.price_adjustment)
                            })

            subtotal = item_price * quantity
            total_subtotal += subtotal

            OrderDetail.objects.create(
                order=order,
                food_name=food.name,
                food_price=item_price,
                quantity=quantity,
                customizations=json.dumps(customizations_data, ensure_ascii=False),
                note='',
                subtotal=subtotal
            )

        return total_subtotal

    def create_massive_ratings(self, orders):
        """Tạo đánh giá cho đơn hàng"""
        delivered_orders = [o for o in orders if o.status.name == 'DELIVERED' and o.delivered_at]

        # 60% đơn hàng có rating
        rated_orders = random.sample(delivered_orders, int(len(delivered_orders) * 0.6))

        ratings_created = 0

        for order in rated_orders:
            order_details = order.details.all()

            for detail in order_details:
                # 70% món có rating
                if random.random() < 0.7:
                    # Phân phối điểm
                    rating_score = random.choices(
                        [1, 2, 3, 4, 5],
                        weights=[2, 5, 15, 40, 38]
                    )[0]

                    # Comments theo điểm
                    comments = {
                        5: ['Tuyệt vời!', 'Ngon lắm!', '5 sao!', 'Sẽ đặt lại!'],
                        4: ['Ngon', 'Tốt', 'Hài lòng', 'Ổn'],
                        3: ['Bình thường', 'Tạm được', 'OK'],
                        2: ['Chưa ưng', 'Cần cải thiện', 'Tạm'],
                        1: ['Không ngon', 'Thất vọng', 'Kém']
                    }

                    comment = random.choice(comments[rating_score]) if random.random() < 0.6 else ''

                    rating_time = order.delivered_at + timedelta(
                        hours=random.randint(1, 48)
                    )

                    FoodRating.objects.create(
                        order=order,
                        customer=order.customer,
                        food_name=detail.food_name,
                        rating=rating_score,
                        comment=comment,
                        created_at=rating_time
                    )

                    ratings_created += 1

            if ratings_created % 500 == 0:
                self.stdout.write(f'Đã tạo {ratings_created} đánh giá')

        self.stdout.write(f'✅ Tạo {ratings_created} đánh giá')

    def print_final_statistics(self):
        """In thống kê cuối cùng"""
        self.stdout.write('\n🎉 THỐNG KÊ DỮ LIỆU KHỦNG 🎉')
        self.stdout.write('=' * 50)
        self.stdout.write(f'👥 Tổng Users: {User.objects.count():,}')
        self.stdout.write(f'🏪 Tổng Restaurants: {Restaurant.objects.count():,}')
        self.stdout.write(f'🏢 Tổng Branches: {Branch.objects.count():,}')
        self.stdout.write(f'🍜 Tổng Foods: {Food.objects.count():,}')
        self.stdout.write(f'⚙️ Tổng Customizations: {FoodCustomization.objects.count():,}')
        self.stdout.write(f'📦 Tổng Orders: {Order.objects.count():,}')
        self.stdout.write(f'📝 Tổng Order Details: {OrderDetail.objects.count():,}')
        self.stdout.write(f'⭐ Tổng Ratings: {FoodRating.objects.count():,}')

        # Thống kê theo thời gian
        now = timezone.now()
        orders_last_30 = Order.objects.filter(created_at__gte=now - timedelta(days=30)).count()
        orders_last_7 = Order.objects.filter(created_at__gte=now - timedelta(days=7)).count()

        self.stdout.write(f'\n📊 Orders (30 ngày): {orders_last_30:,}')
        self.stdout.write(f'📊 Orders (7 ngày): {orders_last_7:,}')

        # Thống kê trạng thái
        self.stdout.write('\n📈 Trạng thái đơn hàng:')
        for status in OrderStatus.objects.all():
            count = Order.objects.filter(status=status).count()
            self.stdout.write(f'   {status.get_name_display()}: {count:,}')

        # Doanh thu tổng
        total_revenue = Order.objects.filter(
            status__name='DELIVERED'
        ).aggregate(
            total=models.Sum('total_amount')
        )['total'] or 0

        self.stdout.write(f'\n💰 Tổng doanh thu: {total_revenue:,.0f} VNĐ')
        self.stdout.write('=' * 50)