from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from foodspots.models import *
from decimal import Decimal
import random
from datetime import datetime, timedelta
import json

User = get_user_model()

class Command(BaseCommand):
    help = 'Load basic data for testing with time distribution'

    def handle(self, *args, **options):
        self.stdout.write('Starting basic data creation...')

        # Create roles
        self.create_roles()

        # Create order statuses
        self.create_order_statuses()

        # Create categories
        self.create_categories()

        # Create sample users and restaurants
        self.create_sample_restaurants()

        # Create customers
        self.create_sample_customers()

        # Create orders with time distribution
        self.create_orders_with_timeline()

        self.stdout.write(self.style.SUCCESS('Successfully created basic data!'))

    def create_roles(self):
        roles = [
            ('CUSTOMER', 'Customer'),
            ('RESTAURANT_OWNER', 'Restaurant Owner'),
            ('ADMIN', 'Administrator'),
        ]

        for name, desc in roles:
            Role.objects.get_or_create(name=name, defaults={'description': desc})

        self.stdout.write('Created roles')

    def create_order_statuses(self):
        statuses = [
            ('PENDING', 'Pending'),
            ('CONFIRMED', 'Confirmed'),
            ('PREPARING', 'Preparing'),
            ('READY', 'Ready'),
            ('DELIVERING', 'Delivering'),
            ('DELIVERED', 'Delivered'),
            ('CANCELLED', 'Cancelled'),
            ('RETURNED', 'Returned'),
        ]

        for name, desc in statuses:
            OrderStatus.objects.get_or_create(name=name, defaults={'description': desc})

        self.stdout.write('Created order statuses')

    def create_categories(self):
        categories = [
            'Vietnamese Food',
            'Fast Food',
            'Asian Cuisine',
            'Beverages',
            'Desserts',
        ]

        for cat in categories:
            FoodCategory.objects.get_or_create(
                name=cat,
                defaults={'description': f'{cat} category', 'is_active': True}
            )

        self.stdout.write('Created food categories')

    def create_sample_restaurants(self):
        owner_role = Role.objects.get(name='RESTAURANT_OWNER')
        viet_category = FoodCategory.objects.get(name='Vietnamese Food')
        fast_category = FoodCategory.objects.get(name='Fast Food')
        beverage_category = FoodCategory.objects.get(name='Beverages')

        restaurants_data = [
            ('Pho Restaurant', 'owner1', 'Pho Owner', 6),
            ('Burger House', 'owner2', 'Burger Owner', 4),
            ('Asian Kitchen', 'owner3', 'Asian Owner', 2),
            ('Coffee Shop', 'owner4', 'Coffee Owner', 1),
        ]

        for i, (rest_name, username, full_name, months_ago) in enumerate(restaurants_data):
            created_at = timezone.now() - timedelta(days=months_ago * 30)

            # Create owner
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'full_name': full_name,
                    'email': f'{username}@example.com',
                    'phone_number': f'09012345{60 + i}',
                    'role': owner_role,
                    'created_at': created_at
                }
            )

            if created:
                user.set_password('123456')
                user.save()

            # Create restaurant
            restaurant, created = Restaurant.objects.get_or_create(
                owner=user,
                defaults={
                    'name': rest_name,
                    'description': f'{rest_name} description',
                    'phone_number': user.phone_number,
                    'email': user.email,
                    'is_active': True,
                    'created_at': created_at
                }
            )

            # Create branch
            Branch.objects.get_or_create(
                restaurant=restaurant,
                name='Main Branch',
                defaults={
                    'address': f'123 Main St, District 1, Ho Chi Minh City',
                    'phone_number': user.phone_number,
                    'is_open': True,
                    'created_at': created_at
                }
            )

            # Create foods based on restaurant type
            if 'Pho' in rest_name:
                foods = [
                    ('Pho Bo', 45000, 'Beef noodle soup', viet_category),
                    ('Pho Ga', 40000, 'Chicken noodle soup', viet_category),
                    ('Vietnamese Coffee', 15000, 'Traditional coffee', beverage_category),
                ]
            elif 'Burger' in rest_name:
                foods = [
                    ('Beef Burger', 60000, 'Classic beef burger', fast_category),
                    ('Chicken Burger', 55000, 'Grilled chicken burger', fast_category),
                    ('French Fries', 25000, 'Crispy fries', fast_category),
                    ('Soft Drink', 12000, 'Carbonated drink', beverage_category),
                ]
            elif 'Asian' in rest_name:
                foods = [
                    ('Fried Rice', 35000, 'Asian style fried rice', viet_category),
                    ('Spring Rolls', 30000, 'Fresh spring rolls', viet_category),
                    ('Green Tea', 10000, 'Traditional green tea', beverage_category),
                ]
            else:  # Coffee Shop
                foods = [
                    ('Espresso', 25000, 'Strong coffee', beverage_category),
                    ('Cappuccino', 30000, 'Coffee with milk foam', beverage_category),
                    ('Croissant', 20000, 'Buttery pastry', fast_category),
                ]

            for food_name, price, desc, category in foods:
                Food.objects.get_or_create(
                    restaurant=restaurant,
                    name=food_name,
                    defaults={
                        'category': category,
                        'description': desc,
                        'base_price': Decimal(str(price)),
                        'preparation_time': random.randint(5, 20),
                        'is_available': True,
                        'created_at': created_at + timedelta(days=random.randint(1, 15))
                    }
                )

        self.stdout.write('Created sample restaurants and foods')

    def create_sample_customers(self):
        customer_role = Role.objects.get(name='CUSTOMER')

        customers_data = [
            ('customer1', 'John Doe', 'john@example.com', '0901111111', 'M', 5),
            ('customer2', 'Jane Smith', 'jane@example.com', '0902222222', 'F', 4),
            ('customer3', 'Mike Johnson', 'mike@example.com', '0903333333', 'M', 3),
            ('customer4', 'Sarah Wilson', 'sarah@example.com', '0904444444', 'F', 2),
            ('customer5', 'David Brown', 'david@example.com', '0905555555', 'M', 1),
        ]

        for username, full_name, email, phone, gender, months_ago in customers_data:
            created_at = timezone.now() - timedelta(days=months_ago * 30)

            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'full_name': full_name,
                    'email': email,
                    'phone_number': phone,
                    'gender': gender,
                    'role': customer_role,
                    'date_of_birth': datetime(1990 + random.randint(0, 10),
                                            random.randint(1, 12),
                                            random.randint(1, 28)).date(),
                    'created_at': created_at
                }
            )

            if created:
                user.set_password('123456')
                user.save()

                # Create delivery address
                DeliveryInformation.objects.create(
                    user=user,
                    address_name='Home',
                    full_address=f'Address for {full_name}, District 1, Ho Chi Minh City',
                    phone_number=phone,
                    is_default=True,
                    created_at=created_at + timedelta(days=1)
                )

        self.stdout.write('Created sample customers')

    def create_orders_with_timeline(self):
        customers = User.objects.filter(role__name='CUSTOMER')
        restaurants = Restaurant.objects.all()
        statuses = OrderStatus.objects.all()

        # Create orders for last 60 days
        orders_created = 0

        for days_ago in range(60):
            order_date = timezone.now() - timedelta(days=days_ago)

            # More orders on recent days
            if days_ago < 7:
                daily_orders = random.randint(3, 8)
            elif days_ago < 30:
                daily_orders = random.randint(2, 5)
            else:
                daily_orders = random.randint(1, 3)

            for _ in range(daily_orders):
                customer = random.choice(customers)
                restaurant = random.choice(restaurants)

                # Only use restaurants that existed at that time
                if restaurant.created_at > order_date:
                    continue

                # Choose status based on age
                if days_ago == 0:  # Today
                    status = random.choice([s for s in statuses if s.name in ['PENDING', 'CONFIRMED', 'PREPARING']])
                elif days_ago <= 2:  # Recent
                    status = random.choice([s for s in statuses if s.name in ['DELIVERED', 'CANCELLED']])
                else:  # Older
                    status = next(s for s in statuses if s.name == 'DELIVERED')

                delivery_info = customer.delivery_addresses.first()
                if not delivery_info:
                    continue

                # Create order
                order_code = f'FS{orders_created + 1000:06d}'

                order_time = order_date.replace(
                    hour=random.choice([11, 12, 13, 18, 19, 20]),
                    minute=random.randint(0, 59)
                )

                order = Order.objects.create(
                    customer=customer,
                    restaurant=restaurant,
                    branch=restaurant.branches.first(),
                    order_code=order_code,
                    delivery_name=customer.full_name,
                    delivery_phone=delivery_info.phone_number,
                    delivery_address=delivery_info.full_address,
                    payment_method=random.choice(['CASH', 'MOMO', 'BANK_TRANSFER']),
                    subtotal=Decimal('0'),
                    delivery_fee=Decimal('15000'),
                    total_amount=Decimal('0'),
                    status=status,
                    created_at=order_time
                )

                # Create order details
                restaurant_foods = Food.objects.filter(restaurant=restaurant)
                num_items = random.randint(1, 3)
                selected_foods = random.sample(list(restaurant_foods), min(num_items, len(restaurant_foods)))

                total_subtotal = Decimal('0')

                for food in selected_foods:
                    quantity = random.randint(1, 2)
                    item_price = food.base_price
                    subtotal = item_price * quantity
                    total_subtotal += subtotal

                    OrderDetail.objects.create(
                        order=order,
                        food_name=food.name,
                        food_price=item_price,
                        quantity=quantity,
                        customizations='[]',
                        subtotal=subtotal
                    )

                # Update order totals
                delivery_fee = Decimal('15000') if total_subtotal < 100000 else Decimal('0')
                order.subtotal = total_subtotal
                order.delivery_fee = delivery_fee
                order.total_amount = total_subtotal + delivery_fee

                # Set timestamps
                if status.name in ['CONFIRMED', 'PREPARING', 'READY', 'DELIVERING', 'DELIVERED']:
                    order.confirmed_at = order_time + timedelta(minutes=random.randint(5, 30))

                if status.name == 'DELIVERED':
                    order.delivered_at = order_time + timedelta(minutes=random.randint(30, 90))

                order.save()
                orders_created += 1

                # Create ratings for delivered orders (60% chance)
                if status.name == 'DELIVERED' and random.random() < 0.6:
                    for detail in order.details.all():
                        if random.random() < 0.8:  # 80% of items get rated
                            rating = random.choices([1, 2, 3, 4, 5], weights=[5, 10, 15, 30, 40])[0]
                            comments = {
                                5: ['Excellent!', 'Great food!', 'Will order again!'],
                                4: ['Very good', 'Tasty', 'Good quality'],
                                3: ['Okay', 'Average', 'Not bad'],
                                2: ['Could be better', 'Disappointing'],
                                1: ['Poor quality', 'Not satisfied']
                            }

                            comment = random.choice(comments[rating]) if random.random() < 0.7 else ''

                            FoodRating.objects.create(
                                order=order,
                                customer=customer,
                                food_name=detail.food_name,
                                rating=rating,
                                comment=comment,
                                created_at=order.delivered_at + timedelta(hours=random.randint(1, 24))
                            )

        self.stdout.write(f'Created {orders_created} orders with realistic timeline')

        # Print summary
        self.stdout.write('\n=== DATA SUMMARY ===')
        self.stdout.write(f'Users: {User.objects.count()}')
        self.stdout.write(f'Restaurants: {Restaurant.objects.count()}')
        self.stdout.write(f'Foods: {Food.objects.count()}')
        self.stdout.write(f'Orders: {Order.objects.count()}')
        self.stdout.write(f'Order Details: {OrderDetail.objects.count()}')
        self.stdout.write(f'Ratings: {FoodRating.objects.count()}')
        self.stdout.write('====================')