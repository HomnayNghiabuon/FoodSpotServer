"""
Dashboard data generator - Creates current day activity for real-time dashboard testing
Simulates live restaurant operations with orders, updates, and customer interactions
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from datetime import datetime, timedelta, time
import random
from decimal import Decimal
import threading
import time as time_module

from foodspots.models import *


class Command(BaseCommand):
    help = 'Generate real-time dashboard data for current day testing'

    def __init__(self):
        super().__init__()
        self.restaurants = []
        self.customers = []
        self.foods = []
        self.active_orders = []
        self.running = False

    def add_arguments(self, parser):
        parser.add_argument(
            '--mode',
            type=str,
            choices=['current', 'simulation', 'live'],
            default='current',
            help='Data generation mode'
        )
        parser.add_argument(
            '--hours',
            type=int,
            default=24,
            help='Hours of data to generate for current day (default: 24)'
        )
        parser.add_argument(
            '--intensity',
            type=str,
            choices=['low', 'medium', 'high', 'peak'],
            default='medium',
            help='Order generation intensity'
        )
        parser.add_argument(
            '--live-duration',
            type=int,
            default=300,
            help='Duration for live simulation in seconds (default: 300)'
        )

    def handle(self, *args, **options):
        mode = options['mode']
        hours = options['hours']
        intensity = options['intensity']
        live_duration = options['live_duration']

        self.stdout.write(self.style.SUCCESS(f'📊 Starting dashboard data generation ({mode} mode)...'))

        # Load base data
        self.load_base_data()

        if not self.restaurants:
            self.stdout.write(self.style.ERROR('❌ No restaurants found. Please create restaurants first.'))
            return

        if mode == 'current':
            self.generate_current_day_data(hours, intensity)
        elif mode == 'simulation':
            self.generate_business_day_simulation(intensity)
        elif mode == 'live':
            self.run_live_simulation(live_duration, intensity)

        self.stdout.write(self.style.SUCCESS('✅ Dashboard data generation completed!'))

    def load_base_data(self):
        """Load existing data"""
        self.restaurants = list(Restaurant.objects.filter(is_active=True))
        self.customers = list(User.objects.filter(role__name='CUSTOMER'))
        self.foods = list(Food.objects.filter(is_available=True))

        self.stdout.write(f'📋 Loaded: {len(self.restaurants)} restaurants, {len(self.customers)} customers')

    def generate_current_day_data(self, hours, intensity):
        """Generate data for current day with hourly patterns"""
        self.stdout.write(f'📅 Generating current day data ({hours}h, {intensity} intensity)...')

        # Intensity multipliers
        intensity_multipliers = {
            'low': 0.5,
            'medium': 1.0,
            'high': 1.5,
            'peak': 2.0
        }

        multiplier = intensity_multipliers[intensity]
        today = timezone.now().date()
        orders_generated = 0

        # Generate orders for each hour
        for hour in range(24 - hours, 24):  # Last N hours
            if hour < 0:
                continue

            # Hourly order patterns (realistic restaurant hours)
            hourly_patterns = {
                6: 0.1, 7: 0.3, 8: 0.6, 9: 0.8, 10: 1.0,
                11: 1.8, 12: 2.5, 13: 2.2, 14: 1.0, 15: 0.8,
                16: 1.2, 17: 1.5, 18: 2.8, 19: 3.0, 20: 2.5,
                21: 1.8, 22: 1.2, 23: 0.5, 0: 0.1, 1: 0.0,
                2: 0.0, 3: 0.0, 4: 0.0, 5: 0.1
            }

            hour_multiplier = hourly_patterns.get(hour, 0.1)
            orders_this_hour = int(10 * hour_multiplier * multiplier)

            # Generate orders for this hour
            for _ in range(orders_this_hour):
                # Random minute within the hour
                minute = random.randint(0, 59)
                second = random.randint(0, 59)

                order_time = timezone.make_aware(
                    datetime.combine(today, time(hour, minute, second))
                )

                restaurant = random.choice(self.restaurants)
                self.create_dashboard_order(order_time, restaurant, hour)
                orders_generated += 1

        # Update some orders to show progression
        self.update_order_statuses()

        self.stdout.write(f'   - {orders_generated} orders generated for current day')

    def generate_business_day_simulation(self, intensity):
        """Generate a complete business day simulation"""
        self.stdout.write('🏪 Generating business day simulation...')

        today = timezone.now().date()

        # Business phases
        phases = [
            {'name': 'Morning Prep', 'start': 6, 'end': 9, 'orders': 15, 'types': ['breakfast']},
            {'name': 'Lunch Rush', 'start': 11, 'end': 14, 'orders': 80, 'types': ['lunch', 'office']},
            {'name': 'Afternoon Quiet', 'start': 14, 'end': 17, 'orders': 25, 'types': ['snack', 'coffee']},
            {'name': 'Dinner Rush', 'start': 18, 'end': 21, 'orders': 100, 'types': ['dinner', 'family']},
            {'name': 'Late Night', 'start': 21, 'end': 23, 'orders': 30, 'types': ['late_night']}
        ]

        total_orders = 0

        for phase in phases:
            self.stdout.write(f'   📊 {phase["name"]}...')

            phase_orders = 0
            duration_hours = phase['end'] - phase['start']

            for hour in range(phase['start'], phase['end']):
                orders_this_hour = phase['orders'] // duration_hours

                for _ in range(orders_this_hour):
                    minute = random.randint(0, 59)
                    order_time = timezone.make_aware(
                        datetime.combine(today, time(hour, minute))
                    )

                    restaurant = random.choice(self.restaurants)
                    order_type = random.choice(phase['types'])

                    self.create_themed_order(order_time, restaurant, order_type)
                    phase_orders += 1
                    total_orders += 1

            self.stdout.write(f'     - {phase_orders} orders in {phase["name"]}')

        # Create some pending/processing orders for real-time feel
        self.create_active_orders()

        self.stdout.write(f'   - {total_orders} total simulation orders generated')

    def run_live_simulation(self, duration, intensity):
        """Run live order simulation"""
        self.stdout.write(f'🔴 Starting live simulation for {duration} seconds...')

        self.running = True
        start_time = time_module.time()
        orders_generated = 0

        # Intensity settings
        intensity_settings = {
            'low': {'interval': 30, 'orders_per_batch': 1},
            'medium': {'interval': 15, 'orders_per_batch': 2},
            'high': {'interval': 10, 'orders_per_batch': 3},
            'peak': {'interval': 5, 'orders_per_batch': 4}
        }

        settings = intensity_settings[intensity]

        try:
            while self.running and (time_module.time() - start_time) < duration:
                # Generate batch of orders
                for _ in range(settings['orders_per_batch']):
                    restaurant = random.choice(self.restaurants)
                    order_time = timezone.now()

                    self.create_live_order(order_time, restaurant)
                    orders_generated += 1

                # Update existing order statuses
                self.progress_active_orders()

                # Show progress
                elapsed = int(time_module.time() - start_time)
                remaining = duration - elapsed
                self.stdout.write(f'\r⏱️  Live simulation: {elapsed}s elapsed, {remaining}s remaining, {orders_generated} orders', ending='')

                # Wait for next batch
                time_module.sleep(settings['interval'])

        except KeyboardInterrupt:
            self.running = False
            self.stdout.write('\n⏹️  Live simulation stopped by user')

        self.stdout.write(f'\n   - {orders_generated} orders generated during live simulation')

    def create_dashboard_order(self, order_time, restaurant, hour):
        """Create order optimized for dashboard display"""
        customer = random.choice(self.customers)

        # Select foods based on time of day
        restaurant_foods = [f for f in self.foods if f.restaurant == restaurant]
        if not restaurant_foods:
            return

        # Meal patterns by hour
        if 6 <= hour <= 10:  # Breakfast
            food_count = random.choices([1, 2], weights=[70, 30])[0]
        elif 11 <= hour <= 14:  # Lunch
            food_count = random.choices([1, 2, 3], weights=[40, 40, 20])[0]
        elif 17 <= hour <= 21:  # Dinner
            food_count = random.choices([2, 3, 4], weights=[30, 50, 20])[0]
        else:  # Snacks
            food_count = 1

        selected_foods = random.sample(restaurant_foods, min(food_count, len(restaurant_foods)))

        # Calculate pricing
        subtotal = Decimal(0)
        for food in selected_foods:
            quantity = random.randint(1, 2)
            subtotal += food.base_price * quantity

        delivery_fee = Decimal(random.choice([0, 20000, 25000]))
        total_amount = subtotal + delivery_fee

        # Create order with realistic status
        status = self.get_realistic_status(order_time)

        order = Order.objects.create(
            customer=customer,
            restaurant=restaurant,
            branch=restaurant.branches.first(),
            order_code=f'DASH{random.randint(100000, 999999)}',
            delivery_name=customer.full_name,
            delivery_phone=customer.phone_number,
            delivery_address=self.get_customer_address(customer),
            payment_method=random.choices(
                ['CASH', 'MOMO', 'BANK_TRANSFER'],
                weights=[40, 45, 15]
            )[0],
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total_amount=total_amount,
            status=status,
            created_at=order_time,
            updated_at=order_time
        )

        # Set progression timestamps
        self.set_order_progression(order, order_time)

        # Create order details
        for food in selected_foods:
            quantity = random.randint(1, 2)
            OrderDetail.objects.create(
                order=order,
                food_name=food.name,
                food_image=food.image,
                food_price=food.base_price,
                quantity=quantity,
                subtotal=food.base_price * quantity
            )

        # Add to active orders for live updates
        if status.name in ['PENDING', 'CONFIRMED', 'PREPARING', 'READY', 'DELIVERING']:
            self.active_orders.append(order)

    def create_themed_order(self, order_time, restaurant, order_type):
        """Create order with specific theme/type"""
        customer = random.choice(self.customers)

        restaurant_foods = [f for f in self.foods if f.restaurant == restaurant]
        if not restaurant_foods:
            return

        # Theme-based food selection
        if order_type == 'breakfast':
            food_count = random.choices([1, 2], weights=[60, 40])[0]
        elif order_type == 'lunch':
            food_count = random.choices([1, 2, 3], weights=[30, 50, 20])[0]
        elif order_type == 'dinner':
            food_count = random.choices([2, 3, 4, 5], weights=[20, 40, 30, 10])[0]
        elif order_type == 'family':
            food_count = random.choices([3, 4, 5, 6], weights=[20, 30, 30, 20])[0]
        else:  # snack, coffee, late_night
            food_count = random.choices([1, 2], weights=[80, 20])[0]

        selected_foods = random.sample(restaurant_foods, min(food_count, len(restaurant_foods)))

        # Create order similar to dashboard order
        self.create_dashboard_order(order_time, restaurant, order_time.hour)

    def create_live_order(self, order_time, restaurant):
        """Create order for live simulation"""
        # Live orders start as PENDING and progress
        customer = random.choice(self.customers)

        restaurant_foods = [f for f in self.foods if f.restaurant == restaurant]
        if not restaurant_foods:
            return

        food_count = random.choices([1, 2, 3], weights=[50, 30, 20])[0]
        selected_foods = random.sample(restaurant_foods, min(food_count, len(restaurant_foods)))

        subtotal = sum(food.base_price * random.randint(1, 2) for food in selected_foods)
        delivery_fee = Decimal(random.choice([0, 20000, 25000]))
        total_amount = subtotal + delivery_fee

        order = Order.objects.create(
            customer=customer,
            restaurant=restaurant,
            branch=restaurant.branches.first(),
            order_code=f'LIVE{random.randint(100000, 999999)}',
            delivery_name=customer.full_name,
            delivery_phone=customer.phone_number,
            delivery_address=self.get_customer_address(customer),
            payment_method=random.choice(['CASH', 'MOMO', 'BANK_TRANSFER']),
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total_amount=total_amount,
            status=OrderStatus.objects.get(name='PENDING'),
            created_at=order_time,
            updated_at=order_time
        )

        # Create order details
        for food in selected_foods:
            quantity = random.randint(1, 2)
            OrderDetail.objects.create(
                order=order,
                food_name=food.name,
                food_image=food.image,
                food_price=food.base_price,
                quantity=quantity,
                subtotal=food.base_price * quantity
            )

        self.active_orders.append(order)

    def get_realistic_status(self, order_time):
        """Get realistic status based on order age"""
        now = timezone.now()
        age_minutes = (now - order_time).total_seconds() / 60

        if age_minutes < 5:
            return OrderStatus.objects.get(name='PENDING')
        elif age_minutes < 15:
            return random.choice([
                OrderStatus.objects.get(name='PENDING'),
                OrderStatus.objects.get(name='CONFIRMED')
            ])
        elif age_minutes < 30:
            return random.choice([
                OrderStatus.objects.get(name='CONFIRMED'),
                OrderStatus.objects.get(name='PREPARING')
            ])
        elif age_minutes < 45:
            return random.choice([
                OrderStatus.objects.get(name='PREPARING'),
                OrderStatus.objects.get(name='READY')
            ])
        elif age_minutes < 80:
            return random.choice([
                OrderStatus.objects.get(name='READY'),
                OrderStatus.objects.get(name='DELIVERING'),
                OrderStatus.objects.get(name='DELIVERED')
            ])
        else:
            # Older orders are mostly delivered or cancelled
            return random.choices([
                OrderStatus.objects.get(name='DELIVERED'),
                OrderStatus.objects.get(name='CANCELLED')
            ], weights=[90, 10])[0]

    def set_order_progression(self, order, order_time):
        """Set realistic order progression timestamps"""
        if order.status.name == 'DELIVERED':
            # Backdate progression
            confirmed_time = order_time + timedelta(minutes=random.randint(2, 10))
            delivered_time = confirmed_time + timedelta(minutes=random.randint(25, 60))

            order.confirmed_at = confirmed_time
            order.delivered_at = delivered_time
            order.save()

    def create_active_orders(self):
        """Create orders in active states for real-time dashboard"""
        self.stdout.write('   🔄 Creating active orders for real-time display...')

        now = timezone.now()
        active_statuses = ['PENDING', 'CONFIRMED', 'PREPARING', 'READY', 'DELIVERING']

        for status_name in active_statuses:
            for _ in range(random.randint(2, 8)):  # 2-8 orders per status
                restaurant = random.choice(self.restaurants)
                customer = random.choice(self.customers)

                # Backdate order based on status
                if status_name == 'PENDING':
                    order_time = now - timedelta(minutes=random.randint(1, 10))
                elif status_name == 'CONFIRMED':
                    order_time = now - timedelta(minutes=random.randint(5, 20))
                elif status_name == 'PREPARING':
                    order_time = now - timedelta(minutes=random.randint(15, 40))
                elif status_name == 'READY':
                    order_time = now - timedelta(minutes=random.randint(35, 50))
                else:  # DELIVERING
                    order_time = now - timedelta(minutes=random.randint(45, 75))

                self.create_status_specific_order(order_time, restaurant, customer, status_name)

    def create_status_specific_order(self, order_time, restaurant, customer, status_name):
        """Create order with specific status"""
        restaurant_foods = [f for f in self.foods if f.restaurant == restaurant]
        if not restaurant_foods:
            return

        selected_food = random.choice(restaurant_foods)
        quantity = random.randint(1, 3)
        subtotal = selected_food.base_price * quantity
        delivery_fee = Decimal(20000)
        total_amount = subtotal + delivery_fee

        order = Order.objects.create(
            customer=customer,
            restaurant=restaurant,
            branch=restaurant.branches.first(),
            order_code=f'ACT{random.randint(100000, 999999)}',
            delivery_name=customer.full_name,
            delivery_phone=customer.phone_number,
            delivery_address=self.get_customer_address(customer),
            payment_method=random.choice(['CASH', 'MOMO']),
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total_amount=total_amount,
            status=OrderStatus.objects.get(name=status_name),
            created_at=order_time,
            updated_at=order_time
        )

        if status_name != 'PENDING':
            order.confirmed_at = order_time + timedelta(minutes=5)
            order.save()

        OrderDetail.objects.create(
            order=order,
            food_name=selected_food.name,
            food_image=selected_food.image,
            food_price=selected_food.base_price,
            quantity=quantity,
            subtotal=subtotal
        )

        self.active_orders.append(order)

    def update_order_statuses(self):
        """Update some orders to show progression"""
        recent_orders = Order.objects.filter(
            created_at__gte=timezone.now() - timedelta(hours=2),
            status__name__in=['PENDING', 'CONFIRMED', 'PREPARING']
        )

        for order in random.sample(list(recent_orders), min(10, len(recent_orders))):
            if random.random() < 0.3:  # 30% chance to progress
                self.progress_order_status(order)

    def progress_active_orders(self):
        """Progress active orders during live simulation"""
        for order in self.active_orders[:]:  # Copy list to avoid modification issues
            if random.random() < 0.1:  # 10% chance to progress
                progressed = self.progress_order_status(order)
                if progressed and order.status.name in ['DELIVERED', 'CANCELLED']:
                    self.active_orders.remove(order)

    def progress_order_status(self, order):
        """Progress an order to next status"""
        status_progression = {
            'PENDING': 'CONFIRMED',
            'CONFIRMED': 'PREPARING',
            'PREPARING': 'READY',
            'READY': 'DELIVERING',
            'DELIVERING': 'DELIVERED'
        }

        current_status = order.status.name

        if current_status in status_progression:
            next_status_name = status_progression[current_status]

            # Small chance of cancellation
            if current_status in ['PENDING', 'CONFIRMED'] and random.random() < 0.05:
                next_status_name = 'CANCELLED'

            try:
                next_status = OrderStatus.objects.get(name=next_status_name)
                order.status = next_status
                order.updated_at = timezone.now()

                # Set progression timestamps
                if next_status_name == 'CONFIRMED' and not order.confirmed_at:
                    order.confirmed_at = timezone.now()
                elif next_status_name == 'DELIVERED' and not order.delivered_at:
                    order.delivered_at = timezone.now()

                order.save()
                return True
            except OrderStatus.DoesNotExist:
                pass

        return False

    def get_customer_address(self, customer):
        """Get customer delivery address"""
        address = customer.delivery_addresses.filter(is_default=True).first()
        if address:
            return address.full_address
        else:
            return f'{customer.full_name} Address'