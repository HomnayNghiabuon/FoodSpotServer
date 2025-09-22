from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from foodspots.models import *
from decimal import Decimal
import random
from datetime import datetime, timedelta
import json
import time

User = get_user_model()

class Command(BaseCommand):
    help = 'Load fresh data with time distribution (clears existing data first)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--keep-existing',
            action='store_true',
            help='Keep existing data (default: clear all)',
        )

    def handle(self, *args, **options):
        if not options['keep_existing']:
            self.clear_all_data()

        self.stdout.write('Starting fresh data creation with time distribution...')

        # Create basic data
        self.create_basic_data()

        # Create restaurants with timeline
        restaurants = self.create_restaurants_with_timeline()

        # Create customers with timeline
        customers = self.create_customers_with_timeline()

        # Create orders with realistic patterns
        orders = self.create_orders_with_timeline(customers, restaurants)

        # Create ratings
        self.create_ratings(orders)

        self.print_summary()
        self.stdout.write(self.style.SUCCESS('Successfully created fresh data!'))

    def clear_all_data(self):
        self.stdout.write('Clearing all existing data...')

        # Order of deletion to avoid foreign key constraints
        models_to_clear = [
            FoodRating,
            CustomerChoiceFoodCustomization,
            OrderDetail,
            Order,
            SubCartItem,
            SubCart,
            Cart,
            DeliveryInformation,
            BranchFood,
            FoodCustomizationAssignment,
            CustomizationOption,
            FoodCustomization,
            Food,
            Branch,
            Restaurant,
        ]

        for model in models_to_clear:
            count = model.objects.count()
            if count > 0:
                model.objects.all().delete()
                self.stdout.write(f'Cleared {count} {model.__name__} records')

        # Clear users except superuser
        user_count = User.objects.filter(is_superuser=False).count()
        if user_count > 0:
            User.objects.filter(is_superuser=False).delete()
            self.stdout.write(f'Cleared {user_count} User records')

    def create_basic_data(self):
        # Create roles
        roles = [
            ('CUSTOMER', 'Customer'),
            ('RESTAURANT_OWNER', 'Restaurant Owner'),
            ('ADMIN', 'Administrator'),
        ]

        for name, desc in roles:
            Role.objects.get_or_create(name=name, defaults={'description': desc})

        # Create order statuses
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

        # Create food categories
        categories = [
            ('Vietnamese Food', 'Traditional Vietnamese cuisine'),
            ('Fast Food', 'Quick service food'),
            ('Asian Cuisine', 'Asian dishes'),
            ('International', 'International dishes'),
            ('Beverages', 'Drinks and beverages'),
            ('Desserts', 'Sweet treats'),
            ('Healthy Food', 'Nutritious options'),
        ]

        for name, desc in categories:
            FoodCategory.objects.get_or_create(
                name=name,
                defaults={'description': desc, 'is_active': True}
            )

        self.stdout.write('Created basic data (roles, statuses, categories)')

    def create_restaurants_with_timeline(self):
        owner_role = Role.objects.get(name='RESTAURANT_OWNER')

        # Use timestamp to ensure unique phone numbers
        base_timestamp = int(time.time()) % 100000

        restaurants_data = [
            # Established restaurants (6-18 months old)
            ('Pho Saigon Traditional', 'Traditional Vietnamese pho restaurant', 15, 'Vietnamese Food'),
            ('Banh Mi Huynh Hoa', 'Famous Vietnamese sandwich shop', 12, 'Vietnamese Food'),
            ('Com Tam Cali', 'Broken rice specialist from California style', 10, 'Vietnamese Food'),
            ('Bun Bo Hue An Nam', 'Authentic Hue spicy noodle soup', 8, 'Vietnamese Food'),

            # Medium age restaurants (3-6 months)
            ('Pizza Napoli', 'Authentic Italian pizza', 6, 'International'),
            ('Seoul BBQ House', 'Korean barbecue restaurant', 5, 'Asian Cuisine'),
            ('Burger Station', 'American style burgers', 4, 'Fast Food'),
            ('Sushi Yamamoto', 'Premium Japanese sushi', 4, 'Asian Cuisine'),

            # New restaurants (0-3 months)
            ('Healthy Bowl', 'Fresh salads and healthy bowls', 2, 'Healthy Food'),
            ('Coffee & More', 'Specialty coffee and light meals', 1, 'Beverages'),
            ('Dessert Paradise', 'Premium desserts and sweets', 1, 'Desserts'),
            ('Thai Spice Garden', 'Authentic Thai cuisine', 0.5, 'Asian Cuisine'),
        ]

        restaurants = []

        for i, (name, description, months_ago, category_name) in enumerate(restaurants_data):
            created_at = timezone.now() - timedelta(days=int(months_ago * 30))

            # Generate unique phone and email
            phone = f'090{base_timestamp + i:07d}'
            username = f'owner_{base_timestamp + i}'

            # Create owner
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'full_name': f'Owner of {name}',
                    'email': f'{username}@foodspot.com',
                    'phone_number': phone,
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
                    'name': name,
                    'description': description,
                    'phone_number': phone,
                    'email': user.email,
                    'is_active': True,
                    'created_at': created_at
                }
            )

            # Create main branch
            Branch.objects.get_or_create(
                restaurant=restaurant,
                name='Main Branch',
                defaults={
                    'address': f'{100 + i} Main Street, District {(i % 12) + 1}, Ho Chi Minh City',
                    'phone_number': phone,
                    'is_open': True,
                    'opening_time': '08:00',
                    'closing_time': '22:00',
                    'created_at': created_at
                }
            )

            # Create foods based on category
            self.create_foods_for_restaurant(restaurant, category_name, created_at)

            restaurants.append(restaurant)
            self.stdout.write(f'Created restaurant: {name} ({months_ago} months old)')

        return restaurants

    def create_foods_for_restaurant(self, restaurant, category_name, created_at):
        category = FoodCategory.objects.get(name=category_name)

        food_templates = {
            'Vietnamese Food': [
                ('Pho Bo', 45000, 'Beef noodle soup with aromatic broth', 15),
                ('Pho Ga', 42000, 'Chicken noodle soup', 12),
                ('Banh Mi Thit', 18000, 'Vietnamese sandwich with pork', 5),
                ('Com Tam', 38000, 'Broken rice with grilled pork', 20),
                ('Bun Bo Hue', 48000, 'Spicy beef noodle soup from Hue', 18),
                ('Goi Cuon', 35000, 'Fresh spring rolls', 8),
            ],
            'Fast Food': [
                ('Classic Burger', 65000, 'Beef burger with lettuce and tomato', 12),
                ('Chicken Burger', 58000, 'Grilled chicken burger', 10),
                ('French Fries', 28000, 'Crispy golden fries', 8),
                ('Chicken Wings', 75000, 'Buffalo chicken wings (6 pieces)', 15),
                ('Onion Rings', 32000, 'Crispy onion rings', 8),
            ],
            'Asian Cuisine': [
                ('Bulgogi Set', 165000, 'Korean marinated beef BBQ', 25),
                ('Kimchi Fried Rice', 78000, 'Korean spicy fried rice', 15),
                ('Sushi Combo', 220000, 'Assorted sushi (12 pieces)', 20),
                ('Pad Thai', 68000, 'Thai stir-fried noodles', 12),
                ('Green Curry', 85000, 'Thai green curry with chicken', 18),
            ],
            'International': [
                ('Margherita Pizza', 125000, 'Classic Italian pizza with tomato and mozzarella', 18),
                ('Pepperoni Pizza', 145000, 'Pizza with pepperoni and cheese', 18),
                ('Pasta Carbonara', 95000, 'Creamy pasta with bacon', 15),
                ('Caesar Salad', 68000, 'Romaine lettuce with Caesar dressing', 8),
            ],
            'Beverages': [
                ('Vietnamese Coffee', 25000, 'Traditional drip coffee', 5),
                ('Cappuccino', 35000, 'Espresso with steamed milk', 3),
                ('Fresh Orange Juice', 28000, 'Freshly squeezed orange juice', 3),
                ('Smoothie Bowl', 48000, 'Acai smoothie bowl with fruits', 8),
            ],
            'Desserts': [
                ('Tiramisu', 55000, 'Italian coffee-flavored dessert', 10),
                ('Chocolate Lava Cake', 65000, 'Warm chocolate cake with molten center', 12),
                ('Ice Cream Sundae', 38000, 'Vanilla ice cream with toppings', 5),
                ('Che Ba Mau', 32000, 'Vietnamese three-color dessert', 8),
            ],
            'Healthy Food': [
                ('Quinoa Buddha Bowl', 85000, 'Nutritious bowl with quinoa and vegetables', 12),
                ('Avocado Toast', 48000, 'Whole grain toast with avocado', 8),
                ('Greek Salad', 65000, 'Fresh salad with feta cheese', 10),
                ('Protein Smoothie', 55000, 'High-protein fruit smoothie', 5),
            ]
        }

        # Create 4-6 foods per restaurant
        foods = food_templates.get(category_name, food_templates['Vietnamese Food'])
        selected_foods = random.sample(foods, min(random.randint(4, 6), len(foods)))

        for food_name, price, description, prep_time in selected_foods:
            food_created_at = created_at + timedelta(days=random.randint(1, 45))

            food, created = Food.objects.get_or_create(
                restaurant=restaurant,
                name=food_name,
                defaults={
                    'category': category,
                    'description': description,
                    'base_price': Decimal(str(price)),
                    'preparation_time': prep_time,
                    'is_available': True,
                    'created_at': food_created_at
                }
            )

            if created:
                self.create_food_customizations(food)

        # Add common beverages
        beverage_category = FoodCategory.objects.get(name='Beverages')
        common_drinks = [
            ('Iced Tea', 8000, 'Complimentary iced tea', 2),
            ('Soft Drink', 15000, 'Coca Cola, Pepsi, Sprite', 1),
            ('Bottled Water', 10000, 'Pure drinking water', 1),
        ]

        for drink_name, price, description, prep_time in common_drinks:
            Food.objects.get_or_create(
                restaurant=restaurant,
                name=drink_name,
                defaults={
                    'category': beverage_category,
                    'description': description,
                    'base_price': Decimal(str(price)),
                    'preparation_time': prep_time,
                    'is_available': True,
                    'created_at': created_at + timedelta(days=random.randint(1, 30))
                }
            )

    def create_food_customizations(self, food):
        restaurant = food.restaurant

        # Size customization (most foods have this)
        size_custom, created = FoodCustomization.objects.get_or_create(
            restaurant=restaurant,
            name='Size',
            defaults={
                'description': 'Choose portion size',
                'customization_type': 'SINGLE_CHOICE',
                'is_required': True,
                'is_active': True
            }
        )

        if created:
            size_options = [
                ('Small', -8000),
                ('Regular', 0),
                ('Large', 12000),
            ]

            for option_name, price_adj in size_options:
                CustomizationOption.objects.create(
                    customization=size_custom,
                    name=option_name,
                    price_adjustment=Decimal(str(price_adj)),
                    is_available=True
                )

        # Assign to food
        FoodCustomizationAssignment.objects.get_or_create(
            food=food,
            customization=size_custom,
            defaults={'is_required': True}
        )

        # Spice level for Asian foods
        if any(keyword in food.name.lower() for keyword in ['pho', 'bun', 'curry', 'kimchi', 'thai']):
            spice_custom, created = FoodCustomization.objects.get_or_create(
                restaurant=restaurant,
                name='Spice Level',
                defaults={
                    'description': 'Choose spice level',
                    'customization_type': 'SINGLE_CHOICE',
                    'is_required': False,
                    'is_active': True
                }
            )

            if created:
                spice_options = [
                    ('Mild', 0),
                    ('Medium', 0),
                    ('Hot', 0),
                    ('Extra Hot', 5000),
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

    def create_customers_with_timeline(self):
        customer_role = Role.objects.get(name='CUSTOMER')
        base_timestamp = int(time.time()) % 100000

        customers_data = [
            # Loyal customers (registered 6+ months ago)
            ('John Smith', 'john.smith@email.com', 'M', 8),
            ('Maria Garcia', 'maria.garcia@email.com', 'F', 7),
            ('David Chen', 'david.chen@email.com', 'M', 6),
            ('Sarah Johnson', 'sarah.johnson@email.com', 'F', 6),

            # Regular customers (3-6 months)
            ('Michael Brown', 'michael.brown@email.com', 'M', 5),
            ('Lisa Wong', 'lisa.wong@email.com', 'F', 4),
            ('James Miller', 'james.miller@email.com', 'M', 4),
            ('Anna Taylor', 'anna.taylor@email.com', 'F', 3),

            # New customers (0-3 months)
            ('Robert Wilson', 'robert.wilson@email.com', 'M', 2),
            ('Jennifer Lee', 'jennifer.lee@email.com', 'F', 2),
            ('Thomas Anderson', 'thomas.anderson@email.com', 'M', 1),
            ('Emily Davis', 'emily.davis@email.com', 'F', 1),
            ('Daniel Martinez', 'daniel.martinez@email.com', 'M', 0.5),
            ('Jessica Rodriguez', 'jessica.rodriguez@email.com', 'F', 0.3),
            ('Christopher Moore', 'christopher.moore@email.com', 'M', 0.1),
        ]

        customers = []

        for i, (full_name, email, gender, months_ago) in enumerate(customers_data):
            created_at = timezone.now() - timedelta(days=int(months_ago * 30))

            username = f'customer_{base_timestamp + i}'
            phone = f'091{base_timestamp + i:07d}'

            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'full_name': full_name,
                    'email': email,
                    'phone_number': phone,
                    'gender': gender,
                    'role': customer_role,
                    'date_of_birth': datetime(1985 + random.randint(0, 20),
                                            random.randint(1, 12),
                                            random.randint(1, 28)).date(),
                    'created_at': created_at
                }
            )

            if created:
                user.set_password('123456')
                user.save()
                customers.append(user)

                # Create delivery addresses
                self.create_delivery_addresses(user, created_at)
                self.stdout.write(f'Created customer: {full_name}')

        return customers

    def create_delivery_addresses(self, customer, created_at):
        # Home address (always)
        addresses = [
            'Apartment 101, Sunrise Building, District 1, Ho Chi Minh City',
            'Villa 25, Green Valley, District 2, Ho Chi Minh City',
            'Floor 15, Sky Tower, District 3, Ho Chi Minh City',
            'House 88, Peaceful Street, District 7, Ho Chi Minh City',
            'Unit 302, Ocean View, Thu Duc, Ho Chi Minh City',
        ]

        DeliveryInformation.objects.create(
            user=customer,
            address_name='Home',
            full_address=random.choice(addresses),
            phone_number=customer.phone_number,
            is_default=True,
            created_at=created_at + timedelta(days=random.randint(0, 5))
        )

        # Office address (70% chance)
        if random.random() < 0.7:
            office_addresses = [
                'Office 501, Business Center, District 1, Ho Chi Minh City',
                'Floor 12, Corporate Tower, District 3, Ho Chi Minh City',
                'Suite 200, Innovation Hub, District 2, Ho Chi Minh City',
                'Room 1001, Finance Plaza, District 1, Ho Chi Minh City',
            ]

            DeliveryInformation.objects.create(
                user=customer,
                address_name='Office',
                full_address=random.choice(office_addresses),
                phone_number=customer.phone_number,
                is_default=False,
                created_at=created_at + timedelta(days=random.randint(7, 60))
            )

    def create_orders_with_timeline(self, customers, restaurants):
        statuses = {status.name: status for status in OrderStatus.objects.all()}
        orders = []

        # Create orders for last 120 days with realistic patterns
        for days_ago in range(120):
            current_date = timezone.now() - timedelta(days=days_ago)
            weekday = current_date.weekday()  # 0=Monday, 6=Sunday

            # Determine daily order volume
            if weekday < 5:  # Weekdays
                base_daily_orders = random.randint(15, 25)
            elif weekday == 5:  # Saturday
                base_daily_orders = random.randint(20, 35)
            else:  # Sunday
                base_daily_orders = random.randint(18, 30)

            # Business growth factor (more orders in recent weeks)
            growth_factor = 1 + (120 - days_ago) / 240  # Up to 1.5x more recent orders
            daily_orders = int(base_daily_orders * growth_factor)

            # Distribute orders throughout the day
            hourly_distribution = {
                10: 0.05,  # 10am: 5%
                11: 0.12,  # 11am: 12%
                12: 0.25,  # 12pm: 25% (lunch peak)
                13: 0.15,  # 1pm: 15%
                14: 0.05,  # 2pm: 5%
                17: 0.08,  # 5pm: 8%
                18: 0.15,  # 6pm: 15%
                19: 0.20,  # 7pm: 20% (dinner peak)
                20: 0.10,  # 8pm: 10%
                21: 0.05,  # 9pm: 5%
            }

            for hour, percentage in hourly_distribution.items():
                hour_orders = int(daily_orders * percentage)

                for _ in range(hour_orders):
                    # Select customer (older customers order more frequently)
                    available_customers = [c for c in customers if c.created_at <= current_date]
                    if not available_customers:
                        continue

                    # Weight customers by registration age
                    customer_weights = []
                    for customer in available_customers:
                        days_registered = (current_date - customer.created_at).days
                        weight = min(days_registered / 30 + 1, 6)  # Max 6x weight
                        customer_weights.append(weight)

                    customer = random.choices(available_customers, weights=customer_weights)[0]

                    # Select restaurant (only those that existed at the time)
                    available_restaurants = [r for r in restaurants if r.created_at <= current_date]
                    if not available_restaurants:
                        continue

                    # Weight restaurants by operation age
                    restaurant_weights = []
                    for restaurant in available_restaurants:
                        days_operating = (current_date - restaurant.created_at).days
                        weight = min(days_operating / 30 + 1, 5)  # Max 5x weight
                        restaurant_weights.append(weight)

                    restaurant = random.choices(available_restaurants, weights=restaurant_weights)[0]

                    # Create order
                    order = self.create_single_order(customer, restaurant, current_date, hour, days_ago, statuses)
                    if order:
                        orders.append(order)

            if len(orders) % 100 == 0 and len(orders) > 0:
                self.stdout.write(f'Created {len(orders)} orders...')

        self.stdout.write(f'Created {len(orders)} orders with realistic timeline')
        return orders

    def create_single_order(self, customer, restaurant, order_date, hour, days_ago, statuses):
        # Get delivery address
        delivery_info = customer.delivery_addresses.filter(is_default=True).first()
        if not delivery_info:
            return None

        # Generate unique order code
        order_code = f'FS{int(time.time() * 1000) % 1000000:06d}'
        while Order.objects.filter(order_code=order_code).exists():
            order_code = f'FS{int(time.time() * 1000) % 1000000:06d}'

        # Order timestamp
        order_time = order_date.replace(
            hour=hour,
            minute=random.randint(0, 59),
            second=random.randint(0, 59)
        )

        # Choose status based on order age
        if days_ago == 0:  # Today
            status = random.choice([
                statuses['PENDING'], statuses['CONFIRMED'],
                statuses['PREPARING'], statuses['READY']
            ])
        elif days_ago <= 2:  # Recent
            status = random.choices(
                [statuses['DELIVERED'], statuses['CANCELLED']],
                weights=[88, 12]
            )[0]
        else:  # Older
            status = random.choices(
                [statuses['DELIVERED'], statuses['CANCELLED']],
                weights=[92, 8]
            )[0]

        # Create order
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
            note=random.choice([
                '', 'Call before delivery', 'Leave at door',
                'Office delivery', 'No spicy please', 'Extra sauce'
            ]),
            created_at=order_time
        )

        # Create order details
        subtotal = self.create_order_details(order)

        # Update totals
        delivery_fee = Decimal('15000') if subtotal < 100000 else Decimal('0')
        order.subtotal = subtotal
        order.delivery_fee = delivery_fee
        order.total_amount = subtotal + delivery_fee

        # Set timestamps
        if status.name in ['CONFIRMED', 'PREPARING', 'READY', 'DELIVERING', 'DELIVERED']:
            order.confirmed_at = order_time + timedelta(minutes=random.randint(5, 45))

        if status.name == 'DELIVERED':
            order.delivered_at = order_time + timedelta(minutes=random.randint(30, 150))

        order.save()
        return order

    def create_order_details(self, order):
        restaurant_foods = Food.objects.filter(restaurant=order.restaurant, is_available=True)
        if not restaurant_foods.exists():
            return Decimal('0')

        # Number of different items (weighted toward 1-2 items)
        num_items = random.choices([1, 2, 3, 4], weights=[45, 35, 15, 5])[0]
        selected_foods = random.sample(list(restaurant_foods), min(num_items, len(restaurant_foods)))

        total_subtotal = Decimal('0')

        for food in selected_foods:
            quantity = random.choices([1, 2, 3], weights=[75, 20, 5])[0]
            item_price = food.base_price
            customizations_data = []

            # Apply customizations (60% chance)
            if random.random() < 0.6:
                assignments = FoodCustomizationAssignment.objects.filter(food=food)
                for assignment in assignments:
                    if assignment.is_required or random.random() < 0.4:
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

            subtotal = item_price * quantity
            total_subtotal += subtotal

            OrderDetail.objects.create(
                order=order,
                food_name=food.name,
                food_price=item_price,
                quantity=quantity,
                customizations=json.dumps(customizations_data, ensure_ascii=False),
                note=random.choice(['', 'No onions', 'Extra sauce', 'Well done', 'Less salt']),
                subtotal=subtotal
            )

        return total_subtotal

    def create_ratings(self, orders):
        delivered_orders = [o for o in orders if o.status.name == 'DELIVERED' and o.delivered_at]

        # 70% of delivered orders get ratings
        rated_orders = random.sample(delivered_orders, int(len(delivered_orders) * 0.7))

        rating_comments = {
            5: [
                'Outstanding! Best food delivery experience!',
                'Absolutely delicious, will definitely order again!',
                'Perfect quality and fast delivery!',
                'Exceeded expectations, 5 stars!',
                'Amazing taste and great service!'
            ],
            4: [
                'Very good food and service',
                'Tasty and delivered on time',
                'Good quality, satisfied with order',
                'Nice meal, good value for money',
                'Fresh and well-prepared'
            ],
            3: [
                'Average quality, nothing special',
                'Okay taste, reasonable price',
                'Standard food, decent service',
                'Acceptable but could be better'
            ],
            2: [
                'Food was cold when delivered',
                'Below expectations, slow delivery',
                'Not as good as described',
                'Poor quality for the price'
            ],
            1: [
                'Very disappointing experience',
                'Terrible food quality',
                'Will not order again',
                'Poor service and cold food'
            ]
        }

        ratings_created = 0

        for order in rated_orders:
            order_details = order.details.all()

            for detail in order_details:
                # 80% of items get rated
                if random.random() < 0.8:
                    # Rating distribution (skewed toward positive)
                    rating_score = random.choices(
                        [1, 2, 3, 4, 5],
                        weights=[3, 8, 15, 35, 39]
                    )[0]

                    # Select appropriate comment
                    comment = random.choice(rating_comments[rating_score])

                    # 30% have no comment
                    if random.random() < 0.3:
                        comment = ''

                    # Rating created 1-48 hours after delivery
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

        self.stdout.write(f'Created {ratings_created} ratings')

    def print_summary(self):
        self.stdout.write('\n' + '='*60)
        self.stdout.write('FRESH DATA CREATION SUMMARY')
        self.stdout.write('='*60)

        # Basic counts
        self.stdout.write(f'Users: {User.objects.count():,}')
        self.stdout.write(f'Restaurants: {Restaurant.objects.count():,}')
        self.stdout.write(f'Branches: {Branch.objects.count():,}')
        self.stdout.write(f'Food Categories: {FoodCategory.objects.count():,}')
        self.stdout.write(f'Foods: {Food.objects.count():,}')
        self.stdout.write(f'Customizations: {FoodCustomization.objects.count():,}')
        self.stdout.write(f'Delivery Addresses: {DeliveryInformation.objects.count():,}')
        self.stdout.write(f'Orders: {Order.objects.count():,}')
        self.stdout.write(f'Order Details: {OrderDetail.objects.count():,}')
        self.stdout.write(f'Ratings: {FoodRating.objects.count():,}')

        # Recent activity
        now = timezone.now()
        recent_orders = Order.objects.filter(created_at__gte=now - timedelta(days=7)).count()
        recent_customers = User.objects.filter(
            role__name='CUSTOMER',
            created_at__gte=now - timedelta(days=30)
        ).count()

        self.stdout.write(f'\nOrders (last 7 days): {recent_orders:,}')
        self.stdout.write(f'New customers (last 30 days): {recent_customers:,}')

        # Order status breakdown
        self.stdout.write('\nOrder Status Distribution:')
        for status in OrderStatus.objects.all():
            count = Order.objects.filter(status=status).count()
            percentage = (count / Order.objects.count() * 100) if Order.objects.count() > 0 else 0
            self.stdout.write(f'  {status.get_name_display()}: {count:,} ({percentage:.1f}%)')

        # Revenue calculation
        delivered_orders = Order.objects.filter(status__name='DELIVERED')
        total_revenue = sum(order.total_amount for order in delivered_orders)
        avg_order_value = total_revenue / len(delivered_orders) if delivered_orders else 0

        self.stdout.write(f'\nTotal Revenue: {total_revenue:,.0f} VND')
        self.stdout.write(f'Average Order Value: {avg_order_value:,.0f} VND')

        # Top restaurants by orders
        from django.db.models import Count
        top_restaurants = Restaurant.objects.annotate(
            order_count=Count('orders')
        ).order_by('-order_count')[:5]

        self.stdout.write('\nTop 5 Restaurants by Orders:')
        for i, restaurant in enumerate(top_restaurants, 1):
            self.stdout.write(f'  {i}. {restaurant.name}: {restaurant.order_count} orders')

        self.stdout.write('='*60)