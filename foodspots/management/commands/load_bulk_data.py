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
    help = 'Load bulk data for testing and analytics'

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
            default=30,
            help='Number of restaurants to create (default: 30)',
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

        # Use current timestamp for unique identifiers
        self.base_timestamp = int(time.time()) % 1000000

        self.stdout.write(f'Starting bulk data creation: {self.num_customers} customers, {self.num_restaurants} restaurants, {self.num_days} days history...')

        # Create basic data
        self.create_basic_data()

        # Create restaurants
        restaurants = self.create_bulk_restaurants()

        # Create customers
        customers = self.create_bulk_customers()

        # Create orders
        orders = self.create_bulk_orders(customers, restaurants)

        # Create ratings
        self.create_bulk_ratings(orders)

        self.print_final_statistics()
        self.stdout.write(self.style.SUCCESS('Successfully created bulk data!'))

    def clear_data(self):
        self.stdout.write('Clearing existing data...')
        models_to_clear = [
            FoodRating, CustomerChoiceFoodCustomization, OrderDetail, Order,
            SubCartItem, SubCart, Cart, DeliveryInformation, BranchFood,
            FoodCustomizationAssignment, CustomizationOption, FoodCustomization,
            Food, Branch, Restaurant
        ]

        for model in models_to_clear:
            count = model.objects.count()
            if count > 0:
                model.objects.all().delete()

        # Clear users except superuser
        user_count = User.objects.filter(is_superuser=False).count()
        if user_count > 0:
            User.objects.filter(is_superuser=False).delete()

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
            ('Fast Food', 'Quick service restaurants'),
            ('Asian Cuisine', 'Various Asian dishes'),
            ('International', 'International cuisine'),
            ('Beverages', 'Drinks and beverages'),
            ('Desserts', 'Sweet treats and desserts'),
            ('Healthy Food', 'Nutritious and healthy options'),
            ('Street Food', 'Local street food'),
            ('Seafood', 'Fresh seafood dishes'),
            ('BBQ', 'Barbecue and grilled items'),
        ]

        for name, desc in categories:
            FoodCategory.objects.get_or_create(
                name=name,
                defaults={'description': desc, 'is_active': True}
            )

        self.stdout.write('Created basic data')

    def create_bulk_restaurants(self):
        owner_role = Role.objects.get(name='RESTAURANT_OWNER')

        # Restaurant name templates by category
        restaurant_types = [
            ('Vietnamese Food', ['Pho House {}', 'Banh Mi {}', 'Com Tam {}', 'Bun Bo Hue {}', 'Vietnamese Kitchen {}']),
            ('Fast Food', ['Burger King {}', 'Pizza Express {}', 'Chicken World {}', 'Quick Bite {}', 'Fast Food {}']),
            ('Asian Cuisine', ['Sushi Bar {}', 'Korean BBQ {}', 'Thai Garden {}', 'Chinese Palace {}', 'Asian Fusion {}']),
            ('International', ['Italian Corner {}', 'French Bistro {}', 'Mexican Cantina {}', 'American Diner {}', 'European Cafe {}']),
            ('Healthy Food', ['Green Bowl {}', 'Healthy Choice {}', 'Fresh Salad {}', 'Organic Kitchen {}', 'Wellness Cafe {}']),
            ('Street Food', ['Street Corner {}', 'Night Market {}', 'Food Cart {}', 'Local Eats {}', 'Traditional Stall {}']),
            ('Seafood', ['Ocean Fresh {}', 'Seafood Palace {}', 'Fish Market {}', 'Coastal Kitchen {}', 'Marine Delights {}']),
            ('BBQ', ['Grill Master {}', 'BBQ Station {}', 'Smokehouse {}', 'Fire Pit {}', 'Barbecue Central {}']),
        ]

        restaurants = []
        restaurant_count = 0

        districts = ['District 1', 'District 2', 'District 3', 'District 7', 'Binh Thanh', 'Tan Binh']

        for category_name, name_templates in restaurant_types:
            # Number of restaurants per category
            restaurants_per_category = self.num_restaurants // len(restaurant_types)
            if category_name in ['Vietnamese Food', 'Fast Food']:  # Popular categories get more
                restaurants_per_category = int(restaurants_per_category * 1.3)

            for i in range(restaurants_per_category):
                if restaurant_count >= self.num_restaurants:
                    break

                # Generate restaurant name
                template = random.choice(name_templates)
                restaurant_name = template.format(random.choice([
                    'Central', 'Express', 'Deluxe', 'Premium', 'Classic',
                    'Modern', 'Traditional', 'Golden', 'Royal', 'Special'
                ]))

                # Creation time (distributed over 2 years)
                created_at = timezone.now() - timedelta(days=random.randint(1, 730))

                # Create owner
                username = f'owner_{self.base_timestamp}_{restaurant_count:04d}'
                phone = f'091{self.base_timestamp + restaurant_count:07d}'

                user, created = User.objects.get_or_create(
                    username=username,
                    defaults={
                        'full_name': f'Owner of {restaurant_name}',
                        'email': f'{username}@restaurant.com',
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
                        'name': restaurant_name,
                        'description': f'{restaurant_name} - High quality {category_name.lower()} with excellent service',
                        'phone_number': phone,
                        'email': user.email,
                        'is_active': random.choice([True, True, True, False]),  # 75% active
                        'created_at': created_at
                    }
                )

                # Create branch
                Branch.objects.get_or_create(
                    restaurant=restaurant,
                    name='Main Branch',
                    defaults={
                        'address': f'{100 + restaurant_count} Street {restaurant_count % 20 + 1}, {random.choice(districts)}, Ho Chi Minh City',
                        'phone_number': phone,
                        'is_open': True,
                        'opening_time': '08:00',
                        'closing_time': '22:00',
                        'created_at': created_at
                    }
                )

                # Create foods for this restaurant
                self.create_foods_for_restaurant(restaurant, category_name, created_at)

                restaurants.append(restaurant)
                restaurant_count += 1

                if restaurant_count % 10 == 0:
                    self.stdout.write(f'Created {restaurant_count}/{self.num_restaurants} restaurants')

        self.stdout.write(f'Created {len(restaurants)} restaurants')
        return restaurants

    def create_foods_for_restaurant(self, restaurant, category_name, created_at):
        category = FoodCategory.objects.get(name=category_name)

        # Food templates by category
        food_templates = {
            'Vietnamese Food': [
                ('Pho Bo', 45000, 'Beef noodle soup with aromatic broth', 15),
                ('Banh Mi', 18000, 'Vietnamese sandwich with fresh ingredients', 5),
                ('Com Tam', 38000, 'Broken rice with grilled pork', 20),
                ('Bun Bo Hue', 48000, 'Spicy beef noodle soup from Hue', 18),
                ('Goi Cuon', 35000, 'Fresh spring rolls with shrimp', 8),
                ('Che Ba Mau', 25000, 'Three-color dessert', 10),
            ],
            'Fast Food': [
                ('Beef Burger', 65000, 'Classic beef burger with fries', 12),
                ('Chicken Wings', 75000, '6 pieces of buffalo wings', 15),
                ('Pizza Margherita', 120000, 'Classic Italian pizza', 18),
                ('French Fries', 28000, 'Crispy golden fries', 8),
                ('Chicken Sandwich', 55000, 'Grilled chicken sandwich', 10),
                ('Onion Rings', 32000, 'Crispy beer-battered onion rings', 8),
            ],
            'Asian Cuisine': [
                ('Sushi Combo', 220000, 'Assorted sushi 12 pieces', 20),
                ('Korean BBQ', 165000, 'Bulgogi set with banchan', 25),
                ('Pad Thai', 68000, 'Thai stir-fried noodles', 12),
                ('Ramen', 85000, 'Japanese noodle soup', 15),
                ('Dim Sum', 45000, 'Steamed dumplings 4 pieces', 15),
                ('Green Curry', 85000, 'Thai green curry with chicken', 18),
            ],
            'International': [
                ('Pasta Carbonara', 95000, 'Creamy pasta with bacon', 15),
                ('Fish and Chips', 88000, 'Beer-battered fish with fries', 18),
                ('Steak', 180000, 'Grilled beef steak with vegetables', 25),
                ('Caesar Salad', 68000, 'Fresh romaine with Caesar dressing', 8),
                ('Risotto', 105000, 'Creamy Italian rice dish', 20),
                ('Tacos', 75000, '3 pieces Mexican tacos', 12),
            ],
            'Healthy Food': [
                ('Quinoa Bowl', 85000, 'Nutritious quinoa with vegetables', 12),
                ('Avocado Toast', 48000, 'Whole grain toast with avocado', 8),
                ('Greek Salad', 65000, 'Fresh salad with feta cheese', 10),
                ('Smoothie Bowl', 55000, 'Acai smoothie with fruits', 8),
                ('Grilled Salmon', 145000, 'Healthy grilled salmon fillet', 20),
                ('Vegetable Wrap', 42000, 'Fresh vegetable wrap', 8),
            ],
            'Street Food': [
                ('Banh Xeo', 35000, 'Vietnamese crispy pancake', 15),
                ('Banh Trang Nuong', 15000, 'Grilled rice paper with toppings', 8),
                ('Che', 20000, 'Vietnamese sweet soup', 5),
                ('Nem Nuong', 45000, 'Grilled pork skewers', 18),
                ('Bot Chien', 25000, 'Fried rice flour cake', 12),
                ('Banh Can', 30000, 'Mini rice pancakes', 15),
            ],
            'Seafood': [
                ('Grilled Fish', 125000, 'Fresh fish grilled with herbs', 25),
                ('Shrimp Curry', 95000, 'Spicy shrimp curry', 20),
                ('Crab Fried Rice', 85000, 'Fried rice with fresh crab meat', 15),
                ('Fish Soup', 65000, 'Clear fish soup with vegetables', 18),
                ('Steamed Clams', 75000, 'Fresh clams steamed with lemongrass', 15),
                ('Squid Salad', 68000, 'Spicy squid salad', 12),
            ],
            'BBQ': [
                ('BBQ Ribs', 145000, 'Slow-cooked pork ribs', 30),
                ('Grilled Chicken', 85000, 'Herb-marinated grilled chicken', 25),
                ('BBQ Beef', 125000, 'Charcoal-grilled beef', 20),
                ('Sausage Platter', 95000, 'Mixed grilled sausages', 18),
                ('BBQ Combo', 165000, 'Mixed BBQ platter for 2', 35),
                ('Grilled Vegetables', 45000, 'Seasonal grilled vegetables', 15),
            ],
        }

        # Default foods if category not found
        default_foods = [
            ('House Special', 75000, 'Chef signature dish', 20),
            ('Daily Combo', 55000, 'Daily special combo', 15),
            ('Fresh Salad', 45000, 'Mixed green salad', 8),
        ]

        # Select foods for this restaurant
        foods = food_templates.get(category_name, default_foods)
        num_foods = random.randint(5, 8)
        selected_foods = random.sample(foods, min(num_foods, len(foods)))

        for food_name, base_price, description, prep_time in selected_foods:
            # Add some price variation
            price_factor = random.uniform(0.85, 1.15)
            final_price = int(base_price * price_factor / 1000) * 1000

            food_created_at = created_at + timedelta(days=random.randint(1, 60))

            food, created = Food.objects.get_or_create(
                restaurant=restaurant,
                name=food_name,
                defaults={
                    'category': category,
                    'description': description,
                    'base_price': Decimal(str(final_price)),
                    'preparation_time': prep_time,
                    'is_available': random.choice([True, True, True, False]),  # 75% available
                    'created_at': food_created_at
                }
            )

            if created:
                self.create_basic_customizations(food)

        # Add common beverages
        beverage_category, created = FoodCategory.objects.get_or_create(
            name='Beverages',
            defaults={'description': 'Drinks and beverages', 'is_active': True}
        )

        common_drinks = [
            ('Soft Drink', 15000, 'Coca Cola, Pepsi, Sprite', 2),
            ('Iced Tea', 8000, 'Complimentary iced tea', 2),
            ('Fresh Juice', 25000, 'Freshly squeezed juice', 5),
            ('Coffee', 20000, 'Vietnamese drip coffee', 5),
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

    def create_basic_customizations(self, food):
        restaurant = food.restaurant

        # Size customization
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

        FoodCustomizationAssignment.objects.get_or_create(
            food=food,
            customization=size_custom,
            defaults={'is_required': True}
        )

    def create_bulk_customers(self):
        customer_role = Role.objects.get(name='CUSTOMER')

        # Name components
        first_names = ['John', 'Jane', 'Michael', 'Sarah', 'David', 'Lisa', 'James', 'Maria',
                      'Robert', 'Jennifer', 'William', 'Linda', 'Richard', 'Patricia', 'Thomas']
        last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller',
                     'Davis', 'Rodriguez', 'Martinez', 'Hernandez', 'Lopez', 'Gonzalez', 'Wilson']

        customers = []
        domains = ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'company.com']

        for i in range(self.num_customers):
            # Generate customer data
            first_name = random.choice(first_names)
            last_name = random.choice(last_names)
            full_name = f'{first_name} {last_name}'
            username = f'customer_{self.base_timestamp}_{i:05d}'
            phone = f'092{self.base_timestamp + i:07d}'

            # Registration time (distributed over 2 years)
            created_at = timezone.now() - timedelta(days=random.randint(1, 730))

            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'full_name': full_name,
                    'email': f'{username}@{random.choice(domains)}',
                    'phone_number': phone,
                    'gender': random.choice(['M', 'F']),
                    'role': customer_role,
                    'date_of_birth': datetime(1980 + random.randint(0, 25),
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

                if len(customers) % 50 == 0:
                    self.stdout.write(f'Created {len(customers)}/{self.num_customers} customers')

        self.stdout.write(f'Created {len(customers)} customers')
        return customers

    def create_delivery_addresses(self, customer, created_at):
        # Home address
        districts = ['District 1', 'District 2', 'District 3', 'District 7', 'Binh Thanh', 'Tan Binh']
        streets = ['Main Street', 'Center Road', 'Park Avenue', 'Garden Street', 'Hill Road']

        home_address = f'{random.randint(1, 999)} {random.choice(streets)}, {random.choice(districts)}, Ho Chi Minh City'

        DeliveryInformation.objects.create(
            user=customer,
            address_name='Home',
            full_address=home_address,
            phone_number=customer.phone_number,
            is_default=True,
            created_at=created_at + timedelta(days=random.randint(0, 7))
        )

        # Office address (60% chance)
        if random.random() < 0.6:
            office_address = f'Floor {random.randint(1, 20)}, Building {random.choice(["A", "B", "C"])}, {random.choice(districts)}, Ho Chi Minh City'

            DeliveryInformation.objects.create(
                user=customer,
                address_name='Office',
                full_address=office_address,
                phone_number=customer.phone_number,
                is_default=False,
                created_at=created_at + timedelta(days=random.randint(7, 90))
            )

    def create_bulk_orders(self, customers, restaurants):
        statuses = {status.name: status for status in OrderStatus.objects.all()}
        orders = []

        for days_ago in range(self.num_days):
            current_date = timezone.now() - timedelta(days=days_ago)
            weekday = current_date.weekday()

            # Order volume by day of week
            if weekday < 5:  # Weekdays
                base_orders = random.randint(25, 45)
            elif weekday == 5:  # Saturday
                base_orders = random.randint(35, 55)
            else:  # Sunday
                base_orders = random.randint(30, 50)

            # Growth factor (more orders recently)
            growth_factor = 1 + (self.num_days - days_ago) / (self.num_days * 2)
            daily_orders = int(base_orders * growth_factor)

            # Hourly distribution
            hour_patterns = {
                11: 0.12, 12: 0.22, 13: 0.16,  # Lunch
                18: 0.14, 19: 0.20, 20: 0.12, 21: 0.04  # Dinner
            }

            for hour, percentage in hour_patterns.items():
                hour_orders = int(daily_orders * percentage)

                for _ in range(hour_orders):
                    # Select customer (older customers order more)
                    available_customers = [c for c in customers if c.created_at <= current_date]
                    if not available_customers:
                        continue

                    customer_weights = []
                    for customer in available_customers:
                        days_registered = (current_date - customer.created_at).days
                        weight = min(days_registered / 30 + 1, 6)
                        customer_weights.append(weight)

                    customer = random.choices(available_customers, weights=customer_weights)[0]

                    # Select restaurant (older restaurants get more orders)
                    available_restaurants = [r for r in restaurants if r.created_at <= current_date and r.is_active]
                    if not available_restaurants:
                        continue

                    restaurant_weights = []
                    for restaurant in available_restaurants:
                        days_operating = (current_date - restaurant.created_at).days
                        weight = min(days_operating / 30 + 1, 5)
                        restaurant_weights.append(weight)

                    restaurant = random.choices(available_restaurants, weights=restaurant_weights)[0]

                    # Create order
                    order = self.create_order(customer, restaurant, current_date, hour, days_ago, statuses)
                    if order:
                        orders.append(order)

            if len(orders) % 500 == 0 and len(orders) > 0:
                self.stdout.write(f'Created {len(orders)} orders...')

        self.stdout.write(f'Created {len(orders)} orders')
        return orders

    def create_order(self, customer, restaurant, order_date, hour, days_ago, statuses):
        # Get delivery address
        delivery_info = customer.delivery_addresses.filter(is_default=True).first()
        if not delivery_info:
            return None

        # Generate order code
        order_code = f'FS{int(time.time() * 1000) % 1000000:06d}'
        while Order.objects.filter(order_code=order_code).exists():
            order_code = f'FS{int(time.time() * 1000) % 1000000:06d}'

        # Order time
        order_time = order_date.replace(
            hour=hour,
            minute=random.randint(0, 59),
            second=random.randint(0, 59)
        )

        # Status based on age
        if days_ago == 0:  # Today
            status = random.choice([
                statuses['PENDING'], statuses['CONFIRMED'],
                statuses['PREPARING'], statuses['READY']
            ])
        elif days_ago <= 2:  # Recent
            status = random.choices(
                [statuses['DELIVERED'], statuses['CANCELLED']],
                weights=[87, 13]
            )[0]
        else:  # Older
            status = random.choices(
                [statuses['DELIVERED'], statuses['CANCELLED']],
                weights=[91, 9]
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
            order.delivered_at = order_time + timedelta(minutes=random.randint(30, 120))

        order.save()
        return order

    def create_order_details(self, order):
        restaurant_foods = Food.objects.filter(restaurant=order.restaurant, is_available=True)
        if not restaurant_foods.exists():
            return Decimal('0')

        # Number of items
        num_items = random.choices([1, 2, 3, 4], weights=[50, 30, 15, 5])[0]
        selected_foods = random.sample(list(restaurant_foods), min(num_items, len(restaurant_foods)))

        total_subtotal = Decimal('0')

        for food in selected_foods:
            quantity = random.choices([1, 2, 3], weights=[75, 20, 5])[0]
            item_price = food.base_price

            # Apply customizations (50% chance)
            customizations_data = []
            if random.random() < 0.5:
                assignments = FoodCustomizationAssignment.objects.filter(food=food)
                for assignment in assignments:
                    if assignment.is_required or random.random() < 0.3:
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

    def create_bulk_ratings(self, orders):
        delivered_orders = [o for o in orders if o.status.name == 'DELIVERED' and o.delivered_at]

        # 65% of delivered orders get ratings
        rated_orders = random.sample(delivered_orders, int(len(delivered_orders) * 0.65))

        rating_comments = {
            5: ['Excellent!', 'Amazing food!', 'Perfect!', '5 stars!'],
            4: ['Very good', 'Tasty', 'Good quality', 'Satisfied'],
            3: ['Average', 'Okay', 'Not bad', 'Decent'],
            2: ['Below average', 'Could be better', 'Disappointing'],
            1: ['Poor quality', 'Not satisfied', 'Terrible']
        }

        ratings_created = 0

        for order in rated_orders:
            order_details = order.details.all()

            for detail in order_details:
                if random.random() < 0.75:  # 75% of items get rated
                    rating_score = random.choices([1, 2, 3, 4, 5], weights=[3, 7, 15, 35, 40])[0]
                    comment = random.choice(rating_comments[rating_score]) if random.random() < 0.6 else ''

                    rating_time = order.delivered_at + timedelta(hours=random.randint(1, 48))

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

    def print_final_statistics(self):
        self.stdout.write('\n' + '='*60)
        self.stdout.write('BULK DATA CREATION SUMMARY')
        self.stdout.write('='*60)

        # Basic counts
        self.stdout.write(f'Users: {User.objects.count():,}')
        self.stdout.write(f'Restaurants: {Restaurant.objects.count():,}')
        self.stdout.write(f'Foods: {Food.objects.count():,}')
        self.stdout.write(f'Orders: {Order.objects.count():,}')
        self.stdout.write(f'Order Details: {OrderDetail.objects.count():,}')
        self.stdout.write(f'Ratings: {FoodRating.objects.count():,}')

        # Revenue
        delivered_orders = Order.objects.filter(status__name='DELIVERED')
        total_revenue = sum(order.total_amount for order in delivered_orders)
        avg_order_value = total_revenue / len(delivered_orders) if delivered_orders else 0

        self.stdout.write(f'\nTotal Revenue: {total_revenue:,.0f} VND')
        self.stdout.write(f'Average Order Value: {avg_order_value:,.0f} VND')

        # Recent activity
        now = timezone.now()
        recent_orders = Order.objects.filter(created_at__gte=now - timedelta(days=7)).count()
        self.stdout.write(f'Orders (last 7 days): {recent_orders:,}')

        self.stdout.write('='*60)