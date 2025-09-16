# foodspots/management/commands/load_order_data.py

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from foodspots.models import (
    Order, OrderDetail, OrderStatus, Restaurant, Food, Branch,
    Cart, SubCart, SubCartItem, CustomerChoiceFoodCustomization,
    FoodRating, DeliveryInformation
)
from decimal import Decimal
import random
from datetime import datetime, timedelta

User = get_user_model()

class Command(BaseCommand):
    help = 'Load order data for FoodspotServer'

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=50,
            help='Số lượng đơn hàng cần tạo (mặc định: 50)'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Xóa tất cả đơn hàng hiện có trước khi tạo mới'
        )

    def handle(self, *args, **options):
        count = options['count']
        clear_existing = options['clear']

        if clear_existing:
            self.stdout.write('Đang xóa dữ liệu đơn hàng hiện có...')
            self.clear_order_data()

        self.stdout.write(f'Bắt đầu tạo {count} đơn hàng...')

        # Kiểm tra dữ liệu cần thiết
        if not self.check_prerequisites():
            return

        # Tạo đơn hàng
        orders = self.create_orders(count)

        # Tạo đánh giá cho một số đơn hàng đã giao
        self.create_ratings(orders)

        self.stdout.write(
            self.style.SUCCESS(f'✅ Đã tạo thành công {len(orders)} đơn hàng!')
        )

    def clear_order_data(self):
        """Xóa tất cả dữ liệu đơn hàng"""
        FoodRating.objects.all().delete()
        OrderDetail.objects.all().delete()
        Order.objects.all().delete()
        self.stdout.write('✅ Đã xóa dữ liệu đơn hàng hiện có')

    def check_prerequisites(self):
        """Kiểm tra dữ liệu cần thiết có tồn tại không"""
        if not User.objects.filter(role__name='CUSTOMER').exists():
            self.stdout.write(
                self.style.ERROR('❌ Không tìm thấy khách hàng. Vui lòng tạo dữ liệu khách hàng trước.')
            )
            return False

        if not Restaurant.objects.exists():
            self.stdout.write(
                self.style.ERROR('❌ Không tìm thấy nhà hàng. Vui lòng tạo dữ liệu nhà hàng trước.')
            )
            return False

        if not Food.objects.exists():
            self.stdout.write(
                self.style.ERROR('❌ Không tìm thấy món ăn. Vui lòng tạo dữ liệu món ăn trước.')
            )
            return False

        if not OrderStatus.objects.exists():
            self.stdout.write(
                self.style.ERROR('❌ Không tìm thấy trạng thái đơn hàng. Vui lòng tạo dữ liệu trạng thái trước.')
            )
            return False

        return True

    def create_orders(self, count):
        """Tạo đơn hàng ngẫu nhiên"""
        customers = list(User.objects.filter(role__name='CUSTOMER'))
        restaurants = list(Restaurant.objects.all())
        order_statuses = list(OrderStatus.objects.all())

        if not customers or not restaurants:
            self.stdout.write(
                self.style.ERROR('❌ Không đủ dữ liệu để tạo đơn hàng')
            )
            return []

        orders = []
        payment_methods = ['CASH', 'MOMO', 'BANK_TRANSFER']

        # Địa chỉ giao hàng mẫu
        sample_addresses = [
            "123 Nguyễn Huệ, Quận 1, TP.HCM",
            "456 Lê Lợi, Quận 3, TP.HCM",
            "789 Trần Hưng Đạo, Quận 5, TP.HCM",
            "321 Võ Văn Tần, Quận 3, TP.HCM",
            "654 Điện Biên Phủ, Quận Bình Thạnh, TP.HCM",
            "987 Cách Mạng Tháng 8, Quận 10, TP.HCM"
        ]

        for i in range(count):
            customer = random.choice(customers)
            restaurant = random.choice(restaurants)

            # Lấy chi nhánh ngẫu nhiên của nhà hàng
            branch = restaurant.branches.first()
            if not branch:
                continue

            # Tạo mã đơn hàng unique
            order_code = f"ORD{timezone.now().strftime('%Y%m%d')}{str(i+1).zfill(4)}"

            # Ngày tạo đơn hàng (trong 30 ngày qua)
            created_date = timezone.now() - timedelta(days=random.randint(0, 30))

            # Thông tin giao hàng
            delivery_info = customer.delivery_addresses.filter(is_default=True).first()
            if delivery_info:
                delivery_name = delivery_info.address_name
                delivery_phone = delivery_info.phone_number
                delivery_address = delivery_info.full_address
            else:
                delivery_name = customer.full_name
                delivery_phone = customer.phone_number
                delivery_address = random.choice(sample_addresses)

            # Tính toán số tiền
            delivery_fee = Decimal(str(random.randint(15000, 25000)))

            # Tạo đơn hàng
            order = Order.objects.create(
                customer=customer,
                restaurant=restaurant,
                branch=branch,
                order_code=order_code,
                delivery_name=delivery_name,
                delivery_phone=delivery_phone,
                delivery_address=delivery_address,
                payment_method=random.choice(payment_methods),
                subtotal=Decimal('0'),  # Sẽ cập nhật sau
                delivery_fee=delivery_fee,
                total_amount=Decimal('0'),  # Sẽ cập nhật sau
                status=random.choice(order_statuses),
                note=f"Ghi chú đơn hàng {i+1}" if random.choice([True, False]) else "",
                created_at=created_date,
                updated_at=created_date
            )

            # Tạo chi tiết đơn hàng
            subtotal = self.create_order_details(order, restaurant)

            # Cập nhật tổng tiền
            order.subtotal = subtotal
            order.total_amount = subtotal + delivery_fee
            order.save()

            # Cập nhật thời gian xác nhận và giao hàng dựa trên trạng thái
            if order.status.name in ['CONFIRMED', 'PREPARING', 'READY', 'DELIVERING', 'DELIVERED']:
                order.confirmed_at = created_date + timedelta(minutes=random.randint(5, 30))

            if order.status.name == 'DELIVERED':
                order.delivered_at = created_date + timedelta(hours=random.randint(1, 3))

            order.save()
            orders.append(order)

            if (i + 1) % 10 == 0:
                self.stdout.write(f'Đã tạo {i + 1}/{count} đơn hàng...')

        return orders

    def create_order_details(self, order, restaurant):
        """Tạo chi tiết đơn hàng"""
        foods = list(restaurant.foods.filter(is_available=True))
        if not foods:
            return Decimal('0')

        subtotal = Decimal('0')
        num_items = random.randint(1, 5)  # 1-5 món ăn per đơn hàng

        selected_foods = random.sample(foods, min(num_items, len(foods)))

        for food in selected_foods:
            quantity = random.randint(1, 3)
            food_price = food.base_price
            item_subtotal = food_price * quantity

            OrderDetail.objects.create(
                order=order,
                food_name=food.name,
                food_image=food.image,
                food_price=food_price,
                quantity=quantity,
                customizations="",  # Có thể mở rộng thêm
                note=f"Ghi chú cho {food.name}" if random.choice([True, False]) else "",
                subtotal=item_subtotal
            )

            subtotal += item_subtotal

        return subtotal

    def create_ratings(self, orders):
        """Tạo đánh giá cho đơn hàng đã giao"""
        delivered_orders = [order for order in orders if order.status.name == 'DELIVERED']

        if not delivered_orders:
            self.stdout.write('Không có đơn hàng nào đã giao để tạo đánh giá')
            return

        ratings_count = 0

        for order in delivered_orders:
            # 70% khả năng có đánh giá
            if random.random() < 0.7:
                order_details = order.details.all()

                for detail in order_details:
                    # 60% khả năng đánh giá từng món
                    if random.random() < 0.6:
                        rating_value = random.choices(
                            [1, 2, 3, 4, 5],
                            weights=[5, 10, 15, 35, 35]  # Thiên về đánh giá tích cực
                        )[0]

                        comments = [
                            "Món ăn ngon, giao hàng nhanh!",
                            "Chất lượng tốt, sẽ đặt lại!",
                            "Đóng gói cẩn thận, món ăn còn nóng",
                            "Vị ngon, phù hợp khẩu vị",
                            "Giao hàng đúng giờ, nhân viên thân thiện",
                            "Món ăn đúng như mô tả",
                            "Tạm ổn, có thể cải thiện thêm",
                            "Không đúng với kỳ vọng",
                            "Cần cải thiện chất lượng"
                        ]

                        comment = ""
                        if rating_value >= 4:
                            comment = random.choice(comments[:6])
                        elif rating_value == 3:
                            comment = random.choice(comments[6:7])
                        else:
                            comment = random.choice(comments[7:])

                        FoodRating.objects.create(
                            order=order,
                            customer=order.customer,
                            food_name=detail.food_name,
                            rating=rating_value,
                            comment=comment,
                            created_at=order.delivered_at + timedelta(hours=random.randint(1, 24))
                        )
                        ratings_count += 1

        self.stdout.write(f'✅ Đã tạo {ratings_count} đánh giá cho các đơn hàng')