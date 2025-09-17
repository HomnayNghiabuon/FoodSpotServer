"""
Complete analytics environment setup - Runs all data generation commands
Creates comprehensive test environment for statistics and reporting features
"""

from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.db import transaction
from django.utils import timezone
import io
import sys

from foodspots.models import *


class Command(BaseCommand):
    help = 'Setup complete analytics environment with comprehensive test data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--profile',
            type=str,
            choices=['minimal', 'standard', 'comprehensive', 'demo'],
            default='standard',
            help='Data generation profile'
        )
        parser.add_argument(
            '--skip-existing',
            action='store_true',
            help='Skip generation if data already exists'
        )
        parser.add_argument(
            '--clear-all',
            action='store_true',
            help='Clear all existing data before generation'
        )

    def handle(self, *args, **options):
        profile = options['profile']
        skip_existing = options['skip_existing']
        clear_all = options['clear_all']

        self.stdout.write(self.style.SUCCESS('[SETUP] Setting up analytics environment...'))
        self.stdout.write(f'[PROFILE] {profile.upper()}')

        # Check existing data
        if skip_existing and self.has_sufficient_data():
            self.stdout.write(self.style.WARNING('[WARNING] Sufficient data exists. Skipping generation.'))
            return

        # Clear data if requested
        if clear_all:
            self.clear_all_data()

        # Get profile settings
        settings = self.get_profile_settings(profile)

        try:
            # Step 1: Basic statistics data
            self.run_command_step(
                'Basic Statistics Data',
                'load_statistics_data',
                {
                    'days': settings['days'],
                    'orders_per_day': settings['orders_per_day'],
                    'restaurants': settings['restaurants'],
                    'new_customers': settings['new_customers']
                }
            )

            # Step 2: Advanced analytics scenarios
            if settings['include_advanced']:
                self.run_command_step(
                    'Advanced Analytics',
                    'load_advanced_analytics',
                    {
                        'scenario': 'all',
                        'months': settings['advanced_months'],
                        'intensity': settings['advanced_intensity']
                    }
                )

            # Step 3: Current day dashboard data
            if settings['include_dashboard']:
                self.run_command_step(
                    'Dashboard Data',
                    'generate_dashboard_data',
                    {
                        'mode': 'current',
                        'hours': 24,
                        'intensity': settings['dashboard_intensity']
                    }
                )

            # Step 4: Business day simulation
            if settings['include_simulation']:
                self.run_command_step(
                    'Business Simulation',
                    'generate_dashboard_data',
                    {
                        'mode': 'simulation',
                        'intensity': settings['dashboard_intensity']
                    }
                )

            # Final statistics
            self.print_environment_summary()

        except Exception as e:
            self.stdout.write(self.style.ERROR(f'[ERROR] Error during setup: {str(e)}'))
            raise

        self.stdout.write(self.style.SUCCESS('[SUCCESS] Analytics environment setup completed!'))
        self.print_usage_instructions()

    def get_profile_settings(self, profile):
        """Get settings for different profiles"""
        profiles = {
            'minimal': {
                'days': 30,
                'orders_per_day': 20,
                'restaurants': 2,
                'new_customers': 50,
                'include_advanced': False,
                'include_dashboard': True,
                'include_simulation': False,
                'advanced_months': 3,
                'advanced_intensity': 0.5,
                'dashboard_intensity': 'low'
            },
            'standard': {
                'days': 90,
                'orders_per_day': 50,
                'restaurants': 5,
                'new_customers': 200,
                'include_advanced': True,
                'include_dashboard': True,
                'include_simulation': True,
                'advanced_months': 6,
                'advanced_intensity': 1.0,
                'dashboard_intensity': 'medium'
            },
            'comprehensive': {
                'days': 180,
                'orders_per_day': 80,
                'restaurants': 10,
                'new_customers': 500,
                'include_advanced': True,
                'include_dashboard': True,
                'include_simulation': True,
                'advanced_months': 12,
                'advanced_intensity': 1.5,
                'dashboard_intensity': 'high'
            },
            'demo': {
                'days': 60,
                'orders_per_day': 100,
                'restaurants': 3,
                'new_customers': 150,
                'include_advanced': True,
                'include_dashboard': True,
                'include_simulation': True,
                'advanced_months': 6,
                'advanced_intensity': 1.2,
                'dashboard_intensity': 'peak'
            }
        }

        return profiles.get(profile, profiles['standard'])

    def has_sufficient_data(self):
        """Check if sufficient data exists"""
        order_count = Order.objects.count()
        customer_count = User.objects.filter(role__name='CUSTOMER').count()
        restaurant_count = Restaurant.objects.count()

        thresholds = {
            'orders': 100,
            'customers': 20,
            'restaurants': 1
        }

        return (order_count >= thresholds['orders'] and
                customer_count >= thresholds['customers'] and
                restaurant_count >= thresholds['restaurants'])

    def clear_all_data(self):
        """Clear all analytics-related data"""
        self.stdout.write('🧹 Clearing existing analytics data...')

        with transaction.atomic():
            # Clear in correct order to avoid foreign key constraints
            FoodRating.objects.all().delete()
            OrderDetail.objects.all().delete()
            Order.objects.all().delete()

            # Clear some user data but keep restaurants and foods
            User.objects.filter(role__name='CUSTOMER').delete()

        self.stdout.write(self.style.SUCCESS('   ✅ Data cleared'))

    def run_command_step(self, step_name, command_name, options):
        """Run a management command step with progress tracking"""
        self.stdout.write(f'\n📊 {step_name}...')

        # Capture command output
        old_stdout = sys.stdout
        sys.stdout = captured_output = io.StringIO()

        try:
            call_command(command_name, **options)
            output = captured_output.getvalue()

            # Restore stdout
            sys.stdout = old_stdout

            # Show summary of output
            lines = output.strip().split('\n')
            if lines:
                # Show last few meaningful lines
                summary_lines = [line for line in lines[-5:] if line.strip() and not line.startswith(' ')]
                for line in summary_lines[-2:]:
                    self.stdout.write(f'   {line}')

            self.stdout.write(self.style.SUCCESS(f'   ✅ {step_name} completed'))

        except Exception as e:
            sys.stdout = old_stdout
            self.stdout.write(self.style.ERROR(f'   ❌ {step_name} failed: {str(e)}'))
            raise

    def print_environment_summary(self):
        """Print comprehensive environment summary"""
        self.stdout.write('\n📈 ANALYTICS ENVIRONMENT SUMMARY')
        self.stdout.write('=' * 60)

        # Basic metrics
        total_orders = Order.objects.count()
        total_customers = User.objects.filter(role__name='CUSTOMER').count()
        total_restaurants = Restaurant.objects.count()
        total_foods = Food.objects.count()
        total_ratings = FoodRating.objects.count()

        self.stdout.write('📊 Data Volume:')
        self.stdout.write(f'   - Orders: {total_orders:,}')
        self.stdout.write(f'   - Customers: {total_customers:,}')
        self.stdout.write(f'   - Restaurants: {total_restaurants:,}')
        self.stdout.write(f'   - Foods: {total_foods:,}')
        self.stdout.write(f'   - Ratings: {total_ratings:,}')

        # Time range
        if total_orders > 0:
            first_order = Order.objects.order_by('created_at').first()
            last_order = Order.objects.order_by('-created_at').first()

            self.stdout.write('\n📅 Time Coverage:')
            self.stdout.write(f'   - From: {first_order.created_at.strftime("%Y-%m-%d %H:%M")}')
            self.stdout.write(f'   - To: {last_order.created_at.strftime("%Y-%m-%d %H:%M")}')
            self.stdout.write(f'   - Days: {(last_order.created_at.date() - first_order.created_at.date()).days}')

        # Revenue metrics
        delivered_orders = Order.objects.filter(status__name='DELIVERED')
        total_revenue = delivered_orders.aggregate(
            total=models.Sum('total_amount')
        )['total'] or 0

        self.stdout.write('\n💰 Revenue Metrics:')
        self.stdout.write(f'   - Total Revenue: {total_revenue:,.0f} VND')
        self.stdout.write(f'   - Delivered Orders: {delivered_orders.count():,}')
        self.stdout.write(f'   - Success Rate: {(delivered_orders.count()/total_orders*100):.1f}%' if total_orders > 0 else '   - Success Rate: 0%')

        # Current day activity
        today = timezone.now().date()
        today_orders = Order.objects.filter(created_at__date=today).count()

        self.stdout.write('\n📊 Today\'s Activity:')
        self.stdout.write(f'   - Orders Today: {today_orders:,}')

        # Active orders
        active_orders = Order.objects.filter(
            status__name__in=['PENDING', 'CONFIRMED', 'PREPARING', 'READY', 'DELIVERING']
        ).count()

        self.stdout.write(f'   - Active Orders: {active_orders:,}')

        # Data quality indicators
        self.stdout.write('\n🎯 Data Quality:')

        # Peak hour distribution
        peak_hours = [11, 12, 13, 18, 19, 20]
        peak_orders = Order.objects.filter(created_at__hour__in=peak_hours).count()
        peak_percentage = (peak_orders / total_orders * 100) if total_orders > 0 else 0
        self.stdout.write(f'   - Peak Hour Orders: {peak_percentage:.1f}%')

        # Rating coverage
        rated_orders = Order.objects.filter(ratings__isnull=False).distinct().count()
        rating_coverage = (rated_orders / delivered_orders.count() * 100) if delivered_orders.count() > 0 else 0
        self.stdout.write(f'   - Rating Coverage: {rating_coverage:.1f}%')

        # Advanced scenarios
        advanced_patterns = ['SEASONAL', 'PROMOTIONAL', 'TRENDING', 'CRISIS']
        advanced_orders = 0

        for pattern in advanced_patterns:
            count = Order.objects.filter(order_code__startswith=pattern).count()
            advanced_orders += count

        self.stdout.write(f'   - Advanced Scenarios: {advanced_orders:,} orders')

        self.stdout.write('=' * 60)

    def print_usage_instructions(self):
        """Print usage instructions for the analytics environment"""
        self.stdout.write('\n🎯 USAGE INSTRUCTIONS')
        self.stdout.write('=' * 50)

        self.stdout.write('📊 Available Statistics Endpoints:')
        endpoints = [
            ('Overview Statistics', '/api/orders/overview_statistics/'),
            ('Revenue Analytics', '/api/orders/revenue_analytics/'),
            ('Food Analytics', '/api/orders/food_analytics/'),
            ('Customer Analytics', '/api/orders/customer_analytics/'),
            ('Operational Analytics', '/api/orders/operational_analytics/'),
            ('Financial Summary', '/api/orders/financial_summary/'),
            ('Export Reports', '/api/orders/export_report/')
        ]

        for name, endpoint in endpoints:
            self.stdout.write(f'   - {name}: {endpoint}')

        self.stdout.write('\n📈 Example API Calls:')
        examples = [
            'GET /api/orders/overview_statistics/?period_type=last_30_days',
            'GET /api/orders/revenue_analytics/?group_by=week&period_type=this_month',
            'GET /api/orders/food_analytics/?start_date=2025-09-01&end_date=2025-09-17',
            'GET /api/orders/export_report/?report_type=overview&format=csv'
        ]

        for example in examples:
            self.stdout.write(f'   {example}')

        self.stdout.write('\n🔄 Data Refresh Commands:')
        refresh_commands = [
            'python manage.py generate_dashboard_data --mode=live --live-duration=300',
            'python manage.py load_advanced_analytics --scenario=promotional',
            'python manage.py load_statistics_data --days=30 --orders-per-day=100'
        ]

        for command in refresh_commands:
            self.stdout.write(f'   {command}')

        self.stdout.write('\n📋 Profile Recommendations:')
        recommendations = [
            'minimal: For development and testing',
            'standard: For demo and presentation',
            'comprehensive: For stress testing and performance',
            'demo: For showcasing features to clients'
        ]

        for rec in recommendations:
            self.stdout.write(f'   - {rec}')

        self.stdout.write('=' * 50)