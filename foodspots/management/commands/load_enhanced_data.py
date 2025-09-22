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

User = get_user_model()

class Command(BaseCommand):
    help = 'Load enhanced data with realistic time distribution'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before loading new data',
        )

    def handle(self, *args, **options):
        if options['clear']:
            self.clear_data()

        self.stdout.write('Bat dau tao du lieu nang cao voi phan phoi thoi gian...')

        # Tạo dữ liệu cơ bản
        self.create_basic_data()

        # Tạo nhiều nhà hàng hơn với thời gian tạo khác nhau
        restaurants = self.create_restaurants_with_timeline()

        # Tạo món ăn phong phú hơn
        self.create_diverse_foods(restaurants)

        # Tạo khách hàng với thời gian đăng ký khác nhau
        customers = self.create_customers_with_timeline()

        # Tạo đơn hàng với pattern thực tế
        orders = self.create_realistic_orders(customers, restaurants)

        # Tạo đánh giá với timing thực tế
        self.create_realistic_ratings(orders)

        self.print_statistics()
        self.stdout.write(
            self.style.SUCCESS('Da tao xong du lieu nang cao!')
        )

    def clear_data(self):
        self.stdout.write('Xoa du lieu cu...')
        models_to_clear = [
            FoodRating, CustomerChoiceFoodCustomization, OrderDetail, Order,
            SubCartItem, SubCart, Cart, DeliveryInformation, BranchFood,
            FoodCustomizationAssignment, CustomizationOption, FoodCustomization,
            Food, Branch, Restaurant
        ]

        for model in models_to_clear:
            model.objects.all().delete()

        # Xóa users trừ superuser
        User.objects.filter(is_superuser=False).delete()

    def create_basic_data(self):
        """Tạo dữ liệu cơ bản"""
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

        # Tạo categories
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
        ]

        for name, description in categories_data:
            FoodCategory.objects.get_or_create(
                name=name,
                defaults={'description': description, 'is_active': True}
            )

    def create_restaurants_with_timeline(self):
        """Tạo nhà hàng với timeline khác nhau"""
        restaurant_owner_role = Role.objects.get(name='RESTAURANT_OWNER')

        restaurants_data = [
            # Nhà hàng cũ (6-12 tháng)
            {
                'name': 'Phở Hà Nội Cổ Truyền',
                'description': 'Quán phở truyền thống Hà Nội từ 1960, nước dùng đậm đà',
                'created_months_ago': 12,
                'phone': '0241234567',
                'email': 'phohanoi@gmail.com',
                'owner_username': 'phohanoi_owner',
                'owner_name': 'Nguyễn Văn Phở'
            },
            {
                'name': 'Cơm Tấm Sài Gòn Xưa',
                'description': 'Cơm tấm authentic Sài Gòn, sườn nướng thơm ngon',
                'created_months_ago': 10,
                'phone': '0281234567',
                'email': 'comtamsaigon@gmail.com',
                'owner_username': 'comtam_owner',
                'owner_name': 'Trần Thị Cơm'
            },
            {
                'name': 'Bún Bò Huế Đậm Đà',
                'description': 'Bún bò Huế đúng vị cố đô, cay nồng đặc trưng',
                'created_months_ago': 8,
                'phone': '0234567890',
                'email': 'bunbohue@gmail.com',
                'owner_username': 'bunbohue_owner',
                'owner_name': 'Lê Văn Bún'
            },
            # Nhà hàng trung bình (3-6 tháng)
            {
                'name': 'Bánh Mì 37 Nguyễn Trãi',
                'description': 'Bánh mì Sài Gòn từ 1958, giòn tan thơm ngon',
                'created_months_ago': 6,
                'phone': '0287654321',
                'email': 'banhmi37@gmail.com',
                'owner_username': 'banhmi_owner',
                'owner_name': 'Huỳnh Thị Bánh'
            },
            {
                'name': 'Lẩu Thái Tom Yum',
                'description': 'Lẩu Thái chua cay, tôm tươi rau sống',
                'created_months_ago': 5,
                'phone': '0276543210',
                'email': 'lauthai@gmail.com',
                'owner_username': 'lauthai_owner',
                'owner_name': 'Ngô Văn Lẩu'
            },
            {
                'name': 'Dimsum Hongkong Style',
                'description': 'Dimsum Hongkong chính gốc, há cảo tôm thịt',
                'created_months_ago': 4,
                'phone': '0266543210',
                'email': 'dimsum@gmail.com',
                'owner_username': 'dimsum_owner',
                'owner_name': 'Lý Thị Dimsum'
            },
            # Nhà hàng mới (0-3 tháng)
            {
                'name': 'Pizza Italia Authentic',
                'description': 'Pizza Italia chính hiệu, lò nướng gỗ',
                'created_months_ago': 3,
                'phone': '0255543210',
                'email': 'pizza@gmail.com',
                'owner_username': 'pizza_owner',
                'owner_name': 'Mario Giuseppe'
            },
            {
                'name': 'Sushi Edo Premium',
                'description': 'Sushi Nhật Bản cao cấp, cá tươi hàng ngày',
                'created_months_ago': 2,
                'phone': '0244543210',
                'email': 'sushi@gmail.com',
                'owner_username': 'sushi_owner',
                'owner_name': 'Tanaka Hiroshi'
            },
            {
                'name': 'Korean BBQ Seoul',
                'description': 'Thịt nướng Hàn Quốc, kimchi tự làm',
                'created_months_ago': 1,
                'phone': '0233543210',
                'email': 'korean@gmail.com',
                'owner_username': 'korean_owner',
                'owner_name': 'Park Min Jun'
            },
            {
                'name': 'Healthy Salad Bar',
                'description': 'Salad tươi ngon, thực phẩm organic',
                'created_months_ago': 0.5,  # 2 tuần trước
                'phone': '0222543210',
                'email': 'salad@gmail.com',
                'owner_username': 'salad_owner',
                'owner_name': 'Emma Wilson'
            }
        ]

        restaurants = []
        for data in restaurants_data:
            # Tính thời gian tạo
            created_at = timezone.now() - timedelta(days=int(data['created_months_ago'] * 30))

            # Tạo owner
            user, created = User.objects.get_or_create(
                username=data['owner_username'],
                defaults={
                    'full_name': data['owner_name'],
                    'phone_number': data['phone'],
                    'email': data['email'],
                    'role': restaurant_owner_role,
                    'created_at': created_at
                }
            )

            # Tạo restaurant
            restaurant, created = Restaurant.objects.get_or_create(
                owner=user,
                defaults={
                    'name': data['name'],
                    'description': data['description'],
                    'phone_number': data['phone'],
                    'email': data['email'],
                    'is_active': True,
                    'created_at': created_at
                }
            )

            # Tạo chi nhánh
            branch, created = Branch.objects.get_or_create(
                restaurant=restaurant,
                name='Chi nhánh chính',
                defaults={
                    'address': f'123 Đường {restaurant.name[:10]}, Quận {random.randint(1,12)}, TP.HCM',
                    'phone_number': data['phone'],
                    'is_open': True,
                    'opening_time': '08:00',
                    'closing_time': '22:00',
                    'created_at': created_at
                }
            )

            restaurants.append(restaurant)
            if created:
                self.stdout.write(f'Tao nha hang: {data["name"]} ({data["created_months_ago"]} thang truoc)')

        return restaurants

    def create_diverse_foods(self, restaurants):
        """Tạo món ăn đa dạng cho từng nhà hàng"""
        categories = {cat.name: cat for cat in FoodCategory.objects.all()}

        foods_by_restaurant = {
            'Phở Hà Nội Cổ Truyền': {
                'category': 'Phở',
                'foods': [
                    ('Phở Bò Tái', 45000, 'Phở bò với thịt tái mềm, nước dùng thanh ngọt', 15),
                    ('Phở Bò Chín', 45000, 'Phở bò với thịt chín mềm, thơm ngon', 15),
                    ('Phở Gà', 40000, 'Phở gà truyền thống, thịt gà ta thơm ngon', 12),
                    ('Phở Đặc Biệt', 55000, 'Phở đầy đủ tái, chín, gân, sách, viên bò', 15),
                    ('Phở Cuốn', 35000, 'Bánh phở cuốn với thịt bò, rau thơm', 10),
                ]
            },
            'Cơm Tấm Sài Gòn Xưa': {
                'category': 'Cơm',
                'foods': [
                    ('Cơm Tấm Sườn Nướng', 35000, 'Cơm tấm với sườn nướng thơm, chả trứng, bì', 20),
                    ('Cơm Tấm Bì Chả', 30000, 'Cơm tấm với bì, chả trứng', 15),
                    ('Cơm Tấm Gà Nướng', 38000, 'Cơm tấm với gà nướng mật ong', 25),
                    ('Cơm Tấm Đặc Biệt', 45000, 'Cơm tấm đầy đủ sườn, chả, bì, trứng', 25),
                ]
            },
            'Bún Bò Huế Đậm Đà': {
                'category': 'Bún',
                'foods': [
                    ('Bún Bò Huế Đặc Biệt', 48000, 'Bún bò Huế chuẩn vị cố đô', 15),
                    ('Bún Bò Huế Chả Cua', 45000, 'Bún bò Huế với chả cua đặc sản', 15),
                    ('Bún Bò Huế Vegetarian', 40000, 'Bún bò Huế chay, đậu hũ nấm', 15),
                ]
            },
            'Bánh Mì 37 Nguyễn Trãi': {
                'category': 'Bánh mì',
                'foods': [
                    ('Bánh Mì Thịt Nướng', 15000, 'Bánh mì giòn với thịt nướng thơm', 5),
                    ('Bánh Mì Pate', 12000, 'Bánh mì pate classic Sài Gòn', 3),
                    ('Bánh Mì Đặc Biệt', 25000, 'Bánh mì với jambon, pate, thịt nguội', 8),
                    ('Bánh Mì Xíu Mại', 18000, 'Bánh mì với xíu mại sốt cà chua', 7),
                ]
            },
            'Lẩu Thái Tom Yum': {
                'category': 'Lẩu',
                'foods': [
                    ('Lẩu Tom Yum Tôm', 180000, 'Lẩu Thái chua cay với tôm tươi', 25),
                    ('Lẩu Thái Hải Sản', 220000, 'Lẩu Thái với tôm, cua, mực, cá', 30),
                    ('Lẩu Thái Gà', 160000, 'Lẩu Thái với thịt gà, nấm', 25),
                ]
            },
            'Dimsum Hongkong Style': {
                'category': 'Dimsum',
                'foods': [
                    ('Há Cảo Tôm', 45000, 'Há cảo tôm tươi, bánh trong suốt', 15),
                    ('Síu Mại', 40000, 'Síu mại thịt heo, tôm băm', 15),
                    ('Bánh Bao Char Siu', 35000, 'Bánh bao nhân thịt xá xíu', 20),
                    ('Chân Gà Dim Sum', 38000, 'Chân gà hầm nấm hương', 25),
                ]
            },
            'Pizza Italia Authentic': {
                'category': 'Fast Food',
                'foods': [
                    ('Pizza Margherita', 120000, 'Pizza cổ điển với cà chua, mozzarella', 20),
                    ('Pizza Pepperoni', 140000, 'Pizza với pepperoni, phô mai', 20),
                    ('Pizza 4 Season', 160000, 'Pizza 4 mùa với nhiều topping', 25),
                    ('Pasta Carbonara', 90000, 'Mì Ý với sốt kem, thịt hun khói', 15),
                ]
            },
            'Sushi Edo Premium': {
                'category': 'Nướng/Quay',
                'foods': [
                    ('Sashimi Set A', 280000, 'Set sashimi cá hồi, cá ngừ tươi', 15),
                    ('Sushi Combo', 220000, 'Combo sushi đa dạng', 20),
                    ('Chirashi Bowl', 180000, 'Cơm sashimi trộn Nhật Bản', 15),
                    ('Maki California', 120000, 'Maki cuộn California', 10),
                ]
            },
            'Korean BBQ Seoul': {
                'category': 'Nướng/Quay',
                'foods': [
                    ('Bulgogi Set', 160000, 'Set thịt bò nướng Hàn Quốc', 25),
                    ('Galbi BBQ', 180000, 'Sườn bò nướng Hàn Quốc', 30),
                    ('Kimchi Jjigae', 80000, 'Canh kimchi chua cay', 15),
                    ('Bibimbap', 70000, 'Cơm trộn Hàn Quốc', 12),
                ]
            },
            'Healthy Salad Bar': {
                'category': 'Gỏi/Nộm',
                'foods': [
                    ('Caesar Salad', 65000, 'Salad Caesar với gà nướng', 8),
                    ('Greek Salad', 60000, 'Salad Hy Lạp với phô mai feta', 8),
                    ('Quinoa Bowl', 75000, 'Bowl quinoa với rau củ', 10),
                    ('Smoothie Bowl', 55000, 'Bowl sinh tố acai', 5),
                ]
            }
        }

        # Tạo món ăn
        for restaurant in restaurants:
            if restaurant.name in foods_by_restaurant:
                restaurant_data = foods_by_restaurant[restaurant.name]
                category = categories[restaurant_data['category']]

                for name, price, desc, prep_time in restaurant_data['foods']:
                    # Thời gian tạo món ăn sau khi nhà hàng mở
                    food_created_at = restaurant.created_at + timedelta(
                        days=random.randint(1, 30)
                    )

                    food, created = Food.objects.get_or_create(
                        restaurant=restaurant,
                        name=name,
                        defaults={
                            'category': category,
                            'description': desc,
                            'base_price': Decimal(str(price)),
                            'preparation_time': prep_time,
                            'is_available': True,
                            'created_at': food_created_at
                        }
                    )

                    if created:
                        # Tạo customizations phổ biến
                        self.create_food_customizations(food)
                        self.stdout.write(f'Tao mon: {name}')

            # Thêm đồ uống chung
            self.add_common_drinks(restaurant, categories['Đồ uống'])

    def create_food_customizations(self, food):
        """Tạo customizations cho món ăn"""
        restaurant = food.restaurant

        # Size options (phổ biến)
        size_customization, created = FoodCustomization.objects.get_or_create(
            restaurant=restaurant,
            name='Size',
            defaults={
                'description': 'Chọn kích cỡ món ăn',
                'customization_type': 'SINGLE_CHOICE',
                'is_required': True,
                'is_active': True
            }
        )

        if created:
            size_options = [
                ('Nhỏ (S)', -5000),
                ('Vừa (M)', 0),
                ('Lớn (L)', 10000),
            ]

            for option_name, price_adj in size_options:
                CustomizationOption.objects.create(
                    customization=size_customization,
                    name=option_name,
                    price_adjustment=Decimal(str(price_adj)),
                    is_available=True
                )

        # Gán customization cho food
        FoodCustomizationAssignment.objects.get_or_create(
            food=food,
            customization=size_customization,
            defaults={'is_required': True}
        )

        # Thêm customizations khác tùy loại món
        if 'Phở' in food.name or 'Bún' in food.name:
            self.create_spice_customization(food, restaurant)
        elif 'Pizza' in food.name:
            self.create_topping_customization(food, restaurant)

    def create_spice_customization(self, food, restaurant):
        """Tạo customization độ cay"""
        spice_customization, created = FoodCustomization.objects.get_or_create(
            restaurant=restaurant,
            name='Độ cay',
            defaults={
                'description': 'Chọn độ cay phù hợp',
                'customization_type': 'SINGLE_CHOICE',
                'is_required': False,
                'is_active': True
            }
        )

        if created:
            spice_options = [
                ('Không cay', 0),
                ('Cay nhẹ', 0),
                ('Cay vừa', 0),
                ('Cay nhiều', 0),
            ]

            for option_name, price_adj in spice_options:
                CustomizationOption.objects.create(
                    customization=spice_customization,
                    name=option_name,
                    price_adjustment=Decimal(str(price_adj)),
                    is_available=True
                )

        FoodCustomizationAssignment.objects.get_or_create(
            food=food,
            customization=spice_customization,
            defaults={'is_required': False}
        )

    def create_topping_customization(self, food, restaurant):
        """Tạo customization topping cho pizza"""
        topping_customization, created = FoodCustomization.objects.get_or_create(
            restaurant=restaurant,
            name='Topping thêm',
            defaults={
                'description': 'Thêm topping cho pizza',
                'customization_type': 'MULTIPLE_CHOICE',
                'is_required': False,
                'is_active': True
            }
        )

        if created:
            topping_options = [
                ('Thêm phô mai', 15000),
                ('Thêm pepperoni', 20000),
                ('Thêm nấm', 10000),
                ('Thêm ớt chuông', 8000),
            ]

            for option_name, price_adj in topping_options:
                CustomizationOption.objects.create(
                    customization=topping_customization,
                    name=option_name,
                    price_adjustment=Decimal(str(price_adj)),
                    is_available=True
                )

        FoodCustomizationAssignment.objects.get_or_create(
            food=food,
            customization=topping_customization,
            defaults={'is_required': False}
        )

    def add_common_drinks(self, restaurant, drink_category):
        """Thêm đồ uống chung cho nhà hàng"""
        common_drinks = [
            ('Cà Phê Đen Đá', 15000, 'Cà phê phin truyền thống', 5),
            ('Trà Đá', 0, 'Trà đá miễn phí', 2),
            ('Nước Cam Tươi', 25000, 'Nước cam ép tươi', 3),
            ('Coca Cola', 12000, 'Nước ngọt có gas', 1),
        ]

        for name, price, desc, prep_time in common_drinks:
            Food.objects.get_or_create(
                restaurant=restaurant,
                name=name,
                defaults={
                    'category': drink_category,
                    'description': desc,
                    'base_price': Decimal(str(price)),
                    'preparation_time': prep_time,
                    'is_available': True,
                    'created_at': restaurant.created_at + timedelta(days=random.randint(1, 7))
                }
            )

    def create_customers_with_timeline(self):
        """Tạo khách hàng với thời gian đăng ký khác nhau"""
        customer_role = Role.objects.get(name='CUSTOMER')

        customers_data = [
            # Khách hàng cũ (6+ tháng)
            ('nguyenvana', 'Nguyễn Văn A', 'nguyenvana@gmail.com', '0901111111', 'M', 8),
            ('tranthib', 'Trần Thị B', 'tranthib@gmail.com', '0902222222', 'F', 7),
            ('levanc', 'Lê Văn C', 'levanc@gmail.com', '0903333333', 'M', 6),
            # Khách hàng trung bình (3-6 tháng)
            ('phamthid', 'Phạm Thị D', 'phamthid@gmail.com', '0904444444', 'F', 5),
            ('hovane', 'Hồ Văn E', 'hovane@gmail.com', '0905555555', 'M', 4),
            ('vuongthif', 'Vương Thị F', 'vuongthif@gmail.com', '0906666666', 'F', 3),
            # Khách hàng mới (0-3 tháng)
            ('dangvang', 'Đặng Văn G', 'dangvang@gmail.com', '0907777777', 'M', 2),
            ('buitinh', 'Bùi Thị H', 'buitinh@gmail.com', '0908888888', 'F', 1),
            ('chenvani', 'Chén Văn I', 'chenvani@gmail.com', '0909999999', 'M', 0.5),
            ('doanthij', 'Đoàn Thị J', 'doanthij@gmail.com', '0901010101', 'F', 0.2),
        ]

        customers = []
        for username, full_name, email, phone, gender, months_ago in customers_data:
            created_at = timezone.now() - timedelta(days=int(months_ago * 30))

            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'full_name': full_name,
                    'email': email,
                    'phone_number': phone,
                    'gender': gender,
                    'role': customer_role,
                    'date_of_birth': datetime(1985 + random.randint(0, 15),
                                              random.randint(1, 12),
                                              random.randint(1, 28)).date(),
                    'created_at': created_at
                }
            )

            if created:
                user.set_password('123456')
                user.save()
                customers.append(user)

                # Tạo địa chỉ giao hàng
                self.create_delivery_addresses(user, created_at)

                self.stdout.write(f'Tao khach hang: {full_name}')

        return customers if customers else User.objects.filter(role__name='CUSTOMER')

    def create_delivery_addresses(self, customer, created_at):
        """Tạo địa chỉ giao hàng cho khách hàng"""
        addresses = [
            '123 Nguyễn Trãi, Quận 1, TP.HCM',
            '456 Lê Lợi, Quận 3, TP.HCM',
            '789 Hai Bà Trưng, Quận 1, TP.HCM',
            '321 Nguyễn Huệ, Quận 1, TP.HCM',
        ]

        # Địa chỉ mặc định
        DeliveryInformation.objects.get_or_create(
            user=customer,
            address_name='Nhà riêng',
            defaults={
                'full_address': random.choice(addresses),
                'phone_number': customer.phone_number,
                'is_default': True,
                'created_at': created_at + timedelta(days=random.randint(0, 7))
            }
        )

        # 60% có địa chỉ văn phòng
        if random.random() < 0.6:
            office_addresses = [
                'Tòa nhà ABC, 12 Nguyễn Văn Cừ, Quận 5, TP.HCM',
                'Tầng 10, Tòa nhà XYZ, 34 Lê Duẩn, Quận 1, TP.HCM',
            ]

            DeliveryInformation.objects.get_or_create(
                user=customer,
                address_name='Văn phòng',
                defaults={
                    'full_address': random.choice(office_addresses),
                    'phone_number': customer.phone_number,
                    'is_default': False,
                    'created_at': created_at + timedelta(days=random.randint(7, 30))
                }
            )

    def create_realistic_orders(self, customers, restaurants):
        """Tạo đơn hàng với pattern thực tế"""
        statuses = {status.name: status for status in OrderStatus.objects.all()}
        orders = []

        # Tạo đơn hàng cho 90 ngày qua
        for days_ago in range(90):
            current_date = timezone.now() - timedelta(days=days_ago)

            # Pattern đơn hàng theo ngày trong tuần
            weekday = current_date.weekday()  # 0=Monday, 6=Sunday

            if weekday < 5:  # Thứ 2-6: nhiều đơn hàng hơn
                daily_orders = random.randint(8, 15)
            else:  # Cuối tuần: ít đơn hàng hơn
                daily_orders = random.randint(12, 20)

            # Pattern theo giờ trong ngày
            hour_patterns = {
                11: 0.15,  # 11h: 15% đơn hàng
                12: 0.25,  # 12h: 25% đơn hàng (cao điểm trưa)
                13: 0.15,  # 13h: 15% đơn hàng
                18: 0.15,  # 18h: 15% đơn hàng
                19: 0.20,  # 19h: 20% đơn hàng (cao điểm tối)
                20: 0.10,  # 20h: 10% đơn hàng
            }

            for hour, percentage in hour_patterns.items():
                hour_orders = int(daily_orders * percentage)

                for _ in range(hour_orders):
                    # Chọn khách hàng (khách cũ có tỷ lệ đặt cao hơn)
                    customer = self.weighted_customer_choice(customers, current_date)

                    # Chọn nhà hàng (nhà hàng cũ có đơn hàng nhiều hơn)
                    restaurant = self.weighted_restaurant_choice(restaurants, current_date)

                    if not restaurant:
                        continue

                    # Chọn trạng thái đơn hàng dựa theo thời gian
                    status = self.choose_order_status(days_ago, statuses)

                    # Tạo đơn hàng
                    order = self.create_single_order(
                        customer, restaurant, current_date, hour, status
                    )

                    if order:
                        orders.append(order)

        self.stdout.write(f'Tao {len(orders)} don hang voi pattern thuc te')
        return orders

    def weighted_customer_choice(self, customers, order_date):
        """Chọn khách hàng với trọng số (khách cũ order nhiều hơn)"""
        eligible_customers = [c for c in customers if c.created_at <= order_date]
        if not eligible_customers:
            return None

        # Tính trọng số: khách cũ có trọng số cao hơn
        weights = []
        for customer in eligible_customers:
            days_since_register = (order_date - customer.created_at).days
            weight = min(days_since_register / 30 + 1, 5)  # Tối đa 5x
            weights.append(weight)

        return random.choices(eligible_customers, weights=weights)[0]

    def weighted_restaurant_choice(self, restaurants, order_date):
        """Chọn nhà hàng với trọng số (nhà hàng cũ có đơn nhiều hơn)"""
        eligible_restaurants = [r for r in restaurants if r.created_at <= order_date]
        if not eligible_restaurants:
            return None

        # Trọng số dựa theo thời gian hoạt động
        weights = []
        for restaurant in eligible_restaurants:
            days_since_open = (order_date - restaurant.created_at).days
            weight = min(days_since_open / 30 + 1, 4)  # Tối đa 4x
            weights.append(weight)

        return random.choices(eligible_restaurants, weights=weights)[0]

    def choose_order_status(self, days_ago, statuses):
        """Chọn trạng thái đơn hàng dựa theo thời gian"""
        if days_ago == 0:  # Hôm nay
            return random.choice([
                statuses['PENDING'],
                statuses['CONFIRMED'],
                statuses['PREPARING'],
                statuses['READY']
            ])
        elif days_ago <= 2:  # 1-2 ngày trước
            return random.choices(
                [statuses['DELIVERED'], statuses['CANCELLED']],
                weights=[85, 15]  # 85% delivered, 15% cancelled
            )[0]
        else:  # Cũ hơn
            return random.choices(
                [statuses['DELIVERED'], statuses['CANCELLED']],
                weights=[90, 10]  # 90% delivered, 10% cancelled
            )[0]

    def create_single_order(self, customer, restaurant, order_date, hour, status):
        """Tạo một đơn hàng"""
        # Lấy địa chỉ giao hàng
        delivery_info = customer.delivery_addresses.filter(is_default=True).first()
        if not delivery_info:
            delivery_info = customer.delivery_addresses.first()

        if not delivery_info:
            return None

        # Tạo order code unique
        import time
        order_code = f'FS{int(time.time() * 1000) % 1000000:06d}'
        while Order.objects.filter(order_code=order_code).exists():
            order_code = f'FS{int(time.time() * 1000) % 1000000:06d}'

        # Thời gian đặt hàng với giờ cụ thể
        order_time = order_date.replace(
            hour=hour,
            minute=random.randint(0, 59),
            second=random.randint(0, 59)
        )

        # Tính tổng tiền (sẽ update sau khi tạo order details)
        subtotal = Decimal('0')
        delivery_fee = Decimal('15000')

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
                weights=[50, 30, 20]
            )[0],
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total_amount=subtotal + delivery_fee,
            status=status,
            note=random.choice([
                '', 'Giao trước 12h', 'Gọi điện trước khi giao',
                'Để dưới sảnh tòa nhà', 'Giao tận tay', 'Không cay',
                'Thêm rau', 'Ít đá'
            ]),
            created_at=order_time
        )

        # Tạo order details và update subtotal
        actual_subtotal = self.create_realistic_order_details(order)

        # Update tổng tiền
        if actual_subtotal >= 100000:
            delivery_fee = Decimal('0')  # Miễn phí ship cho đơn >= 100k

        order.subtotal = actual_subtotal
        order.delivery_fee = delivery_fee
        order.total_amount = actual_subtotal + delivery_fee

        # Set thời gian confirmed và delivered
        if status.name in ['CONFIRMED', 'PREPARING', 'READY', 'DELIVERING', 'DELIVERED']:
            order.confirmed_at = order_time + timedelta(minutes=random.randint(5, 30))

        if status.name == 'DELIVERED':
            order.delivered_at = order_time + timedelta(minutes=random.randint(30, 120))

        order.save()
        return order

    def create_realistic_order_details(self, order):
        """Tạo chi tiết đơn hàng thực tế"""
        restaurant_foods = Food.objects.filter(restaurant=order.restaurant)

        if not restaurant_foods.exists():
            return Decimal('0')

        # Số món trong đơn hàng (1-4 món, thiên về 1-2 món)
        num_items = random.choices([1, 2, 3, 4], weights=[40, 35, 20, 5])[0]
        selected_foods = random.sample(list(restaurant_foods), min(num_items, restaurant_foods.count()))

        total_subtotal = Decimal('0')

        for food in selected_foods:
            quantity = random.choices([1, 2, 3], weights=[70, 25, 5])[0]

            # Tính giá với customizations
            item_price = food.base_price
            customizations_data = []

            # Áp dụng customizations (70% chance)
            if random.random() < 0.7:
                food_customizations = FoodCustomizationAssignment.objects.filter(food=food)
                for assignment in food_customizations:
                    if assignment.is_required or random.random() < 0.5:
                        options = assignment.customization.options.filter(is_available=True)
                        if options.exists():
                            if assignment.customization.customization_type == 'SINGLE_CHOICE':
                                option = random.choice(list(options))
                                item_price += option.price_adjustment
                                customizations_data.append({
                                    'group': assignment.customization.name,
                                    'option': option.name,
                                    'price': float(option.price_adjustment)
                                })
                            elif assignment.customization.customization_type == 'MULTIPLE_CHOICE':
                                # Chọn 0-2 options
                                num_options = random.choices([0, 1, 2], weights=[30, 50, 20])[0]
                                if num_options > 0:
                                    selected_options = random.sample(list(options), min(num_options, len(options)))
                                    for option in selected_options:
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
                food_image=food.image,
                food_price=item_price,
                quantity=quantity,
                customizations=json.dumps(customizations_data, ensure_ascii=False),
                note=random.choice(['', 'Không cay', 'Ít đá', 'Thêm rau', 'Giao nhanh']),
                subtotal=subtotal
            )

        return total_subtotal

    def create_realistic_ratings(self, orders):
        """Tạo đánh giá thực tế cho đơn hàng"""
        delivered_orders = [o for o in orders if o.status.name == 'DELIVERED' and o.delivered_at]

        # 65% đơn hàng delivered có đánh giá
        rated_orders = random.sample(delivered_orders, int(len(delivered_orders) * 0.65))

        rating_comments = {
            5: [
                'Món ăn tuyệt vời! Sẽ đặt lại!',
                'Chất lượng xuất sắc, giao hàng nhanh',
                'Ngon như mong đợi, 5 sao!',
                'Shipper thân thiện, món ăn còn nóng',
                'Đóng gói cẩn thận, rất hài lòng',
            ],
            4: [
                'Món ăn ngon, giao hàng đúng giờ',
                'Chất lượng tốt, giá cả hợp lý',
                'Ngon, sẽ order lại',
                'Khá ổn, đáng để thử',
                'Món ăn fresh, delivery ok',
            ],
            3: [
                'Bình thường, tạm được',
                'Không có gì đặc biệt',
                'Đúng như mô tả',
                'Ổn, có thể thử lại',
            ],
            2: [
                'Giao hàng hơi chậm',
                'Món ăn nguội một chút',
                'Không đúng như mong đợi',
                'Cần cải thiện chất lượng',
            ],
            1: [
                'Rất thất vọng',
                'Chất lượng kém',
                'Giao hàng quá chậm',
                'Sẽ không đặt lại',
            ]
        }

        for order in rated_orders:
            order_details = order.details.all()

            for detail in order_details:
                # 75% món ăn được đánh giá
                if random.random() < 0.75:
                    # Phân phối điểm: thiên về điểm cao
                    rating_score = random.choices(
                        [1, 2, 3, 4, 5],
                        weights=[3, 7, 15, 35, 40]
                    )[0]

                    # Chọn comment tương ứng với điểm
                    comment = random.choice(rating_comments[rating_score])

                    # 40% không có comment
                    if random.random() < 0.4:
                        comment = ''

                    # Thời gian đánh giá: 1-72 giờ sau khi giao
                    rating_time = order.delivered_at + timedelta(
                        hours=random.randint(1, 72)
                    )

                    FoodRating.objects.create(
                        order=order,
                        customer=order.customer,
                        food_name=detail.food_name,
                        rating=rating_score,
                        comment=comment,
                        created_at=rating_time
                    )

        self.stdout.write(f'Tao danh gia cho {len(rated_orders)} don hang')

    def print_statistics(self):
        """In thống kê dữ liệu"""
        self.stdout.write('\n=== THONG KE DU LIEU NANG CAO ===')
        self.stdout.write(f'👥 Users: {User.objects.count()}')
        self.stdout.write(f'🏪 Restaurants: {Restaurant.objects.count()}')
        self.stdout.write(f'🏢 Branches: {Branch.objects.count()}')
        self.stdout.write(f'📂 Food Categories: {FoodCategory.objects.count()}')
        self.stdout.write(f'🍜 Foods: {Food.objects.count()}')
        self.stdout.write(f'⚙️ Customizations: {FoodCustomization.objects.count()}')
        self.stdout.write(f'📍 Delivery Addresses: {DeliveryInformation.objects.count()}')
        self.stdout.write(f'🛒 Carts: {Cart.objects.count()}')
        self.stdout.write(f'📦 Orders: {Order.objects.count()}')
        self.stdout.write(f'📝 Order Details: {OrderDetail.objects.count()}')
        self.stdout.write(f'⭐ Ratings: {FoodRating.objects.count()}')

        # Thống kê theo thời gian
        now = timezone.now()
        recent_orders = Order.objects.filter(created_at__gte=now - timedelta(days=30)).count()
        self.stdout.write(f'📊 Orders (30 ngày): {recent_orders}')

        # Thống kê trạng thái đơn hàng
        for status in OrderStatus.objects.all():
            count = Order.objects.filter(status=status).count()
            self.stdout.write(f'   {status.get_name_display()}: {count}')

        self.stdout.write('=====================================\n')