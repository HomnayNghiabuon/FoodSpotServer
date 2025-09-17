"""
Simple test command for statistics without emoji issues
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from datetime import datetime, timedelta
import random
from decimal import Decimal

from foodspots.models import *


class Command(BaseCommand):
    help = 'Simple test command for statistics data generation'

    def handle(self, *args, **options):
        self.stdout.write('[TEST] Starting simple statistics test...')

        # Check existing data
        restaurants = list(Restaurant.objects.filter(is_active=True)[:2])
        customers = list(User.objects.filter(role__name='CUSTOMER')[:10])

        if not restaurants:
            self.stdout.write('[ERROR] No restaurants found. Please create restaurants first.')
            return

        if not customers:
            self.stdout.write('[ERROR] No customers found. Please create customers first.')
            return

        self.stdout.write(f'[INFO] Found {len(restaurants)} restaurants, {len(customers)} customers')

        # Generate 20 test orders
        orders_created = 0
        today = timezone.now().date()

        with transaction.atomic():
            for i in range(20):
                # Create order 1-7 days ago
                days_ago = random.randint(1, 7)
                order_date = today - timedelta(days=days_ago)

                restaurant = random.choice(restaurants)
                customer = random.choice(customers)

                # Get restaurant foods
                foods = list(restaurant.foods.filter(is_available=True))
                if not foods:
                    continue

                food = random.choice(foods)
                quantity = random.randint(1, 3)
                subtotal = food.base_price * quantity
                delivery_fee = Decimal('20000')
                total_amount = subtotal + delivery_fee

                # Create order
                order = Order.objects.create(
                    customer=customer,
                    restaurant=restaurant,
                    branch=restaurant.branches.first(),
                    order_code=f'TEST{random.randint(100000, 999999)}',
                    delivery_name=customer.full_name,
                    delivery_phone=customer.phone_number or '0123456789',
                    delivery_address='Test Address',
                    payment_method=random.choice(['CASH', 'MOMO']),
                    subtotal=subtotal,
                    delivery_fee=delivery_fee,
                    total_amount=total_amount,
                    status=OrderStatus.objects.get(name='DELIVERED'),
                    created_at=timezone.make_aware(
                        datetime.combine(order_date, datetime.min.time().replace(hour=12))
                    )
                )

                # Create order detail
                OrderDetail.objects.create(
                    order=order,
                    food_name=food.name,
                    food_price=food.base_price,
                    quantity=quantity,
                    subtotal=subtotal
                )

                orders_created += 1

        self.stdout.write(f'[SUCCESS] Created {orders_created} test orders')

        # Test statistics endpoint data
        total_orders = Order.objects.count()
        total_revenue = Order.objects.filter(status__name='DELIVERED').aggregate(
            total=models.Sum('total_amount')
        )['total'] or 0

        self.stdout.write(f'[STATS] Total orders: {total_orders}')
        self.stdout.write(f'[STATS] Total revenue: {total_revenue:,.0f} VND')
        self.stdout.write('[TEST] Simple statistics test completed!')