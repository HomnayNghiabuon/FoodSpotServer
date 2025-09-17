"""
Advanced analytics data loader - Creates complex business scenarios for testing
Generates seasonal trends, promotional campaigns, customer lifecycle data
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from datetime import datetime, timedelta, time
import random
from decimal import Decimal
import math

from foodspots.models import *


class Command(BaseCommand):
    help = 'Load advanced analytics scenarios for comprehensive statistics testing'

    def __init__(self):
        super().__init__()
        self.restaurants = []
        self.customers = []
        self.foods = []

        # Advanced scenarios
        self.seasonal_trends = {
            'summer': {'drinks': 2.0, 'hot_food': 0.7, 'desserts': 1.5},
            'winter': {'drinks': 0.8, 'hot_food': 1.4, 'desserts': 1.0},
            'spring': {'drinks': 1.2, 'hot_food': 1.0, 'desserts': 1.2},
            'autumn': {'drinks': 1.0, 'hot_food': 1.2, 'desserts': 0.9}
        }

        self.promotional_periods = []
        self.customer_lifecycle_stages = {}
        self.food_trends = {}

    def add_arguments(self, parser):
        parser.add_argument(
            '--scenario',
            type=str,
            choices=['seasonal', 'promotional', 'lifecycle', 'trends', 'crisis', 'all'],
            default='all',
            help='Type of analytics scenario to generate'
        )
        parser.add_argument(
            '--months',
            type=int,
            default=12,
            help='Number of months of historical data (default: 12)'
        )
        parser.add_argument(
            '--intensity',
            type=float,
            default=1.0,
            help='Data intensity multiplier (default: 1.0)'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🧠 Starting advanced analytics data generation...'))

        scenario = options['scenario']
        months = options['months']
        intensity = options['intensity']

        # Load existing data
        self.load_base_data()

        if not self.restaurants:
            self.stdout.write(self.style.ERROR('❌ No restaurants found. Run load_statistics_data first.'))
            return

        with transaction.atomic():
            if scenario in ['seasonal', 'all']:
                self.generate_seasonal_trends(months, intensity)

            if scenario in ['promotional', 'all']:
                self.generate_promotional_campaigns(months, intensity)

            if scenario in ['lifecycle', 'all']:
                self.generate_customer_lifecycle_data(months, intensity)

            if scenario in ['trends', 'all']:
                self.generate_food_trends(months, intensity)

            if scenario in ['crisis', 'all']:
                self.generate_crisis_scenarios(months, intensity)

            # Generate final analytics summary
            self.print_advanced_statistics()

        self.stdout.write(self.style.SUCCESS('✅ Advanced analytics data generation completed!'))

    def load_base_data(self):
        """Load existing data for advanced scenario generation"""
        self.restaurants = list(Restaurant.objects.filter(is_active=True))
        self.customers = list(User.objects.filter(role__name='CUSTOMER'))
        self.foods = list(Food.objects.filter(is_available=True))

        self.stdout.write(f'📋 Loaded: {len(self.restaurants)} restaurants, {len(self.customers)} customers, {len(self.foods)} foods')

    def generate_seasonal_trends(self, months, intensity):
        """Generate seasonal business trends"""
        self.stdout.write('🌸 Generating seasonal trends...')

        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=months * 30)

        seasonal_orders = 0

        for single_date in self.date_range(start_date, end_date):
            season = self.get_season(single_date)
            day_multiplier = self.get_seasonal_multiplier(season, single_date)

            # Generate seasonal orders
            base_orders = int(20 * intensity * day_multiplier)
            daily_orders = random.randint(
                int(base_orders * 0.8),
                int(base_orders * 1.2)
            )

            for _ in range(daily_orders):
                restaurant = random.choice(self.restaurants)
                self.create_seasonal_order(single_date, restaurant, season)
                seasonal_orders += 1

        self.stdout.write(f'   - {seasonal_orders} seasonal orders generated')

    def generate_promotional_campaigns(self, months, intensity):
        """Generate promotional campaign effects"""
        self.stdout.write('🎯 Generating promotional campaigns...')

        # Define campaign periods
        campaigns = [
            {'name': 'Tết Sale', 'start_offset': 30, 'duration': 7, 'boost': 2.5},
            {'name': 'Summer Drinks', 'start_offset': 90, 'duration': 14, 'boost': 1.8},
            {'name': 'Back to School', 'start_offset': 150, 'duration': 10, 'boost': 1.6},
            {'name': 'Mid-Autumn', 'start_offset': 210, 'duration': 5, 'boost': 2.0},
            {'name': 'Black Friday', 'start_offset': 300, 'duration': 3, 'boost': 3.0},
            {'name': 'Christmas', 'start_offset': 340, 'duration': 7, 'boost': 2.2},
        ]

        campaign_orders = 0
        end_date = timezone.now().date()

        for campaign in campaigns:
            start_date = end_date - timedelta(days=campaign['start_offset'])

            for day_offset in range(campaign['duration']):
                campaign_date = start_date + timedelta(days=day_offset)

                # Campaign intensity varies during the period
                day_intensity = self.get_campaign_intensity(day_offset, campaign['duration'])
                total_boost = campaign['boost'] * day_intensity * intensity

                orders_count = int(30 * total_boost)

                for _ in range(orders_count):
                    restaurant = random.choice(self.restaurants)
                    self.create_promotional_order(campaign_date, restaurant, campaign)
                    campaign_orders += 1

        self.stdout.write(f'   - {campaign_orders} promotional orders generated')

    def generate_customer_lifecycle_data(self, months, intensity):
        """Generate customer lifecycle patterns"""
        self.stdout.write('👥 Generating customer lifecycle data...')

        lifecycle_orders = 0

        # Define customer segments with different behaviors
        segments = {
            'new': {'frequency': 0.5, 'order_size': 0.8, 'retention': 0.3},
            'growing': {'frequency': 1.2, 'order_size': 1.0, 'retention': 0.7},
            'loyal': {'frequency': 2.0, 'order_size': 1.3, 'retention': 0.9},
            'declining': {'frequency': 0.3, 'order_size': 0.9, 'retention': 0.2},
            'dormant': {'frequency': 0.1, 'order_size': 0.7, 'retention': 0.1}
        }

        # Assign customers to lifecycle stages
        for customer in self.customers:
            # Determine customer lifecycle stage based on order history
            existing_orders = Order.objects.filter(customer=customer).count()

            if existing_orders == 0:
                stage = 'new'
            elif existing_orders < 5:
                stage = random.choice(['new', 'growing'])
            elif existing_orders < 20:
                stage = random.choice(['growing', 'loyal'])
            else:
                stage = random.choice(['loyal', 'declining', 'dormant'])

            self.customer_lifecycle_stages[customer.id] = stage

        # Generate orders based on lifecycle stages
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=months * 30)

        for single_date in self.date_range(start_date, end_date):
            for customer in self.customers:
                stage = self.customer_lifecycle_stages.get(customer.id, 'new')
                segment = segments[stage]

                # Probability of ordering on this day
                order_probability = segment['frequency'] * intensity * 0.05

                if random.random() < order_probability:
                    restaurant = random.choice(self.restaurants)
                    self.create_lifecycle_order(single_date, customer, restaurant, segment)
                    lifecycle_orders += 1

        self.stdout.write(f'   - {lifecycle_orders} lifecycle-based orders generated')

    def generate_food_trends(self, months, intensity):
        """Generate food trend patterns"""
        self.stdout.write('📈 Generating food trends...')

        # Define trending periods for different foods
        trend_patterns = ['rising', 'declining', 'stable', 'viral', 'seasonal']

        for food in self.foods:
            trend = random.choice(trend_patterns)
            self.food_trends[food.id] = {
                'pattern': trend,
                'peak_month': random.randint(1, 12),
                'intensity': random.uniform(0.5, 2.0)
            }

        trend_orders = 0
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=months * 30)

        for single_date in self.date_range(start_date, end_date):
            for restaurant in self.restaurants:
                restaurant_foods = [f for f in self.foods if f.restaurant == restaurant]

                for food in restaurant_foods:
                    trend_data = self.food_trends.get(food.id, {'pattern': 'stable', 'intensity': 1.0})
                    trend_multiplier = self.get_food_trend_multiplier(single_date, trend_data, months)

                    # Probability of this food being ordered
                    order_probability = 0.02 * trend_multiplier * intensity

                    if random.random() < order_probability:
                        customer = random.choice(self.customers)
                        self.create_trend_order(single_date, customer, restaurant, food, trend_data)
                        trend_orders += 1

        self.stdout.write(f'   - {trend_orders} trend-based orders generated')

    def generate_crisis_scenarios(self, months, intensity):
        """Generate crisis/unusual event scenarios"""
        self.stdout.write('⚡ Generating crisis scenarios...')

        crisis_events = [
            {'name': 'Pandemic Lockdown', 'start_offset': 200, 'duration': 30, 'impact': 0.3},
            {'name': 'Supply Chain Issue', 'start_offset': 120, 'duration': 7, 'impact': 0.6},
            {'name': 'Weather Event', 'start_offset': 60, 'duration': 3, 'impact': 0.2},
            {'name': 'Economic Downturn', 'start_offset': 250, 'duration': 45, 'impact': 0.7},
        ]

        crisis_orders = 0
        end_date = timezone.now().date()

        for crisis in crisis_events:
            start_date = end_date - timedelta(days=crisis['start_offset'])

            for day_offset in range(crisis['duration']):
                crisis_date = start_date + timedelta(days=day_offset)

                # Crisis impact varies during the event
                day_impact = self.get_crisis_impact(day_offset, crisis['duration'], crisis['impact'])

                # Reduced order volume during crisis
                orders_count = int(15 * day_impact * intensity)

                for _ in range(orders_count):
                    restaurant = random.choice(self.restaurants)
                    self.create_crisis_order(crisis_date, restaurant, crisis)
                    crisis_orders += 1

        self.stdout.write(f'   - {crisis_orders} crisis scenario orders generated')

    def create_seasonal_order(self, order_date, restaurant, season):
        """Create order with seasonal characteristics"""
        customer = random.choice(self.customers)

        # Select foods based on seasonal preferences
        restaurant_foods = [f for f in self.foods if f.restaurant == restaurant]
        if not restaurant_foods:
            return

        # Apply seasonal food selection bias
        selected_food = self.select_seasonal_food(restaurant_foods, season)

        self.create_order_with_characteristics(
            order_date, customer, restaurant, [selected_food],
            order_type='seasonal'
        )

    def create_promotional_order(self, order_date, restaurant, campaign):
        """Create order during promotional campaign"""
        customer = random.choice(self.customers)

        restaurant_foods = [f for f in self.foods if f.restaurant == restaurant]
        if not restaurant_foods:
            return

        # Larger orders during promotions
        num_items = random.choices([2, 3, 4, 5], weights=[30, 40, 20, 10])[0]
        selected_foods = random.sample(restaurant_foods, min(num_items, len(restaurant_foods)))

        self.create_order_with_characteristics(
            order_date, customer, restaurant, selected_foods,
            order_type='promotional',
            discount_rate=0.15  # 15% discount during promotions
        )

    def create_lifecycle_order(self, order_date, customer, restaurant, segment):
        """Create order based on customer lifecycle stage"""
        restaurant_foods = [f for f in self.foods if f.restaurant == restaurant]
        if not restaurant_foods:
            return

        # Order size based on lifecycle stage
        base_items = max(1, int(2 * segment['order_size']))
        num_items = random.randint(1, base_items + 1)

        selected_foods = random.sample(restaurant_foods, min(num_items, len(restaurant_foods)))

        self.create_order_with_characteristics(
            order_date, customer, restaurant, selected_foods,
            order_type='lifecycle'
        )

    def create_trend_order(self, order_date, customer, restaurant, trending_food, trend_data):
        """Create order featuring trending food"""
        # Trending food orders often include additional items
        restaurant_foods = [f for f in self.foods if f.restaurant == restaurant]

        selected_foods = [trending_food]

        # Add complementary foods
        if len(restaurant_foods) > 1:
            other_foods = [f for f in restaurant_foods if f != trending_food]
            if other_foods and random.random() < 0.6:
                selected_foods.append(random.choice(other_foods))

        self.create_order_with_characteristics(
            order_date, customer, restaurant, selected_foods,
            order_type='trending'
        )

    def create_crisis_order(self, order_date, restaurant, crisis):
        """Create order during crisis period"""
        customer = random.choice(self.customers)

        restaurant_foods = [f for f in self.foods if f.restaurant == restaurant]
        if not restaurant_foods:
            return

        # Smaller orders during crisis, essential items preferred
        num_items = random.choices([1, 2], weights=[70, 30])[0]
        selected_foods = random.sample(restaurant_foods, min(num_items, len(restaurant_foods)))

        self.create_order_with_characteristics(
            order_date, customer, restaurant, selected_foods,
            order_type='crisis'
        )

    def create_order_with_characteristics(self, order_date, customer, restaurant, foods,
                                         order_type='regular', discount_rate=0.0):
        """Create order with specific characteristics"""

        order_time = self.generate_time_for_date(order_date)

        # Calculate pricing
        subtotal = Decimal(0)
        for food in foods:
            quantity = random.randint(1, 3)
            item_total = food.base_price * quantity
            subtotal += item_total

        # Apply discount if applicable
        if discount_rate > 0:
            subtotal = subtotal * Decimal(1 - discount_rate)

        delivery_fee = Decimal(random.choice([0, 15000, 20000, 25000]))
        total_amount = subtotal + delivery_fee

        # Get delivery info
        delivery_info = customer.delivery_addresses.filter(is_default=True).first()

        # Create order
        order = Order.objects.create(
            customer=customer,
            restaurant=restaurant,
            branch=restaurant.branches.first(),
            order_code=f'{order_type.upper()}{random.randint(100000, 999999)}',
            delivery_name=delivery_info.address_name if delivery_info else customer.full_name,
            delivery_phone=delivery_info.phone_number if delivery_info else customer.phone_number,
            delivery_address=delivery_info.full_address if delivery_info else 'Generated Address',
            payment_method=random.choices(
                ['CASH', 'MOMO', 'BANK_TRANSFER'],
                weights=[50, 35, 15]
            )[0],
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total_amount=total_amount,
            status=self.get_order_status_for_type(order_type),
            created_at=order_time,
            updated_at=order_time
        )

        # Set completion timestamps
        if order.status.name == 'DELIVERED':
            confirmed_time = order_time + timedelta(minutes=random.randint(5, 30))
            delivered_time = confirmed_time + timedelta(minutes=random.randint(20, 90))
            order.confirmed_at = confirmed_time
            order.delivered_at = delivered_time
            order.save()

        # Create order details
        for food in foods:
            quantity = random.randint(1, 2)
            item_subtotal = food.base_price * quantity

            if discount_rate > 0:
                item_subtotal = item_subtotal * Decimal(1 - discount_rate)

            OrderDetail.objects.create(
                order=order,
                food_name=food.name,
                food_image=food.image,
                food_price=food.base_price,
                quantity=quantity,
                subtotal=item_subtotal
            )

    def get_season(self, date):
        """Determine season based on date"""
        month = date.month
        if month in [6, 7, 8]:
            return 'summer'
        elif month in [12, 1, 2]:
            return 'winter'
        elif month in [3, 4, 5]:
            return 'spring'
        else:
            return 'autumn'

    def get_seasonal_multiplier(self, season, date):
        """Get seasonal demand multiplier"""
        base_multiplier = {
            'summer': 1.2,
            'winter': 0.9,
            'spring': 1.1,
            'autumn': 1.0
        }

        # Add random variation
        variation = random.uniform(0.8, 1.2)
        return base_multiplier[season] * variation

    def get_campaign_intensity(self, day_offset, total_duration):
        """Calculate campaign intensity curve"""
        # Bell curve - peak in middle
        middle = total_duration / 2
        intensity = math.exp(-0.5 * ((day_offset - middle) / (total_duration / 4)) ** 2)
        return max(0.5, intensity)

    def get_food_trend_multiplier(self, date, trend_data, total_months):
        """Calculate food trend multiplier based on pattern"""
        pattern = trend_data['pattern']
        intensity = trend_data['intensity']

        # Days since start
        days_passed = (timezone.now().date() - date).days
        progress = days_passed / (total_months * 30)

        if pattern == 'rising':
            return intensity * (1 + progress)
        elif pattern == 'declining':
            return intensity * (2 - progress)
        elif pattern == 'viral':
            # Sharp peak then decline
            if progress < 0.3:
                return intensity * (1 + 3 * progress)
            else:
                return intensity * (2.9 - 2 * progress)
        elif pattern == 'seasonal':
            # Cyclical pattern
            return intensity * (1 + 0.5 * math.sin(progress * 4 * math.pi))
        else:  # stable
            return intensity

    def get_crisis_impact(self, day_offset, total_duration, base_impact):
        """Calculate crisis impact over time"""
        # Gradual onset, sustained impact, gradual recovery
        if day_offset < total_duration * 0.2:
            # Onset phase
            return 1.0 - (base_impact * day_offset / (total_duration * 0.2))
        elif day_offset < total_duration * 0.8:
            # Sustained impact
            return base_impact
        else:
            # Recovery phase
            recovery_progress = (day_offset - total_duration * 0.8) / (total_duration * 0.2)
            return base_impact + (1.0 - base_impact) * recovery_progress

    def select_seasonal_food(self, foods, season):
        """Select food based on seasonal preferences"""
        # Simple heuristic based on food names
        seasonal_preferences = {
            'summer': ['nước', 'kem', 'sinh tố', 'chè', 'trà'],
            'winter': ['phở', 'bún', 'lẩu', 'súp', 'nóng'],
            'spring': ['gỏi', 'salad', 'nem', 'cuốn'],
            'autumn': ['cơm', 'thịt', 'nướng', 'tôm']
        }

        preferred_keywords = seasonal_preferences.get(season, [])

        # Try to find seasonal foods first
        seasonal_foods = []
        for food in foods:
            for keyword in preferred_keywords:
                if keyword.lower() in food.name.lower():
                    seasonal_foods.append(food)
                    break

        if seasonal_foods:
            return random.choice(seasonal_foods)
        else:
            return random.choice(foods)

    def get_order_status_for_type(self, order_type):
        """Get appropriate order status based on order type"""
        # Different success rates for different scenarios
        success_rates = {
            'seasonal': 0.88,
            'promotional': 0.92,  # Higher success during promotions
            'lifecycle': 0.85,
            'trending': 0.90,
            'crisis': 0.75,  # Lower success during crisis
            'regular': 0.87
        }

        success_rate = success_rates.get(order_type, 0.87)

        if random.random() < success_rate:
            return OrderStatus.objects.get(name='DELIVERED')
        else:
            # Failed orders
            failed_statuses = ['CANCELLED']
            status_name = random.choice(failed_statuses)
            return OrderStatus.objects.get(name=status_name)

    def generate_time_for_date(self, order_date):
        """Generate realistic time for order"""
        hour = random.choices(
            [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22],
            weights=[5, 8, 15, 20, 18, 10, 8, 10, 12, 18, 15, 10, 8, 5]
        )[0]

        minute = random.randint(0, 59)
        return timezone.make_aware(
            datetime.combine(order_date, time(hour, minute))
        )

    def date_range(self, start_date, end_date):
        """Generate date range"""
        for n in range(int((end_date - start_date).days)):
            yield start_date + timedelta(n)

    def print_advanced_statistics(self):
        """Print advanced analytics statistics"""
        self.stdout.write('\n🧠 ADVANCED ANALYTICS STATISTICS')
        self.stdout.write('=' * 60)

        # Order type analysis
        self.stdout.write('📊 Order Types Analysis:')

        type_patterns = ['SEASONAL', 'PROMOTIONAL', 'LIFECYCLE', 'TRENDING', 'CRISIS']
        for pattern in type_patterns:
            count = Order.objects.filter(order_code__startswith=pattern).count()
            if count > 0:
                self.stdout.write(f'   - {pattern.title()}: {count:,} orders')

        # Customer lifecycle distribution
        self.stdout.write('\n👥 Customer Lifecycle Distribution:')
        for stage, customers in self.group_customers_by_stage().items():
            self.stdout.write(f'   - {stage.title()}: {len(customers)} customers')

        # Food trend analysis
        self.stdout.write('\n📈 Food Trend Patterns:')
        trend_counts = {}
        for food_id, trend_data in self.food_trends.items():
            pattern = trend_data['pattern']
            trend_counts[pattern] = trend_counts.get(pattern, 0) + 1

        for pattern, count in trend_counts.items():
            self.stdout.write(f'   - {pattern.title()}: {count} foods')

        # Time-based patterns
        recent_orders = Order.objects.filter(
            created_at__gte=timezone.now() - timedelta(days=30)
        )

        self.stdout.write('\n⏰ Recent Patterns (Last 30 Days):')
        self.stdout.write(f'   - Total Orders: {recent_orders.count():,}')
        self.stdout.write(f'   - Average Daily: {recent_orders.count() / 30:.1f}')

        # Revenue impact
        total_revenue = recent_orders.filter(status__name='DELIVERED').aggregate(
            total=models.Sum('total_amount')
        )['total'] or 0

        self.stdout.write(f'   - Revenue Generated: {total_revenue:,.0f} VND')

        self.stdout.write('=' * 60)

    def group_customers_by_stage(self):
        """Group customers by lifecycle stage"""
        stages = {'new': [], 'growing': [], 'loyal': [], 'declining': [], 'dormant': []}

        for customer_id, stage in self.customer_lifecycle_stages.items():
            if stage in stages:
                stages[stage].append(customer_id)

        return stages