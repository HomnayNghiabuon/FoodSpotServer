from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from foodspots.models import (
    Role, Restaurant, Branch, FoodCategory, Food,
    FoodCustomization, CustomizationOption, OrderStatus
)
from decimal import Decimal
import random

User = get_user_model()

class Command(BaseCommand):
    help = 'Load Vietnam food data into database'

    def handle(self, *args, **options):
        self.stdout.write('Bắt đầu tạo dữ liệu món ăn Việt Nam...')

        # Tạo roles
        self.create_roles()

        # Tạo order status
        self.create_order_status()

        # Tạo food categories
        categories = self.create_food_categories()

        # Tạo users và restaurants
        restaurants = self.create_restaurants_and_users()

        # Tạo foods
        self.create_foods(restaurants, categories)

        self.stdout.write(
            self.style.SUCCESS('✅ Đã tạo xong dữ liệu món ăn Việt Nam!')
        )

    def create_roles(self):
        roles_data = [
            ('CUSTOMER', 'Khách hàng'),
            ('RESTAURANT_OWNER', 'Chủ cửa hàng'),
            ('ADMIN', 'Quản trị viên'),
        ]

        for role_name, description in roles_data:
            role, created = Role.objects.get_or_create(
                name=role_name,
                defaults={'description': description}
            )
            if created:
                self.stdout.write(f'Tạo role: {role_name}')

    def create_order_status(self):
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
            status, created = OrderStatus.objects.get_or_create(
                name=status_name,
                defaults={'description': description}
            )

    def create_food_categories(self):
        categories_data = [
            ('Cơm', 'Các món cơm truyền thống và hiện đại'),
            ('Phở', 'Phở bò, phở gà và các loại phở khác'),
            ('Bún', 'Bún bò Huế, bún chả, bún riêu...'),
            ('Bánh mì', 'Bánh mì Sài Gòn, bánh mì pate...'),
            ('Mì', 'Mì Quảng, mì xào, mì tôm...'),
            ('Gỏi/Nộm', 'Gỏi cuốn, nộm đu đủ, gỏi ngó sen...'),
            ('Chả cá', 'Chả cá Lã Vọng và các món chả khác'),
            ('Lẩu', 'Lẩu thái, lẩu cá, lẩu gà...'),
            ('Nướng/Quay', 'Thịt nướng, cá nướng, vịt quay...'),
            ('Đồ uống', 'Cà phê, trà, nước ép, sinh tố...'),
            ('Tráng miệng', 'Chè, bánh flan, kem...'),
            ('Món chay', 'Các món ăn chay đa dạng'),
        ]

        categories = {}
        for name, description in categories_data:
            category, created = FoodCategory.objects.get_or_create(
                name=name,
                defaults={'description': description, 'is_active': True}
            )
            categories[name] = category
            if created:
                self.stdout.write(f'Tạo danh mục: {name}')

        return categories

    def create_restaurants_and_users(self):
        restaurant_owner_role = Role.objects.get(name='RESTAURANT_OWNER')

        restaurants_data = [
            {
                'name': 'Phở Hà Nội',
                'description': 'Quán phở truyền thống Hà Nội, nước dùng đậm đà',
                'phone': '0241234567',
                'email': 'phohanoi@gmail.com',
                'owner_data': {
                    'username': 'phohanoi_owner',
                    'full_name': 'Nguyễn Văn Phở',
                    'phone': '0901234567'
                }
            },
            {
                'name': 'Cơm Tấm Sài Gòn',
                'description': 'Cơm tấm authentic Sài Gòn, sườn nướng thơm ngon',
                'phone': '0281234567',
                'email': 'comtamsaigon@gmail.com',
                'owner_data': {
                    'username': 'comtam_owner',
                    'full_name': 'Trần Thị Cơm',
                    'phone': '0902345678'
                }
            },
            {
                'name': 'Bún Bò Huế Authentic',
                'description': 'Bún bò Huế đúng vị cố đô, cay nồng đặc trưng',
                'phone': '0234567890',
                'email': 'bunbohue@gmail.com',
                'owner_data': {
                    'username': 'bunbohue_owner',
                    'full_name': 'Lê Văn Bún',
                    'phone': '0903456789'
                }
            },
            {
                'name': 'Bánh Mì 37 Nguyễn Trãi',
                'description': 'Bánh mì Sài Gòn từ 1958, giòn tan thơm ngon',
                'phone': '0287654321',
                'email': 'banhmi37@gmail.com',
                'owner_data': {
                    'username': 'banhmi_owner',
                    'full_name': 'Huỳnh Thị Bánh',
                    'phone': '0904567890'
                }
            },
            {
                'name': 'Lẩu Thái Tom Yum',
                'description': 'Lẩu Thái chua cay, tôm tươi rau sống',
                'phone': '0276543210',
                'email': 'lauthai@gmail.com',
                'owner_data': {
                    'username': 'lauthai_owner',
                    'full_name': 'Ngô Văn Lẩu',
                    'phone': '0905678901'
                }
            }
        ]

        restaurants = []
        for data in restaurants_data:
            # Tạo user owner
            owner_data = data['owner_data']
            user, created = User.objects.get_or_create(
                username=owner_data['username'],
                defaults={
                    'full_name': owner_data['full_name'],
                    'phone_number': owner_data['phone'],
                    'email': data['email'],
                    'role': restaurant_owner_role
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
                    'is_active': True
                }
            )

            # Tạo chi nhánh chính
            branch, created = Branch.objects.get_or_create(
                restaurant=restaurant,
                name='Chi nhánh chính',
                defaults={
                    'address': f'123 Đường ABC, Quận 1, TP. Hồ Chí Minh',
                    'phone_number': data['phone'],
                    'is_open': True
                }
            )

            restaurants.append(restaurant)
            if created:
                self.stdout.write(f'Tạo nhà hàng: {data["name"]}')

        return restaurants

    def create_foods(self, restaurants, categories):
        # Dữ liệu món ăn thực tế Việt Nam
        foods_data = {
            'Phở Hà Nội': [
                {
                    'name': 'Phở Bò Tái',
                    'description': 'Phở bò với thịt tái mềm, nước dùng thanh ngọt từ xương bò hầm 24h',
                    'price': 45000,
                    'category': 'Phở',
                    'prep_time': 15,
                    'customizations': {
                        'Size': [
                            ('Nhỏ', 0),
                            ('Vừa', 5000),
                            ('Lớn', 10000)
                        ],
                        'Thịt thêm': [
                            ('Thịt bò thêm', 15000),
                            ('Gân', 10000),
                            ('Sách', 10000)
                        ]
                    }
                },
                {
                    'name': 'Phở Gà',
                    'description': 'Phở gà truyền thống, thịt gà ta thơm ngon, nước dùng ngọt thanh',
                    'price': 40000,
                    'category': 'Phở',
                    'prep_time': 12,
                },
                {
                    'name': 'Phở Đặc Biệt',
                    'description': 'Phở đầy đủ tái, chín, gân, sách, viên bò',
                    'price': 55000,
                    'category': 'Phở',
                    'prep_time': 15,
                }
            ],
            'Cơm Tấm Sài Gòn': [
                {
                    'name': 'Cơm Tấm Sườn Nướng',
                    'description': 'Cơm tấm truyền thống với sườn nướng thơm, chả trứng, bì',
                    'price': 35000,
                    'category': 'Cơm',
                    'prep_time': 20,
                    'customizations': {
                        'Thêm món': [
                            ('Thêm sườn', 15000),
                            ('Thêm chả', 8000),
                            ('Thêm bì', 5000)
                        ]
                    }
                },
                {
                    'name': 'Cơm Tấm Bì Chả',
                    'description': 'Cơm tấm với bì, chả trứng, nước mắm pha đặc biệt',
                    'price': 30000,
                    'category': 'Cơm',
                    'prep_time': 15,
                },
                {
                    'name': 'Cơm Tấm Gà Nướng',
                    'description': 'Cơm tấm với gà nướng mật ong, da giòn thịt ngọt',
                    'price': 38000,
                    'category': 'Cơm',
                    'prep_time': 25,
                }
            ],
            'Bún Bò Huế Authentic': [
                {
                    'name': 'Bún Bò Huế Đặc Biệt',
                    'description': 'Bún bò Huế chuẩn vị cố đô, thịt bò, chả cua, giò heo',
                    'price': 48000,
                    'category': 'Bún',
                    'prep_time': 15,
                    'customizations': {
                        'Độ cay': [
                            ('Không cay', 0),
                            ('Cay nhẹ', 0),
                            ('Cay vừa', 0),
                            ('Cay nhiều', 0)
                        ]
                    }
                },
                {
                    'name': 'Bún Bò Huế Chả Cua',
                    'description': 'Bún bò Huế với chả cua đặc sản, nước dùng đậm đà',
                    'price': 45000,
                    'category': 'Bún',
                    'prep_time': 15,
                }
            ],
            'Bánh Mì 37 Nguyễn Trãi': [
                {
                    'name': 'Bánh Mì Thịt Nướng',
                    'description': 'Bánh mì giòn với thịt nướng thơm, pate, rau răm',
                    'price': 15000,
                    'category': 'Bánh mì',
                    'prep_time': 5,
                    'customizations': {
                        'Rau cần tây': [
                            ('Có rau cần tây', 0),
                            ('Không rau cần tây', 0)
                        ],
                        'Độ cay': [
                            ('Không cay', 0),
                            ('Cay vừa', 0),
                            ('Cay nhiều', 0)
                        ]
                    }
                },
                {
                    'name': 'Bánh Mì Pate',
                    'description': 'Bánh mì pate classic Sài Gòn, pate thơm béo',
                    'price': 12000,
                    'category': 'Bánh mì',
                    'prep_time': 3,
                },
                {
                    'name': 'Bánh Mì Đặc Biệt',
                    'description': 'Bánh mì với jambon, pate, thịt nguội, trứng ốp la',
                    'price': 25000,
                    'category': 'Bánh mì',
                    'prep_time': 8,
                }
            ],
            'Lẩu Thái Tom Yum': [
                {
                    'name': 'Lẩu Tom Yum Tôm',
                    'description': 'Lẩu Thái chua cay với tôm tươi, nấm, sả',
                    'price': 180000,
                    'category': 'Lẩu',
                    'prep_time': 25,
                    'customizations': {
                        'Size': [
                            ('2-3 người', 0),
                            ('4-5 người', 50000),
                            ('6-8 người', 100000)
                        ],
                        'Độ cay': [
                            ('Không cay', 0),
                            ('Cay nhẹ', 0),
                            ('Cay vừa', 0),
                            ('Cay nhiều', 0)
                        ]
                    }
                },
                {
                    'name': 'Lẩu Thái Hải Sản',
                    'description': 'Lẩu Thái với tôm, cua, mực, cá, rau củ tươi ngon',
                    'price': 220000,
                    'category': 'Lẩu',
                    'prep_time': 30,
                }
            ]
        }

        # Thêm món đồ uống chung cho tất cả nhà hàng
        common_drinks = [
            {
                'name': 'Cà Phê Đen Đá',
                'description': 'Cà phê phin truyền thống, đậm đà, thơm ngon',
                'price': 15000,
                'category': 'Đồ uống',
                'prep_time': 5,
            },
            {
                'name': 'Trà Đá',
                'description': 'Trà đá miễn phí theo truyền thống',
                'price': 0,
                'category': 'Đồ uống',
                'prep_time': 2,
            },
            {
                'name': 'Nước Cam Tươi',
                'description': 'Nước cam ép tươi, ngọt thanh, giàu vitamin C',
                'price': 25000,
                'category': 'Đồ uống',
                'prep_time': 3,
            }
        ]

        for restaurant in restaurants:
            # Thêm món đặc trưng của từng nhà hàng
            if restaurant.name in foods_data:
                restaurant_foods = foods_data[restaurant.name]
                for food_data in restaurant_foods:
                    food, created = Food.objects.get_or_create(
                        restaurant=restaurant,
                        name=food_data['name'],
                        defaults={
                            'category': categories[food_data['category']],
                            'description': food_data['description'],
                            'base_price': Decimal(str(food_data['price'])),
                            'preparation_time': food_data['prep_time'],
                            'is_available': True
                        }
                    )

                    # Thêm customizations nếu có
                    if 'customizations' in food_data:
                        for custom_name, options in food_data['customizations'].items():
                            customization, created = FoodCustomization.objects.get_or_create(
                                food=food,
                                name=custom_name,
                                defaults={
                                    'is_required': custom_name in ['Size'],
                                    'allow_multiple': False
                                }
                            )

                            for option_name, additional_price in options:
                                CustomizationOption.objects.get_or_create(
                                    customization=customization,
                                    name=option_name,
                                    defaults={
                                        'additional_price': Decimal(str(additional_price)),
                                        'is_available': True
                                    }
                                )

                    if created:
                        self.stdout.write(f'Tạo món: {food_data["name"]} - {restaurant.name}')

            # Thêm đồ uống chung
            for drink_data in common_drinks:
                food, created = Food.objects.get_or_create(
                    restaurant=restaurant,
                    name=drink_data['name'],
                    defaults={
                        'category': categories[drink_data['category']],
                        'description': drink_data['description'],
                        'base_price': Decimal(str(drink_data['price'])),
                        'preparation_time': drink_data['prep_time'],
                        'is_available': True
                    }
                )