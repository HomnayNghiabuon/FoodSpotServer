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
    help = 'Load simple realistic data with time distribution'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before loading new data',
        )

    def handle(self, *args, **options):
        if options['clear']:
            self.clear_data()

        self.stdout.write('Starting to create realistic data with time distribution...')

        # Create basic data
        self.create_basic_data()

        # Create restaurants with timeline
        restaurants = self.create_restaurants_with_timeline()

        # Create diverse foods
        self.create_diverse_foods(restaurants)

        # Create customers with timeline
        customers = self.create_customers_with_timeline()

        # Create realistic orders
        orders = self.create_realistic_orders(customers, restaurants)

        # Create realistic ratings
        self.create_realistic_ratings(orders)

        self.print_statistics()
        self.stdout.write(
            self.style.SUCCESS('Successfully created realistic data!')
        )

    def clear_data(self):
        self.stdout.write('Clearing old data...')
        models_to_clear = [
            FoodRating, CustomerChoiceFoodCustomization, OrderDetail, Order,
            SubCartItem, SubCart, Cart, DeliveryInformation, BranchFood,
            FoodCustomizationAssignment, CustomizationOption, FoodCustomization,
            Food, Branch, Restaurant
        ]

        for model in models_to_clear:
            model.objects.all().delete()

        # Delete users except superuser
        User.objects.filter(is_superuser=False).delete()

    def create_basic_data(self):
        """Create basic required data"""
        roles_data = [
            ('CUSTOMER', 'Customer'),
            ('RESTAURANT_OWNER', 'Restaurant Owner'),
            ('ADMIN', 'Administrator'),
        ]

        for role_name, description in roles_data:
            Role.objects.get_or_create(
                name=role_name,
                defaults={'description': description}
            )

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

        for status_name, description in statuses:
            OrderStatus.objects.get_or_create(
                name=status_name,
                defaults={'description': description}
            )

        # Create categories
        categories_data = [
            ('Com', 'Rice dishes'),
            ('Pho', 'Vietnamese noodle soup'),
            ('Bun', 'Vermicelli dishes'),
            ('Banh mi', 'Vietnamese sandwich'),
            ('Mi', 'Noodle dishes'),
            ('Goi/Nom', 'Salads and fresh rolls'),
            ('Lau', 'Hot pot dishes'),
            ('Nuong/Quay', 'Grilled and roasted dishes'),
            ('Do uong', 'Beverages'),
            ('Trang mieng', 'Desserts'),
            ('Mon chay', 'Vegetarian dishes'),
            ('Fast Food', 'Fast food'),
            ('Dimsum', 'Dim sum'),
            ('Hotpot', 'Hot pot variations'),
        ]

        for name, description in categories_data:
            FoodCategory.objects.get_or_create(
                name=name,
                defaults={'description': description, 'is_active': True}
            )

    def create_restaurants_with_timeline(self):
        """Create restaurants with different timelines"""
        restaurant_owner_role = Role.objects.get(name='RESTAURANT_OWNER')

        restaurants_data = [
            # Old restaurants (6-12 months)
            {
                'name': 'Pho Ha Noi Traditional',
                'description': 'Traditional Hanoi pho with rich broth',
                'created_months_ago': 12,
                'phone': '0241234567',
                'email': 'phohanoi@gmail.com',
                'owner_username': 'phohanoi_owner',
                'owner_name': 'Nguyen Van Pho'
            },
            {
                'name': 'Com Tam Saigon Classic',
                'description': 'Authentic Saigon broken rice',
                'created_months_ago': 10,
                'phone': '0281234567',
                'email': 'comtamsaigon@gmail.com',
                'owner_username': 'comtam_owner',
                'owner_name': 'Tran Thi Com'
            },
            {
                'name': 'Bun Bo Hue Authentic',
                'description': 'Spicy Hue beef noodle soup',
                'created_months_ago': 8,
                'phone': '0234567890',
                'email': 'bunbohue@gmail.com',
                'owner_username': 'bunbohue_owner',
                'owner_name': 'Le Van Bun'
            },
            # Medium age restaurants (3-6 months)
            {
                'name': 'Banh Mi 37 Nguyen Trai',
                'description': 'Famous Vietnamese sandwich since 1958',
                'created_months_ago': 6,
                'phone': '0287654321',
                'email': 'banhmi37@gmail.com',
                'owner_username': 'banhmi_owner',
                'owner_name': 'Huynh Thi Banh'
            },
            {
                'name': 'Thai Tom Yum Hotpot',
                'description': 'Spicy Thai style hotpot',
                'created_months_ago': 5,
                'phone': '0276543210',
                'email': 'lauthai@gmail.com',
                'owner_username': 'lauthai_owner',
                'owner_name': 'Ngo Van Lau'
            },
            {
                'name': 'Dimsum Hongkong Style',
                'description': 'Authentic Hongkong dim sum',
                'created_months_ago': 4,
                'phone': '0266543210',
                'email': 'dimsum@gmail.com',
                'owner_username': 'dimsum_owner',
                'owner_name': 'Ly Thi Dimsum'
            },
            # New restaurants (0-3 months)
            {
                'name': 'Pizza Italia Authentic',
                'description': 'Authentic Italian pizza with wood fire oven',
                'created_months_ago': 3,
                'phone': '0255543210',
                'email': 'pizza@gmail.com',
                'owner_username': 'pizza_owner',
                'owner_name': 'Mario Giuseppe'
            },
            {
                'name': 'Sushi Edo Premium',
                'description': 'Premium Japanese sushi with fresh fish',
                'created_months_ago': 2,
                'phone': '0244543210',
                'email': 'sushi@gmail.com',
                'owner_username': 'sushi_owner',
                'owner_name': 'Tanaka Hiroshi'
            },
            {
                'name': 'Korean BBQ Seoul',
                'description': 'Korean BBQ with homemade kimchi',
                'created_months_ago': 1,
                'phone': '0233543210',
                'email': 'korean@gmail.com',
                'owner_username': 'korean_owner',
                'owner_name': 'Park Min Jun'
            },
            {
                'name': 'Healthy Salad Bar',
                'description': 'Fresh salads with organic ingredients',
                'created_months_ago': 0.5,  # 2 weeks ago
                'phone': '0222543210',
                'email': 'salad@gmail.com',
                'owner_username': 'salad_owner',
                'owner_name': 'Emma Wilson'
            }
        ]

        restaurants = []
        for data in restaurants_data:
            # Calculate creation time
            created_at = timezone.now() - timedelta(days=int(data['created_months_ago'] * 30))

            # Create owner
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

            # Create restaurant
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

            # Create branch
            branch, created = Branch.objects.get_or_create(
                restaurant=restaurant,
                name='Main Branch',
                defaults={
                    'address': f'123 {restaurant.name[:10]} Street, District {random.randint(1,12)}, Ho Chi Minh City',
                    'phone_number': data['phone'],
                    'is_open': True,
                    'opening_time': '08:00',
                    'closing_time': '22:00',
                    'created_at': created_at
                }
            )

            restaurants.append(restaurant)
            if created:
                self.stdout.write(f'Created restaurant: {data["name"]} ({data["created_months_ago"]} months ago)')

        return restaurants

    def create_diverse_foods(self, restaurants):
        """Create diverse foods for each restaurant"""
        categories = {cat.name: cat for cat in FoodCategory.objects.all()}

        foods_by_restaurant = {
            'Pho Ha Noi Traditional': {
                'category': 'Pho',
                'foods': [
                    ('Pho Bo Tai', 45000, 'Beef pho with rare beef', 15),
                    ('Pho Bo Chin', 45000, 'Beef pho with well-done beef', 15),
                    ('Pho Ga', 40000, 'Traditional chicken pho', 12),
                    ('Pho Dac Biet', 55000, 'Special pho with mixed beef', 15),
                    ('Pho Cuon', 35000, 'Fresh pho rolls with beef', 10),
                ]
            },
            'Com Tam Saigon Classic': {
                'category': 'Com',
                'foods': [
                    ('Com Tam Suon Nuong', 35000, 'Broken rice with grilled pork chop', 20),
                    ('Com Tam Bi Cha', 30000, 'Broken rice with pork skin and egg cake', 15),
                    ('Com Tam Ga Nuong', 38000, 'Broken rice with grilled chicken', 25),
                    ('Com Tam Dac Biet', 45000, 'Special broken rice combo', 25),
                ]
            },
            'Bun Bo Hue Authentic': {
                'category': 'Bun',
                'foods': [
                    ('Bun Bo Hue Dac Biet', 48000, 'Special Hue beef noodle soup', 15),
                    ('Bun Bo Hue Cha Cua', 45000, 'Hue noodle soup with crab cake', 15),
                    ('Bun Bo Hue Vegetarian', 40000, 'Vegetarian Hue noodle soup', 15),
                ]
            },
            'Banh Mi 37 Nguyen Trai': {
                'category': 'Banh mi',
                'foods': [
                    ('Banh Mi Thit Nuong', 15000, 'Vietnamese sandwich with grilled pork', 5),
                    ('Banh Mi Pate', 12000, 'Classic Vietnamese sandwich with pate', 3),
                    ('Banh Mi Dac Biet', 25000, 'Special Vietnamese sandwich', 8),
                    ('Banh Mi Xiu Mai', 18000, 'Vietnamese sandwich with meatballs', 7),
                ]
            },
            'Thai Tom Yum Hotpot': {
                'category': 'Lau',
                'foods': [
                    ('Lau Tom Yum Tom', 180000, 'Thai Tom Yum hotpot with shrimp', 25),
                    ('Lau Thai Hai San', 220000, 'Thai seafood hotpot', 30),
                    ('Lau Thai Ga', 160000, 'Thai chicken hotpot', 25),
                ]
            },
            'Dimsum Hongkong Style': {
                'category': 'Dimsum',
                'foods': [
                    ('Ha Cao Tom', 45000, 'Shrimp dumplings', 15),
                    ('Siu Mai', 40000, 'Pork and shrimp dumplings', 15),
                    ('Banh Bao Char Siu', 35000, 'BBQ pork buns', 20),
                    ('Chan Ga Dim Sum', 38000, 'Braised chicken feet', 25),
                ]
            },
            'Pizza Italia Authentic': {
                'category': 'Fast Food',
                'foods': [
                    ('Pizza Margherita', 120000, 'Classic pizza with tomato and mozzarella', 20),
                    ('Pizza Pepperoni', 140000, 'Pizza with pepperoni and cheese', 20),
                    ('Pizza 4 Season', 160000, 'Four seasons pizza with various toppings', 25),
                    ('Pasta Carbonara', 90000, 'Italian pasta with cream sauce', 15),
                ]
            },
            'Sushi Edo Premium': {
                'category': 'Nuong/Quay',
                'foods': [
                    ('Sashimi Set A', 280000, 'Fresh salmon and tuna sashimi set', 15),
                    ('Sushi Combo', 220000, 'Mixed sushi combo', 20),
                    ('Chirashi Bowl', 180000, 'Japanese sashimi rice bowl', 15),
                    ('Maki California', 120000, 'California roll', 10),
                ]
            },
            'Korean BBQ Seoul': {
                'category': 'Nuong/Quay',
                'foods': [
                    ('Bulgogi Set', 160000, 'Korean beef BBQ set', 25),
                    ('Galbi BBQ', 180000, 'Korean beef ribs BBQ', 30),
                    ('Kimchi Jjigae', 80000, 'Spicy kimchi stew', 15),
                    ('Bibimbap', 70000, 'Korean mixed rice', 12),
                ]
            },
            'Healthy Salad Bar': {
                'category': 'Goi/Nom',
                'foods': [
                    ('Caesar Salad', 65000, 'Caesar salad with grilled chicken', 8),
                    ('Greek Salad', 60000, 'Greek salad with feta cheese', 8),
                    ('Quinoa Bowl', 75000, 'Quinoa bowl with vegetables', 10),
                    ('Smoothie Bowl', 55000, 'Acai smoothie bowl', 5),
                ]
            }
        }

        # Create foods
        for restaurant in restaurants:
            if restaurant.name in foods_by_restaurant:
                restaurant_data = foods_by_restaurant[restaurant.name]
                category = categories[restaurant_data['category']]

                for name, price, desc, prep_time in restaurant_data['foods']:
                    # Food creation time after restaurant opening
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
                        # Create common customizations
                        self.create_food_customizations(food)
                        self.stdout.write(f'Created food: {name}')

            # Add common drinks
            self.add_common_drinks(restaurant, categories['Do uong'])

    def create_food_customizations(self, food):
        """Create customizations for food"""
        restaurant = food.restaurant

        # Size options (common)
        size_customization, created = FoodCustomization.objects.get_or_create(
            restaurant=restaurant,
            name='Size',
            defaults={
                'description': 'Choose food size',
                'customization_type': 'SINGLE_CHOICE',
                'is_required': True,
                'is_active': True
            }
        )

        if created:
            size_options = [
                ('Small (S)', -5000),
                ('Medium (M)', 0),
                ('Large (L)', 10000),
            ]

            for option_name, price_adj in size_options:
                CustomizationOption.objects.create(
                    customization=size_customization,
                    name=option_name,
                    price_adjustment=Decimal(str(price_adj)),
                    is_available=True
                )

        # Assign customization to food
        FoodCustomizationAssignment.objects.get_or_create(
            food=food,
            customization=size_customization,
            defaults={'is_required': True}
        )

        # Add other customizations based on food type
        if 'Pho' in food.name or 'Bun' in food.name:
            self.create_spice_customization(food, restaurant)
        elif 'Pizza' in food.name:
            self.create_topping_customization(food, restaurant)

    def create_spice_customization(self, food, restaurant):
        """Create spice level customization"""
        spice_customization, created = FoodCustomization.objects.get_or_create(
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
                ('No spice', 0),
                ('Mild', 0),
                ('Medium', 0),
                ('Hot', 0),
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
        """Create topping customization for pizza"""
        topping_customization, created = FoodCustomization.objects.get_or_create(
            restaurant=restaurant,
            name='Extra Toppings',
            defaults={
                'description': 'Add extra toppings',
                'customization_type': 'MULTIPLE_CHOICE',
                'is_required': False,
                'is_active': True
            }
        )

        if created:
            topping_options = [
                ('Extra cheese', 15000),
                ('Extra pepperoni', 20000),
                ('Mushrooms', 10000),
                ('Bell peppers', 8000),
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
        """Add common drinks to restaurant"""
        common_drinks = [
            ('Black Coffee', 15000, 'Traditional Vietnamese drip coffee', 5),
            ('Iced Tea', 0, 'Free iced tea', 2),
            ('Fresh Orange Juice', 25000, 'Freshly squeezed orange juice', 3),
            ('Coca Cola', 12000, 'Carbonated soft drink', 1),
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
        """Create customers with different registration times"""
        customer_role = Role.objects.get(name='CUSTOMER')

        customers_data = [
            # Old customers (6+ months)
            ('nguyenvana', 'Nguyen Van A', 'nguyenvana@gmail.com', '0901111111', 'M', 8),
            ('tranthib', 'Tran Thi B', 'tranthib@gmail.com', '0902222222', 'F', 7),
            ('levanc', 'Le Van C', 'levanc@gmail.com', '0903333333', 'M', 6),
            # Medium age customers (3-6 months)
            ('phamthid', 'Pham Thi D', 'phamthid@gmail.com', '0904444444', 'F', 5),
            ('hovane', 'Ho Van E', 'hovane@gmail.com', '0905555555', 'M', 4),
            ('vuongthif', 'Vuong Thi F', 'vuongthif@gmail.com', '0906666666', 'F', 3),
            # New customers (0-3 months)
            ('dangvang', 'Dang Van G', 'dangvang@gmail.com', '0907777777', 'M', 2),
            ('buitinh', 'Bui Thi H', 'buitinh@gmail.com', '0908888888', 'F', 1),
            ('chenvani', 'Chen Van I', 'chenvani@gmail.com', '0909999999', 'M', 0.5),
            ('doanthij', 'Doan Thi J', 'doanthij@gmail.com', '0901010101', 'F', 0.2),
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

                # Create delivery addresses
                self.create_delivery_addresses(user, created_at)

                self.stdout.write(f'Created customer: {full_name}')

        return customers if customers else User.objects.filter(role__name='CUSTOMER')

    def create_delivery_addresses(self, customer, created_at):
        """Create delivery addresses for customer"""
        addresses = [
            '123 Nguyen Trai, District 1, Ho Chi Minh City',
            '456 Le Loi, District 3, Ho Chi Minh City',
            '789 Hai Ba Trung, District 1, Ho Chi Minh City',
            '321 Nguyen Hue, District 1, Ho Chi Minh City',
        ]

        # Default home address
        DeliveryInformation.objects.get_or_create(
            user=customer,
            address_name='Home',
            defaults={
                'full_address': random.choice(addresses),
                'phone_number': customer.phone_number,
                'is_default': True,
                'created_at': created_at + timedelta(days=random.randint(0, 7))
            }
        )

        # 60% have office address
        if random.random() < 0.6:
            office_addresses = [
                'ABC Building, 12 Nguyen Van Cu, District 5, Ho Chi Minh City',
                'Floor 10, XYZ Tower, 34 Le Duan, District 1, Ho Chi Minh City',
            ]

            DeliveryInformation.objects.get_or_create(
                user=customer,
                address_name='Office',
                defaults={
                    'full_address': random.choice(office_addresses),
                    'phone_number': customer.phone_number,
                    'is_default': False,
                    'created_at': created_at + timedelta(days=random.randint(7, 30))
                }
            )

    def create_realistic_orders(self, customers, restaurants):
        """Create orders with realistic patterns"""
        statuses = {status.name: status for status in OrderStatus.objects.all()}
        orders = []

        # Create orders for last 90 days
        for days_ago in range(90):
            current_date = timezone.now() - timedelta(days=days_ago)

            # Order pattern by weekday
            weekday = current_date.weekday()  # 0=Monday, 6=Sunday

            if weekday < 5:  # Mon-Fri: more orders
                daily_orders = random.randint(8, 15)
            else:  # Weekend: fewer orders
                daily_orders = random.randint(12, 20)

            # Hourly pattern
            hour_patterns = {
                11: 0.15,  # 11am: 15% of orders
                12: 0.25,  # 12pm: 25% of orders (lunch peak)
                13: 0.15,  # 1pm: 15% of orders
                18: 0.15,  # 6pm: 15% of orders
                19: 0.20,  # 7pm: 20% of orders (dinner peak)
                20: 0.10,  # 8pm: 10% of orders
            }

            for hour, percentage in hour_patterns.items():
                hour_orders = int(daily_orders * percentage)

                for _ in range(hour_orders):
                    # Choose customer (older customers order more)
                    customer = self.weighted_customer_choice(customers, current_date)

                    # Choose restaurant (older restaurants get more orders)
                    restaurant = self.weighted_restaurant_choice(restaurants, current_date)

                    if not restaurant:
                        continue

                    # Choose order status based on time
                    status = self.choose_order_status(days_ago, statuses)

                    # Create order
                    order = self.create_single_order(
                        customer, restaurant, current_date, hour, status
                    )

                    if order:
                        orders.append(order)

        self.stdout.write(f'Created {len(orders)} orders with realistic patterns')
        return orders

    def weighted_customer_choice(self, customers, order_date):
        """Choose customer with weights (older customers order more)"""
        eligible_customers = [c for c in customers if c.created_at <= order_date]
        if not eligible_customers:
            return None

        # Calculate weights: older customers have higher weight
        weights = []
        for customer in eligible_customers:
            days_since_register = (order_date - customer.created_at).days
            weight = min(days_since_register / 30 + 1, 5)  # Max 5x
            weights.append(weight)

        return random.choices(eligible_customers, weights=weights)[0]

    def weighted_restaurant_choice(self, restaurants, order_date):
        """Choose restaurant with weights (older restaurants get more orders)"""
        eligible_restaurants = [r for r in restaurants if r.created_at <= order_date]
        if not eligible_restaurants:
            return None

        # Weight based on operation time
        weights = []
        for restaurant in eligible_restaurants:
            days_since_open = (order_date - restaurant.created_at).days
            weight = min(days_since_open / 30 + 1, 4)  # Max 4x
            weights.append(weight)

        return random.choices(eligible_restaurants, weights=weights)[0]

    def choose_order_status(self, days_ago, statuses):
        """Choose order status based on time"""
        if days_ago == 0:  # Today
            return random.choice([
                statuses['PENDING'],
                statuses['CONFIRMED'],
                statuses['PREPARING'],
                statuses['READY']
            ])
        elif days_ago <= 2:  # 1-2 days ago
            return random.choices(
                [statuses['DELIVERED'], statuses['CANCELLED']],
                weights=[85, 15]  # 85% delivered, 15% cancelled
            )[0]
        else:  # Older
            return random.choices(
                [statuses['DELIVERED'], statuses['CANCELLED']],
                weights=[90, 10]  # 90% delivered, 10% cancelled
            )[0]

    def create_single_order(self, customer, restaurant, order_date, hour, status):
        """Create a single order"""
        # Get delivery address
        delivery_info = customer.delivery_addresses.filter(is_default=True).first()
        if not delivery_info:
            delivery_info = customer.delivery_addresses.first()

        if not delivery_info:
            return None

        # Create unique order code
        import time
        order_code = f'FS{int(time.time() * 1000) % 1000000:06d}'
        while Order.objects.filter(order_code=order_code).exists():
            order_code = f'FS{int(time.time() * 1000) % 1000000:06d}'

        # Order time with specific hour
        order_time = order_date.replace(
            hour=hour,
            minute=random.randint(0, 59),
            second=random.randint(0, 59)
        )

        # Calculate total (will update after creating order details)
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
                '', 'Deliver before 12pm', 'Call before delivery',
                'Leave at lobby', 'Hand to customer', 'No spicy',
                'Extra vegetables', 'Less ice'
            ]),
            created_at=order_time
        )

        # Create order details and update subtotal
        actual_subtotal = self.create_realistic_order_details(order)

        # Update total
        if actual_subtotal >= 100000:
            delivery_fee = Decimal('0')  # Free delivery for orders >= 100k

        order.subtotal = actual_subtotal
        order.delivery_fee = delivery_fee
        order.total_amount = actual_subtotal + delivery_fee

        # Set confirmed and delivered times
        if status.name in ['CONFIRMED', 'PREPARING', 'READY', 'DELIVERING', 'DELIVERED']:
            order.confirmed_at = order_time + timedelta(minutes=random.randint(5, 30))

        if status.name == 'DELIVERED':
            order.delivered_at = order_time + timedelta(minutes=random.randint(30, 120))

        order.save()
        return order

    def create_realistic_order_details(self, order):
        """Create realistic order details"""
        restaurant_foods = Food.objects.filter(restaurant=order.restaurant)

        if not restaurant_foods.exists():
            return Decimal('0')

        # Number of items (1-4 items, tends toward 1-2)
        num_items = random.choices([1, 2, 3, 4], weights=[40, 35, 20, 5])[0]
        selected_foods = random.sample(list(restaurant_foods), min(num_items, restaurant_foods.count()))

        total_subtotal = Decimal('0')

        for food in selected_foods:
            quantity = random.choices([1, 2, 3], weights=[70, 25, 5])[0]

            # Calculate price with customizations
            item_price = food.base_price
            customizations_data = []

            # Apply customizations (70% chance)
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
                                # Choose 0-2 options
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
                note=random.choice(['', 'No spicy', 'Less ice', 'Extra vegetables', 'Fast delivery']),
                subtotal=subtotal
            )

        return total_subtotal

    def create_realistic_ratings(self, orders):
        """Create realistic ratings for orders"""
        delivered_orders = [o for o in orders if o.status.name == 'DELIVERED' and o.delivered_at]

        # 65% of delivered orders have ratings
        rated_orders = random.sample(delivered_orders, int(len(delivered_orders) * 0.65))

        rating_comments = {
            5: [
                'Excellent food! Will order again!',
                'Outstanding quality, fast delivery',
                'Delicious as expected, 5 stars!',
                'Friendly delivery, hot food',
                'Carefully packaged, very satisfied',
            ],
            4: [
                'Good food, on time delivery',
                'Good quality, reasonable price',
                'Tasty, will order again',
                'Pretty good, worth trying',
                'Fresh food, good delivery',
            ],
            3: [
                'Average, okay',
                'Nothing special',
                'As described',
                'Okay, might try again',
            ],
            2: [
                'Delivery was slow',
                'Food was cold',
                'Not as expected',
                'Need to improve quality',
            ],
            1: [
                'Very disappointing',
                'Poor quality',
                'Too slow delivery',
                'Will not order again',
            ]
        }

        for order in rated_orders:
            order_details = order.details.all()

            for detail in order_details:
                # 75% of foods get rated
                if random.random() < 0.75:
                    # Rating distribution: trending toward high scores
                    rating_score = random.choices(
                        [1, 2, 3, 4, 5],
                        weights=[3, 7, 15, 35, 40]
                    )[0]

                    # Choose comment based on rating
                    comment = random.choice(rating_comments[rating_score])

                    # 40% have no comment
                    if random.random() < 0.4:
                        comment = ''

                    # Rating time: 1-72 hours after delivery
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

        self.stdout.write(f'Created ratings for {len(rated_orders)} orders')

    def print_statistics(self):
        """Print data statistics"""
        self.stdout.write('\n=== ADVANCED DATA STATISTICS ===')
        self.stdout.write(f'Users: {User.objects.count()}')
        self.stdout.write(f'Restaurants: {Restaurant.objects.count()}')
        self.stdout.write(f'Branches: {Branch.objects.count()}')
        self.stdout.write(f'Food Categories: {FoodCategory.objects.count()}')
        self.stdout.write(f'Foods: {Food.objects.count()}')
        self.stdout.write(f'Customizations: {FoodCustomization.objects.count()}')
        self.stdout.write(f'Delivery Addresses: {DeliveryInformation.objects.count()}')
        self.stdout.write(f'Carts: {Cart.objects.count()}')
        self.stdout.write(f'Orders: {Order.objects.count()}')
        self.stdout.write(f'Order Details: {OrderDetail.objects.count()}')
        self.stdout.write(f'Ratings: {FoodRating.objects.count()}')

        # Time-based statistics
        now = timezone.now()
        recent_orders = Order.objects.filter(created_at__gte=now - timedelta(days=30)).count()
        self.stdout.write(f'\nOrders (last 30 days): {recent_orders}')

        # Order status statistics
        for status in OrderStatus.objects.all():
            count = Order.objects.filter(status=status).count()
            self.stdout.write(f'   {status.get_name_display()}: {count}')

        self.stdout.write('=====================================\n')