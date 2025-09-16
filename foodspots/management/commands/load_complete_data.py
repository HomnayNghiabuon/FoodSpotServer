# foodspots/management/commands/load_complete_data.py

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
    help = 'Load complete data for all tables'

    def handle(self, *args, **options):
        self.stdout.write('Bắt đầu tạo dữ liệu đầy đủ cho tất cả bảng...')

        # Tạo dữ liệu cơ bản trước
        self.create_basic_data()

        # Tạo khách hàng
        customers = self.create_customers()

        # Tạo địa chỉ giao hàng
        self.create_delivery_addresses(customers)

        # Tạo giỏ hàng và items
        self.create_carts_and_items(customers)

        # Tạo đơn hàng
        orders = self.create_orders(customers)

        # Tạo đánh giá
        self.create_ratings(orders)

        self.stdout.write(
            self.style.SUCCESS('✅ Đã tạo xong dữ liệu đầy đủ cho tất cả bảng!')
        )

    def create_basic_data(self):
        """Tạo dữ liệu cơ bản nếu chưa có"""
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

    def create_customers(self):
        """Tạo khách hàng mẫu"""
        customer_role = Role.objects.get(name='CUSTOMER')

        customers_data = [
            {
                'username': 'nguyenvana',
                'full_name': 'Nguyễn Văn A',
                'email': 'nguyenvana@gmail.com',
                'phone': '0901111111',
                'gender': 'M'
            },
            {
                'username': 'tranthib',
                'full_name': 'Trần Thị B',
                'email': 'tranthib@gmail.com',
                'phone': '0902222222',
                'gender': 'F'
            },
            {
                'username': 'levanc',
                'full_name': 'Lê Văn C',
                'email': 'levanc@gmail.com',
                'phone': '0903333333',
                'gender': 'M'
            },
            {
                'username': 'phamthid',
                'full_name': 'Phạm Thị D',
                'email': 'phamthid@gmail.com',
                'phone': '0904444444',
                'gender': 'F'
            },
            {
                'username': 'hovane',
                'full_name': 'Hồ Văn E',
                'email': 'hovane@gmail.com',
                'phone': '0905555555',
                'gender': 'M'
            },
            {
                'username': 'vuongthif',
                'full_name': 'Vương Thị F',
                'email': 'vuongthif@gmail.com',
                'phone': '0906666666',
                'gender': 'F'
            },
            {
                'username': 'dangvang',
                'full_name': 'Đặng Văn G',
                'email': 'dangvang@gmail.com',
                'phone': '0907777777',
                'gender': 'M'
            },
            {
                'username': 'buitinh',
                'full_name': 'Bùi Thị H',
                'email': 'buitinh@gmail.com',
                'phone': '0908888888',
                'gender': 'F'
            },
        ]

        customers = []
        for data in customers_data:
            user, created = User.objects.get_or_create(
                username=data['username'],
                defaults={
                    'full_name': data['full_name'],
                    'email': data['email'],
                    'phone_number': data['phone'],
                    'gender': data['gender'],
                    'role': customer_role,
                    'date_of_birth': datetime(1990 + random.randint(0, 15),
                                              random.randint(1, 12),
                                              random.randint(1, 28)).date(),
                }
            )
            if created:
                user.set_password('123456')  # Default password
                user.save()
                customers.append(user)
                self.stdout.write(f'Tạo khách hàng: {data["full_name"]}')

        return customers if customers else User.objects.filter(role__name='CUSTOMER')

    def create_delivery_addresses(self, customers):
        """Tạo địa chỉ giao hàng cho khách hàng"""
        addresses_templates = [
            {
                'name': 'Nhà riêng',
                'addresses': [
                    '123 Nguyễn Trãi, Quận 1, TP.HCM',
                    '456 Lê Lợi, Quận 3, TP.HCM',
                    '789 Hai Bà Trưng, Quận 1, TP.HCM',
                    '321 Nguyễn Huệ, Quận 1, TP.HCM',
                    '654 Đồng Khởi, Quận 1, TP.HCM',
                    '987 Lý Tự Trọng, Quận 1, TP.HCM',
                ]
            },
            {
                'name': 'Văn phòng',
                'addresses': [
                    'Tòa nhà ABC, 12 Nguyễn Văn Cừ, Quận 5, TP.HCM',
                    'Tầng 10, Tòa nhà XYZ, 34 Lê Duẩn, Quận 1, TP.HCM',
                    'Văn phòng DEF, 56 Cách Mạng Tháng 8, Quận 3, TP.HCM',
                ]
            }
        ]

        for customer in customers:
            # Tạo địa chỉ nhà riêng (mặc định)
            home_address = random.choice(addresses_templates[0]['addresses'])
            DeliveryInformation.objects.get_or_create(
                user=customer,
                address_name='Nhà riêng',
                defaults={
                    'full_address': home_address,
                    'phone_number': customer.phone_number,
                    'is_default': True
                }
            )

            # 50% khả năng có địa chỉ văn phòng
            if random.choice([True, False]):
                office_address = random.choice(addresses_templates[1]['addresses'])
                DeliveryInformation.objects.get_or_create(
                    user=customer,
                    address_name='Văn phòng',
                    defaults={
                        'full_address': office_address,
                        'phone_number': customer.phone_number,
                        'is_default': False
                    }
                )

    def create_carts_and_items(self, customers):
        """Tạo giỏ hàng và items cho khách hàng"""
        restaurants = Restaurant.objects.all()

        for customer in customers[:4]:  # Chỉ 4 khách hàng đầu có giỏ hàng
            # Tạo giỏ hàng
            cart, created = Cart.objects.get_or_create(user=customer)

            # Chọn 1-2 nhà hàng ngẫu nhiên
            selected_restaurants = random.sample(list(restaurants), random.randint(1, 2))

            for restaurant in selected_restaurants:
                # Tạo subcart
                subcart, created = SubCart.objects.get_or_create(
                    cart=cart,
                    restaurant=restaurant
                )

                # Thêm 1-3 món ngẫu nhiên từ nhà hàng
                restaurant_foods = Food.objects.filter(restaurant=restaurant)
                if restaurant_foods.exists():
                    selected_foods = random.sample(
                        list(restaurant_foods),
                        min(random.randint(1, 3), restaurant_foods.count())
                    )

                    for food in selected_foods:
                        SubCartItem.objects.get_or_create(
                            subcart=subcart,
                            food=food,
                            defaults={
                                'quantity': random.randint(1, 3),
                                'note': random.choice([
                                    '', 'Không cay', 'Ít đá', 'Thêm rau',
                                    'Giao nhanh', 'Đóng gói cẩn thận'
                                ])
                            }
                        )

            self.stdout.write(f'Tạo giỏ hàng cho: {customer.full_name}')

    def create_orders(self, customers):
        """Tạo đơn hàng mẫu"""
        restaurants = Restaurant.objects.all()
        statuses = OrderStatus.objects.all()

        orders = []
        # Bắt đầu từ số lớn hơn để tránh trùng
        import time
        order_count = int(time.time()) % 100000  # Sử dụng timestamp để tạo số unique

        # Tạo đơn hàng cho 30 ngày qua
        for days_ago in range(30):
            date = timezone.now() - timedelta(days=days_ago)

            # Mỗi ngày có 2-5 đơn hàng
            daily_orders = random.randint(2, 5)

            for _ in range(daily_orders):
                customer = random.choice(customers)
                restaurant = random.choice(restaurants)

                # Lấy địa chỉ giao hàng mặc định
                delivery_info = customer.delivery_addresses.filter(is_default=True).first()
                if not delivery_info:
                    delivery_info = customer.delivery_addresses.first()

                if not delivery_info:
                    continue

                # Chọn trạng thái đơn hàng
                if days_ago < 1:  # Hôm nay: có thể pending, confirmed, preparing
                    status = random.choice(statuses.filter(name__in=['PENDING', 'CONFIRMED', 'PREPARING']))
                elif days_ago < 3:  # 3 ngày qua: có thể delivered, cancelled
                    status = random.choice(statuses.filter(name__in=['DELIVERED', 'CANCELLED']))
                else:  # Cũ hơn: chủ yếu delivered
                    status = statuses.get(name='DELIVERED')

                # Tạo order code unique
                order_code = f'FS{order_count:06d}'

                # Kiểm tra xem order_code đã tồn tại chưa
                while Order.objects.filter(order_code=order_code).exists():
                    order_count += 1
                    order_code = f'FS{order_count:06d}'
                # Tính tổng tiền
                subtotal = Decimal(random.randint(50000, 300000))
                delivery_fee = Decimal(15000) if subtotal < 100000 else Decimal(0)
                total = subtotal + delivery_fee

                order = Order.objects.create(
                    customer=customer,
                    restaurant=restaurant,
                    branch=restaurant.branches.first(),
                    order_code=order_code,
                    delivery_name=customer.full_name,
                    delivery_phone=delivery_info.phone_number,
                    delivery_address=delivery_info.full_address,
                    payment_method=random.choice(['CASH', 'MOMO', 'BANK_TRANSFER']),
                    subtotal=subtotal,
                    delivery_fee=delivery_fee,
                    total_amount=total,
                    status=status,
                    note=random.choice([
                        '', 'Giao trước 12h', 'Gọi điện trước khi giao',
                        'Để dưới sảnh tòa nhà', 'Giao tận tay'
                    ]),
                    created_at=date
                )

                # Cập nhật thời gian confirmed và delivered
                if status.name in ['CONFIRMED', 'PREPARING', 'READY', 'DELIVERING', 'DELIVERED']:
                    order.confirmed_at = date + timedelta(minutes=random.randint(5, 30))

                if status.name == 'DELIVERED':
                    order.delivered_at = date + timedelta(minutes=random.randint(30, 90))

                order.save()

                # Tạo order details
                self.create_order_details(order)

                orders.append(order)
                order_count += 1

        self.stdout.write(f'Tạo {len(orders)} đơn hàng')
        return orders

    def create_order_details(self, order):
        """Tạo chi tiết đơn hàng"""
        restaurant_foods = Food.objects.filter(restaurant=order.restaurant)

        if not restaurant_foods.exists():
            return

        # Chọn 1-4 món ngẫu nhiên
        selected_foods = random.sample(
            list(restaurant_foods),
            min(random.randint(1, 4), restaurant_foods.count())
        )

        for food in selected_foods:
            quantity = random.randint(1, 3)

            # Tính giá với customization ngẫu nhiên
            base_price = food.base_price
            customization_price = Decimal(random.choice([0, 5000, 10000, 15000]))
            item_price = base_price + customization_price
            subtotal = item_price * quantity

            OrderDetail.objects.create(
                order=order,
                food_name=food.name,
                food_price=item_price,
                quantity=quantity,
                customizations=self.get_random_customizations(),
                note=random.choice(['', 'Không cay', 'Ít đá', 'Thêm rau']),
                subtotal=subtotal
            )

    def get_random_customizations(self):
        """Tạo customizations ngẫu nhiên dưới dạng JSON string"""
        customizations = []

        # Size
        if random.choice([True, False]):
            customizations.append({
                'group': 'Size',
                'option': random.choice(['Nhỏ', 'Vừa', 'Lớn'])
            })

        # Độ cay
        if random.choice([True, False]):
            customizations.append({
                'group': 'Độ cay',
                'option': random.choice(['Không cay', 'Cay nhẹ', 'Cay vừa', 'Cay nhiều'])
            })

        # Thêm món
        if random.choice([True, False]):
            customizations.append({
                'group': 'Thêm món',
                'option': random.choice(['Thêm thịt', 'Thêm rau', 'Thêm trứng'])
            })

        import json
        return json.dumps(customizations, ensure_ascii=False)

    def create_ratings(self, orders):
        """Tạo đánh giá cho đơn hàng đã giao"""
        delivered_orders = [o for o in orders if o.status.name == 'DELIVERED']

        # 70% đơn hàng đã giao có đánh giá
        rated_orders = random.sample(
            delivered_orders,
            int(len(delivered_orders) * 0.7)
        )

        comments_positive = [
            'Món ăn ngon, giao hàng nhanh!',
            'Chất lượng tuyệt vời, sẽ đặt lại!',
            'Đóng gói cẩn thận, món ăn còn nóng',
            'Shipper thân thiện, món ăn đúng ý',
            'Giá cả hợp lý, chất lượng tốt',
            'Nhanh chóng, tiện lợi',
            'Món ăn fresh, delivery đúng giờ'
        ]

        comments_negative = [
            'Giao hàng hơi chậm',
            'Món ăn nguội một chút',
            'Cần cải thiện đóng gói',
            'Chờ lâu hơn dự kiến',
            'Vị hơi nhạt so với mong đợi'
        ]

        comments_neutral = [
            'Bình thường, ổn',
            'Đúng như mô tả',
            'Tạm được',
            'Không có gì đặc biệt',
            'Giá cả hợp lý'
        ]

        for order in rated_orders:
            order_details = order.details.all()

            for detail in order_details:
                # 80% món ăn được đánh giá
                if random.random() < 0.8:
                    rating_score = random.choices(
                        [1, 2, 3, 4, 5],
                        weights=[5, 10, 20, 35, 30]  # Thiên về điểm cao
                    )[0]

                    if rating_score >= 4:
                        comment = random.choice(comments_positive)
                    elif rating_score <= 2:
                        comment = random.choice(comments_negative)
                    else:
                        comment = random.choice(comments_neutral)

                    # 30% khả năng không có comment
                    if random.random() < 0.3:
                        comment = ''

                    FoodRating.objects.create(
                        order=order,
                        customer=order.customer,
                        food_name=detail.food_name,
                        rating=rating_score,
                        comment=comment,
                        created_at=order.delivered_at + timedelta(
                            hours=random.randint(1, 48)
                        ) if order.delivered_at else timezone.now()
                    )

        self.stdout.write(f'Tạo đánh giá cho {len(rated_orders)} đơn hàng')

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before loading new data',
        )

    def handle(self, *args, **options):
        if options['clear']:
            self.stdout.write('Xóa dữ liệu cũ...')
            # Xóa theo thứ tự để tránh foreign key constraint
            FoodRating.objects.all().delete()
            CustomerChoiceFoodCustomization.objects.all().delete()
            OrderDetail.objects.all().delete()
            Order.objects.all().delete()
            SubCartItem.objects.all().delete()
            SubCart.objects.all().delete()
            Cart.objects.all().delete()
            DeliveryInformation.objects.all().delete()
            # Giữ lại restaurants và foods

        self.stdout.write('Bắt đầu tạo dữ liệu đầy đủ...')

        # Tạo dữ liệu cơ bản trước
        self.create_basic_data()

        # Tạo khách hàng
        customers = self.create_customers()

        # Tạo địa chỉ giao hàng
        self.create_delivery_addresses(customers)

        # Tạo giỏ hàng và items
        self.create_carts_and_items(customers)

        # Tạo đơn hàng
        orders = self.create_orders(customers)

        # Tạo đánh giá
        self.create_ratings(orders)

        # In thống kê
        self.print_statistics()

        self.stdout.write(
            self.style.SUCCESS('✅ Đã tạo xong dữ liệu đầy đủ cho tất cả bảng!')
        )

    def print_statistics(self):
        """In thống kê dữ liệu"""
        self.stdout.write('\n=== THỐNG KÊ DỮ LIỆU ===')
        self.stdout.write(f'Roles: {Role.objects.count()}')
        self.stdout.write(f'Users: {User.objects.count()}')
        self.stdout.write(f'Restaurants: {Restaurant.objects.count()}')
        self.stdout.write(f'Food Categories: {FoodCategory.objects.count()}')
        self.stdout.write(f'Foods: {Food.objects.count()}')
        self.stdout.write(f'Delivery Addresses: {DeliveryInformation.objects.count()}')
        self.stdout.write(f'Carts: {Cart.objects.count()}')
        self.stdout.write(f'Cart Items: {SubCartItem.objects.count()}')
        self.stdout.write(f'Orders: {Order.objects.count()}')
        self.stdout.write(f'Order Details: {OrderDetail.objects.count()}')
        self.stdout.write(f'Ratings: {FoodRating.objects.count()}')
        self.stdout.write('========================\n')