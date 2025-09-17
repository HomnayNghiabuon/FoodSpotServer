"""
Management command to load comprehensive test data for statistics and analytics
Generates realistic order patterns, customer behaviors, and food performance data
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from datetime import datetime, timedelta, time
import random
from decimal import Decimal
from faker import Faker

from foodspots.models import *


class Command(BaseCommand):
    help = 'Load comprehensive test data for statistics and analytics'

    def __init__(self):
        super().__init__()
        self.fake = Faker('vi_VN')  # Vietnamese locale
        self.restaurants = []
        self.customers = []
        self.foods = []
        self.order_statuses = {}

        # Define realistic patterns
        self.peak_hours = [11, 12, 13, 18, 19, 20]  # Lunch and dinner
        self.popular_foods = []  # Will be set based on restaurants
        self.vip_customers = []  # High-value customers

        # Business patterns
        self.weekday_multiplier = {
            0: 0.8,  # Monday
            1: 0.9,  # Tuesday
            2: 1.0,  # Wednesday
            3: 1.1,  # Thursday
            4: 1.3,  # Friday
            5: 1.5,  # Saturday
            6: 1.2,  # Sunday
        }

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=90,
            help='Number of days of data to generate (default: 90)'
        )
        parser.add_argument(
            '--orders-per-day',
            type=int,
            default=50,
            help='Average orders per day per restaurant (default: 50)'
        )
        parser.add_argument(
            '--restaurants',
            type=int,
            default=5,
            help='Number of restaurants to use (default: 5, max: available)'
        )
        parser.add_argument(
            '--new-customers',
            type=int,
            default=200,
            help='Number of new customers to create (default: 200)'
        )
        parser.add_argument(
            '--clear-data',
            action='store_true',
            help='Clear existing orders before generating new data'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🚀 Starting statistics data generation...'))

        # Get options
        days = options['days']
        orders_per_day = options['orders_per_day']
        max_restaurants = options['restaurants']
        new_customers_count = options['new_customers']
        clear_data = options['clear_data']

        # Validate and setup
        if clear_data:
            self.clear_existing_data()

        self.load_existing_data(max_restaurants)

        if not self.restaurants:
            self.stdout.write(self.style.ERROR('❌ No restaurants found. Please create restaurants first.'))
            return

        with transaction.atomic():
            # Create new customers for diverse segments
            self.create_customers(new_customers_count)

            # Generate orders with realistic patterns
            self.generate_orders(days, orders_per_day)

            # Create ratings for delivered orders
            self.create_ratings()

            # Print statistics
            self.print_generation_statistics()

        self.stdout.write(self.style.SUCCESS('✅ Statistics data generation completed!'))

    def clear_existing_data(self):
        """Clear existing order data for fresh start"""
        self.stdout.write('🧹 Clearing existing order data...')

        Order.objects.all().delete()
        FoodRating.objects.all().delete()

        self.stdout.write(self.style.SUCCESS('✅ Existing data cleared'))

    def load_existing_data(self, max_restaurants):
        """Load existing restaurants, customers, foods, and statuses"""
        self.stdout.write('📋 Loading existing data...')

        # Load restaurants (limit to specified number)
        self.restaurants = list(Restaurant.objects.filter(is_active=True)[:max_restaurants])
        self.stdout.write(f'   - {len(self.restaurants)} restaurants loaded')

        # Load customers
        self.customers = list(User.objects.filter(role__name='CUSTOMER'))
        self.stdout.write(f'   - {len(self.customers)} existing customers loaded')

        # Load foods per restaurant
        for restaurant in self.restaurants:
            restaurant_foods = list(restaurant.foods.filter(is_available=True))
            self.foods.extend(restaurant_foods)

            # Mark some foods as popular (will get more orders)
            if restaurant_foods:
                popular_count = max(1, len(restaurant_foods) // 3)
                self.popular_foods.extend(random.sample(restaurant_foods, popular_count))

        self.stdout.write(f'   - {len(self.foods)} foods loaded')
        self.stdout.write(f'   - {len(self.popular_foods)} popular foods identified')

        # Load order statuses
        for status in OrderStatus.objects.all():
            self.order_statuses[status.name] = status

    def create_customers(self, count):
        """Create diverse customer segments"""
        self.stdout.write(f'👥 Creating {count} new customers...')

        new_customers = []
        customer_role = Role.objects.get(name='CUSTOMER')

        for i in range(count):
            # Generate customer data
            username = self.fake.user_name() + str(random.randint(1000, 9999))
            email = self.fake.email()
            full_name = self.fake.name()
            phone = self.fake.phone_number()[:15]

            # Create customer segments
            segment = random.choices(
                ['regular', 'frequent', 'vip', 'occasional'],
                weights=[50, 25, 10, 15]
            )[0]

            customer = User.objects.create_user(
                username=username,
                email=email,
                full_name=full_name,
                phone_number=phone,
                role=customer_role,
                gender=random.choice(['M', 'F']),
                date_of_birth=self.fake.date_of_birth(minimum_age=18, maximum_age=60)
            )

            # Create delivery address
            DeliveryInformation.objects.create(
                user=customer,
                address_name='Nhà',
                full_address=self.fake.address(),
                phone_number=phone,
                is_default=True
            )

            # Create cart
            Cart.objects.create(user=customer)

            new_customers.append(customer)

            # Mark VIP customers (will have higher order frequency and value)
            if segment == 'vip':
                self.vip_customers.append(customer)

        self.customers.extend(new_customers)
        self.stdout.write(f'   - {len(new_customers)} new customers created')
        self.stdout.write(f'   - {len(self.vip_customers)} VIP customers identified')

    def generate_orders(self, days, orders_per_day):
        """Generate realistic orders with business patterns"""
        self.stdout.write(f'📊 Generating orders for {days} days...')

        total_orders = 0
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days)

        for single_date in self.date_range(start_date, end_date):
            # Apply weekday multiplier
            weekday = single_date.weekday()
            daily_orders = int(orders_per_day * self.weekday_multiplier[weekday])

            # Add some randomness
            daily_orders = random.randint(
                int(daily_orders * 0.7),
                int(daily_orders * 1.3)
            )

            # Generate orders for this day
            for _ in range(daily_orders):
                for restaurant in self.restaurants:
                    if random.random() < 0.3:  # 30% chance per restaurant
                        self.create_single_order(single_date, restaurant)
                        total_orders += 1

        self.stdout.write(f'   - {total_orders} orders generated')

    def create_single_order(self, order_date, restaurant):
        """Create a single realistic order"""

        # Select customer with realistic probability
        customer = self.select_customer_with_probability()

        # Generate realistic order time
        order_time = self.generate_realistic_time(order_date)

        # Select foods for this order
        order_foods = self.select_order_foods(restaurant)

        # Calculate totals
        subtotal = sum(food['price'] * food['quantity'] for food in order_foods)
        delivery_fee = Decimal(random.choice([0, 15000, 20000, 25000]))  # Free or paid delivery
        total_amount = subtotal + delivery_fee

        # Get customer's delivery info
        delivery_info = customer.delivery_addresses.filter(is_default=True).first()
        if not delivery_info:
            delivery_info = customer.delivery_addresses.first()

        # Create order
        order = Order.objects.create(
            customer=customer,
            restaurant=restaurant,
            branch=restaurant.branches.first(),  # Use first branch
            order_code=f'ORD{random.randint(100000, 999999)}',
            delivery_name=delivery_info.address_name if delivery_info else customer.full_name,
            delivery_phone=delivery_info.phone_number if delivery_info else customer.phone_number,
            delivery_address=delivery_info.full_address if delivery_info else self.fake.address(),
            payment_method=random.choices(
                ['CASH', 'MOMO', 'BANK_TRANSFER'],
                weights=[60, 30, 10]
            )[0],
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total_amount=total_amount,
            status=self.select_order_status(),
            note=self.fake.text(max_nb_chars=100) if random.random() < 0.2 else '',
            created_at=order_time,
            updated_at=order_time
        )

        # Set completion timestamps for delivered orders
        if order.status.name == 'DELIVERED':
            confirmed_time = order_time + timedelta(minutes=random.randint(5, 30))
            delivered_time = confirmed_time + timedelta(minutes=random.randint(20, 90))

            order.confirmed_at = confirmed_time
            order.delivered_at = delivered_time
            order.save()

        # Create order details
        for food_data in order_foods:
            OrderDetail.objects.create(
                order=order,
                food_name=food_data['food'].name,
                food_image=food_data['food'].image,
                food_price=food_data['food'].base_price,
                quantity=food_data['quantity'],
                customizations=self.generate_customizations(),
                note=self.fake.text(max_nb_chars=50) if random.random() < 0.1 else '',
                subtotal=food_data['price'] * food_data['quantity']
            )

    def select_customer_with_probability(self):
        """Select customer with realistic probability based on segments"""

        # VIP customers order more frequently
        if self.vip_customers and random.random() < 0.4:
            return random.choice(self.vip_customers)

        # Regular customer selection
        return random.choice(self.customers)

    def generate_realistic_time(self, order_date):
        """Generate realistic order time with peak hour patterns"""

        # Peak hours have higher probability
        if random.random() < 0.6:  # 60% chance for peak hours
            hour = random.choice(self.peak_hours)
        else:
            # Non-peak hours (avoid very early/late hours)
            hour = random.choice([9, 10, 14, 15, 16, 17, 21, 22])

        minute = random.randint(0, 59)
        second = random.randint(0, 59)

        return timezone.make_aware(
            datetime.combine(order_date, time(hour, minute, second))
        )

    def select_order_foods(self, restaurant):
        """Select foods for an order with realistic patterns"""

        restaurant_foods = [f for f in self.foods if f.restaurant == restaurant]
        if not restaurant_foods:
            return []

        # Order size distribution
        num_items = random.choices([1, 2, 3, 4, 5], weights=[40, 30, 15, 10, 5])[0]

        selected_foods = []

        for _ in range(num_items):
            # Popular foods have higher probability
            if self.popular_foods and random.random() < 0.4:
                popular_restaurant_foods = [f for f in self.popular_foods if f.restaurant == restaurant]
                if popular_restaurant_foods:
                    food = random.choice(popular_restaurant_foods)
                else:
                    food = random.choice(restaurant_foods)
            else:
                food = random.choice(restaurant_foods)

            # Quantity distribution
            quantity = random.choices([1, 2, 3, 4], weights=[70, 20, 8, 2])[0]

            selected_foods.append({
                'food': food,
                'quantity': quantity,
                'price': food.base_price
            })

        return selected_foods

    def select_order_status(self):
        """Select order status with realistic distribution"""

        status_weights = {
            'DELIVERED': 85,  # Most orders are delivered
            'CANCELLED': 8,   # Some cancellations
            'PENDING': 3,     # Few pending
            'CONFIRMED': 2,   # Few in progress
            'PREPARING': 1,   # Few preparing
            'READY': 1,       # Few ready
        }

        status_names = list(status_weights.keys())
        weights = list(status_weights.values())

        selected_status = random.choices(status_names, weights=weights)[0]
        return self.order_statuses[selected_status]

    def generate_customizations(self):
        """Generate realistic customization text"""

        if random.random() < 0.3:  # 30% chance of customizations
            customizations = random.choices([
                'Ít cay',
                'Không hành',
                'Thêm rau',
                'Ít đường',
                'Không đá',
                'Size lớn',
                'Thêm thịt',
                'Không MSG'
            ], k=random.randint(1, 2))
            return ', '.join(customizations)

        return ''

    def create_ratings(self):
        """Create ratings for delivered orders"""
        self.stdout.write('⭐ Creating food ratings...')

        delivered_orders = Order.objects.filter(status__name='DELIVERED')
        ratings_created = 0

        for order in delivered_orders:
            # 60% chance customer will rate
            if random.random() < 0.6:
                for detail in order.details.all():
                    # Rating distribution (more positive ratings)
                    rating = random.choices([1, 2, 3, 4, 5], weights=[2, 3, 10, 25, 60])[0]

                    # Generate comment based on rating
                    if rating >= 4:
                        comments = [
                            'Rất ngon, sẽ đặt lại!',
                            'Chất lượng tuyệt vời',
                            'Món ăn đậm đà, ship nhanh',
                            'Rất hài lòng với dịch vụ',
                            'Ngon như mong đợi'
                        ]
                    elif rating == 3:
                        comments = [
                            'Bình thường, tạm được',
                            'Không đặc biệt lắm',
                            'Có thể cải thiện thêm'
                        ]
                    else:
                        comments = [
                            'Không như mong đợi',
                            'Chất lượng cần cải thiện',
                            'Giao hàng chậm'
                        ]

                    comment = random.choice(comments) if random.random() < 0.7 else ''

                    FoodRating.objects.create(
                        order=order,
                        customer=order.customer,
                        food_name=detail.food_name,
                        rating=rating,
                        comment=comment,
                        created_at=order.delivered_at + timedelta(hours=random.randint(1, 48))
                    )
                    ratings_created += 1

        self.stdout.write(f'   - {ratings_created} ratings created')

    def date_range(self, start_date, end_date):
        """Generate date range"""
        for n in range(int((end_date - start_date).days)):
            yield start_date + timedelta(n)

    def print_generation_statistics(self):
        """Print comprehensive statistics of generated data"""
        self.stdout.write('\n📈 GENERATION STATISTICS')
        self.stdout.write('=' * 50)

        # Basic counts
        total_orders = Order.objects.count()
        total_customers = User.objects.filter(role__name='CUSTOMER').count()
        total_ratings = FoodRating.objects.count()

        self.stdout.write(f'📊 Basic Metrics:')
        self.stdout.write(f'   - Total Orders: {total_orders:,}')
        self.stdout.write(f'   - Total Customers: {total_customers:,}')
        self.stdout.write(f'   - Total Ratings: {total_ratings:,}')
        self.stdout.write(f'   - Restaurants: {len(self.restaurants)}')

        # Order status distribution
        self.stdout.write(f'\n📋 Order Status Distribution:')
        for status in OrderStatus.objects.all():
            count = Order.objects.filter(status=status).count()
            percentage = (count / total_orders * 100) if total_orders > 0 else 0
            self.stdout.write(f'   - {status.get_name_display()}: {count:,} ({percentage:.1f}%)')

        # Revenue statistics
        delivered_orders = Order.objects.filter(status__name='DELIVERED')
        total_revenue = delivered_orders.aggregate(
            total=models.Sum('total_amount')
        )['total'] or 0

        avg_order_value = delivered_orders.aggregate(
            avg=models.Avg('total_amount')
        )['avg'] or 0

        self.stdout.write(f'\n💰 Revenue Statistics:')
        self.stdout.write(f'   - Total Revenue: {total_revenue:,.0f} VND')
        self.stdout.write(f'   - Average Order Value: {avg_order_value:,.0f} VND')
        self.stdout.write(f'   - Delivered Orders: {delivered_orders.count():,}')

        # Date range
        if total_orders > 0:
            first_order = Order.objects.order_by('created_at').first()
            last_order = Order.objects.order_by('-created_at').first()

            self.stdout.write(f'\n📅 Date Range:')
            self.stdout.write(f'   - First Order: {first_order.created_at.strftime("%Y-%m-%d %H:%M")}')
            self.stdout.write(f'   - Last Order: {last_order.created_at.strftime("%Y-%m-%d %H:%M")}')

        # Top performing data
        self.stdout.write(f'\n🏆 Performance Highlights:')

        # Top restaurant by orders
        top_restaurant = Order.objects.values('restaurant__name').annotate(
            order_count=models.Count('id')
        ).order_by('-order_count').first()

        if top_restaurant:
            self.stdout.write(f'   - Top Restaurant: {top_restaurant["restaurant__name"]} ({top_restaurant["order_count"]} orders)')

        # Top food by quantity
        top_food = OrderDetail.objects.values('food_name').annotate(
            total_quantity=models.Sum('quantity')
        ).order_by('-total_quantity').first()

        if top_food:
            self.stdout.write(f'   - Top Food: {top_food["food_name"]} ({top_food["total_quantity"]} sold)')

        # Customer with most orders
        top_customer = Order.objects.values('customer__full_name').annotate(
            order_count=models.Count('id')
        ).order_by('-order_count').first()

        if top_customer:
            self.stdout.write(f'   - Top Customer: {top_customer["customer__full_name"]} ({top_customer["order_count"]} orders)')

        self.stdout.write('\n🎯 Data Generation Quality:')

        # Peak hour distribution
        peak_hour_orders = Order.objects.filter(
            created_at__hour__in=self.peak_hours
        ).count()
        peak_percentage = (peak_hour_orders / total_orders * 100) if total_orders > 0 else 0
        self.stdout.write(f'   - Peak Hour Orders: {peak_percentage:.1f}%')

        # VIP customer orders
        if self.vip_customers:
            vip_orders = Order.objects.filter(customer__in=self.vip_customers).count()
            vip_percentage = (vip_orders / total_orders * 100) if total_orders > 0 else 0
            self.stdout.write(f'   - VIP Customer Orders: {vip_percentage:.1f}%')

        # Rating distribution
        if total_ratings > 0:
            avg_rating = FoodRating.objects.aggregate(
                avg=models.Avg('rating')
            )['avg'] or 0
            self.stdout.write(f'   - Average Rating: {avg_rating:.2f}/5.0')

        self.stdout.write('=' * 50)