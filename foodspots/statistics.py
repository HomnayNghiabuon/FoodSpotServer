"""
Statistics service for restaurant analytics and reporting
"""

from django.db import models
from django.db.models import Count, Sum, Avg, Q, F, Value
from django.db.models.functions import Extract, TruncDate, TruncWeek, TruncMonth, Coalesce
from datetime import datetime, date, timedelta
from decimal import Decimal
from .models import *


class RestaurantStatistics:
    """Service class for restaurant statistics and analytics"""

    def __init__(self, restaurant):
        self.restaurant = restaurant

    def _get_date_range(self, period_type, date_param=None, start_date=None, end_date=None):
        """Helper method to get date range for filtering"""
        today = date.today()

        if date_param:
            return datetime.strptime(date_param, '%Y-%m-%d').date(), datetime.strptime(date_param, '%Y-%m-%d').date()
        elif start_date and end_date:
            return datetime.strptime(start_date, '%Y-%m-%d').date(), datetime.strptime(end_date, '%Y-%m-%d').date()
        elif period_type == 'today':
            return today, today
        elif period_type == 'yesterday':
            yesterday = today - timedelta(days=1)
            return yesterday, yesterday
        elif period_type == 'this_week':
            start = today - timedelta(days=today.weekday())
            return start, today
        elif period_type == 'last_week':
            start = today - timedelta(days=today.weekday() + 7)
            end = start + timedelta(days=6)
            return start, end
        elif period_type == 'this_month':
            start = today.replace(day=1)
            return start, today
        elif period_type == 'last_month':
            last_month = today.replace(day=1) - timedelta(days=1)
            start = last_month.replace(day=1)
            return start, last_month
        elif period_type == 'last_7_days':
            start = today - timedelta(days=6)
            return start, today
        elif period_type == 'last_30_days':
            start = today - timedelta(days=29)
            return start, today
        else:
            # Default to last 30 days
            start = today - timedelta(days=29)
            return start, today

    def get_overview_stats(self, period_type='last_30_days', **kwargs):
        """Get overview statistics for dashboard"""
        start_date, end_date = self._get_date_range(period_type, **kwargs)

        orders = Order.objects.filter(
            restaurant=self.restaurant,
            created_at__date__range=[start_date, end_date]
        )

        delivered_orders = orders.filter(status__name='DELIVERED')

        # Basic metrics
        total_orders = orders.count()
        delivered_count = delivered_orders.count()
        total_revenue = delivered_orders.aggregate(
            total=Coalesce(Sum('total_amount'), Value(0))
        )['total']

        # Order status breakdown
        status_breakdown = orders.values('status__name').annotate(
            count=Count('id')
        ).order_by('-count')

        # Average order value
        avg_order_value = delivered_orders.aggregate(
            avg=Coalesce(Avg('total_amount'), Value(0))
        )['avg']

        # Customer metrics
        unique_customers = orders.values('customer').distinct().count()
        repeat_customers = orders.values('customer').annotate(
            order_count=Count('id')
        ).filter(order_count__gt=1).count()

        # Growth comparison (previous period)
        prev_start = start_date - timedelta(days=(end_date - start_date).days + 1)
        prev_end = start_date - timedelta(days=1)

        prev_orders = Order.objects.filter(
            restaurant=self.restaurant,
            created_at__date__range=[prev_start, prev_end]
        )
        prev_revenue = prev_orders.filter(status__name='DELIVERED').aggregate(
            total=Coalesce(Sum('total_amount'), Value(0))
        )['total']

        revenue_growth = 0
        orders_growth = 0
        if prev_orders.count() > 0:
            orders_growth = ((total_orders - prev_orders.count()) / prev_orders.count()) * 100
        if prev_revenue > 0:
            revenue_growth = ((float(total_revenue) - float(prev_revenue)) / float(prev_revenue)) * 100

        return {
            'overview': {
                'total_orders': total_orders,
                'delivered_orders': delivered_count,
                'total_revenue': float(total_revenue),
                'avg_order_value': float(avg_order_value),
                'unique_customers': unique_customers,
                'repeat_customers': repeat_customers,
                'completion_rate': round((delivered_count / total_orders * 100) if total_orders > 0 else 0, 2),
                'revenue_growth': round(revenue_growth, 2),
                'orders_growth': round(orders_growth, 2)
            },
            'status_breakdown': list(status_breakdown),
            'period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'type': period_type
            }
        }

    def get_revenue_analytics(self, period_type='last_30_days', group_by='day', **kwargs):
        """Get detailed revenue analytics with time series data"""
        start_date, end_date = self._get_date_range(period_type, **kwargs)

        orders = Order.objects.filter(
            restaurant=self.restaurant,
            status__name='DELIVERED',
            created_at__date__range=[start_date, end_date]
        )

        # Time series data
        if group_by == 'day':
            trunc_func = TruncDate('created_at')
        elif group_by == 'week':
            trunc_func = TruncWeek('created_at')
        elif group_by == 'month':
            trunc_func = TruncMonth('created_at')
        else:
            trunc_func = TruncDate('created_at')

        time_series = orders.annotate(
            period=trunc_func
        ).values('period').annotate(
            revenue=Sum('total_amount'),
            orders_count=Count('id'),
            avg_order_value=Avg('total_amount')
        ).order_by('period')

        # Revenue by payment method
        payment_breakdown = orders.values('payment_method').annotate(
            revenue=Sum('total_amount'),
            count=Count('id')
        ).order_by('-revenue')

        # Revenue by time of day (hours)
        hourly_revenue = orders.annotate(
            hour=Extract('created_at', 'hour')
        ).values('hour').annotate(
            revenue=Sum('total_amount'),
            orders_count=Count('id')
        ).order_by('hour')

        return {
            'time_series': [
                {
                    'period': item['period'].isoformat() if hasattr(item['period'], 'isoformat') else str(item['period']),
                    'revenue': float(item['revenue']),
                    'orders_count': item['orders_count'],
                    'avg_order_value': float(item['avg_order_value'])
                }
                for item in time_series
            ],
            'payment_breakdown': [
                {
                    'payment_method': item['payment_method'],
                    'revenue': float(item['revenue']),
                    'count': item['count'],
                    'percentage': round((float(item['revenue']) / float(orders.aggregate(Sum('total_amount'))['total_amount__sum'] or 1)) * 100, 2)
                }
                for item in payment_breakdown
            ],
            'hourly_revenue': [
                {
                    'hour': item['hour'],
                    'revenue': float(item['revenue']),
                    'orders_count': item['orders_count']
                }
                for item in hourly_revenue
            ],
            'group_by': group_by,
            'period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat()
            }
        }

    def get_food_analytics(self, period_type='last_30_days', **kwargs):
        """Get food performance analytics"""
        start_date, end_date = self._get_date_range(period_type, **kwargs)

        # Top selling foods
        top_foods = OrderDetail.objects.filter(
            order__restaurant=self.restaurant,
            order__status__name='DELIVERED',
            order__created_at__date__range=[start_date, end_date]
        ).values('food_name').annotate(
            total_quantity=Sum('quantity'),
            total_revenue=Sum('subtotal'),
            order_count=Count('order', distinct=True)
        ).order_by('-total_quantity')[:10]

        # Food category performance
        category_performance = OrderDetail.objects.filter(
            order__restaurant=self.restaurant,
            order__status__name='DELIVERED',
            order__created_at__date__range=[start_date, end_date]
        ).values(
            category_name=F('order__details__food_name')  # This would need adjustment based on your food categorization
        ).annotate(
            total_quantity=Sum('quantity'),
            total_revenue=Sum('subtotal')
        ).order_by('-total_revenue')

        # Low performing foods (foods with low sales)
        low_performing = Food.objects.filter(
            restaurant=self.restaurant,
            is_available=True
        ).annotate(
            sales_count=Count(
                'orderdetail',
                filter=Q(
                    orderdetail__order__status__name='DELIVERED',
                    orderdetail__order__created_at__date__range=[start_date, end_date]
                )
            ),
            total_revenue=Sum(
                'orderdetail__subtotal',
                filter=Q(
                    orderdetail__order__status__name='DELIVERED',
                    orderdetail__order__created_at__date__range=[start_date, end_date]
                )
            )
        ).filter(sales_count__lt=5).order_by('sales_count')[:10]

        return {
            'top_foods': [
                {
                    'food_name': item['food_name'],
                    'total_quantity': item['total_quantity'],
                    'total_revenue': float(item['total_revenue']),
                    'order_count': item['order_count'],
                    'avg_price_per_unit': float(item['total_revenue'] / item['total_quantity']) if item['total_quantity'] > 0 else 0
                }
                for item in top_foods
            ],
            'low_performing': [
                {
                    'food_name': food.name,
                    'sales_count': food.sales_count,
                    'total_revenue': float(food.total_revenue or 0),
                    'base_price': float(food.base_price),
                    'is_available': food.is_available
                }
                for food in low_performing
            ],
            'period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat()
            }
        }

    def get_customer_analytics(self, period_type='last_30_days', **kwargs):
        """Get customer behavior analytics"""
        start_date, end_date = self._get_date_range(period_type, **kwargs)

        orders = Order.objects.filter(
            restaurant=self.restaurant,
            created_at__date__range=[start_date, end_date]
        )

        # Customer segmentation
        customer_stats = orders.values('customer').annotate(
            total_orders=Count('id'),
            total_spent=Sum('total_amount', filter=Q(status__name='DELIVERED')),
            avg_order_value=Avg('total_amount', filter=Q(status__name='DELIVERED')),
            first_order=models.Min('created_at'),
            last_order=models.Max('created_at')
        ).filter(total_spent__isnull=False)

        # Segment customers
        new_customers = customer_stats.filter(total_orders=1).count()
        returning_customers = customer_stats.filter(total_orders__gt=1).count()
        vip_customers = customer_stats.filter(total_spent__gt=1000000).count()  # VIP > 1M VND

        # Top customers
        top_customers = customer_stats.order_by('-total_spent')[:10]

        # Customer acquisition over time
        new_customer_trend = orders.filter(
            customer__orders__restaurant=self.restaurant
        ).annotate(
            customer_first_order=models.Min('customer__orders__created_at')
        ).filter(
            customer_first_order__date__range=[start_date, end_date]
        ).annotate(
            date=TruncDate('customer_first_order')
        ).values('date').annotate(
            new_customers=Count('customer', distinct=True)
        ).order_by('date')

        return {
            'customer_segmentation': {
                'new_customers': new_customers,
                'returning_customers': returning_customers,
                'vip_customers': vip_customers,
                'total_customers': new_customers + returning_customers
            },
            'top_customers': [
                {
                    'customer_id': item['customer'],
                    'total_orders': item['total_orders'],
                    'total_spent': float(item['total_spent']),
                    'avg_order_value': float(item['avg_order_value']),
                    'first_order': item['first_order'].isoformat(),
                    'last_order': item['last_order'].isoformat()
                }
                for item in top_customers
            ],
            'acquisition_trend': [
                {
                    'date': item['date'].isoformat(),
                    'new_customers': item['new_customers']
                }
                for item in new_customer_trend
            ],
            'period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat()
            }
        }

    def get_operational_analytics(self, period_type='last_30_days', **kwargs):
        """Get operational metrics and efficiency analytics"""
        start_date, end_date = self._get_date_range(period_type, **kwargs)

        orders = Order.objects.filter(
            restaurant=self.restaurant,
            created_at__date__range=[start_date, end_date]
        )

        # Order status funnel
        status_funnel = {}
        for status in OrderStatus.objects.all():
            status_funnel[status.name] = orders.filter(status=status).count()

        # Average preparation time (if we track confirmed_at and delivered_at)
        delivered_orders = orders.filter(
            status__name='DELIVERED',
            confirmed_at__isnull=False,
            delivered_at__isnull=False
        )

        # Peak hours analysis
        peak_hours = orders.annotate(
            hour=Extract('created_at', 'hour')
        ).values('hour').annotate(
            order_count=Count('id')
        ).order_by('-order_count')

        # Day of week performance
        daily_performance = orders.annotate(
            day_of_week=Extract('created_at', 'week_day')
        ).values('day_of_week').annotate(
            order_count=Count('id'),
            revenue=Sum('total_amount', filter=Q(status__name='DELIVERED'))
        ).order_by('day_of_week')

        # Order cancellation analysis
        cancelled_orders = orders.filter(status__name='CANCELLED')
        cancellation_rate = (cancelled_orders.count() / orders.count() * 100) if orders.count() > 0 else 0

        return {
            'order_funnel': status_funnel,
            'peak_hours': [
                {
                    'hour': item['hour'],
                    'order_count': item['order_count'],
                    'percentage': round((item['order_count'] / orders.count() * 100) if orders.count() > 0 else 0, 2)
                }
                for item in peak_hours
            ],
            'daily_performance': [
                {
                    'day_of_week': item['day_of_week'],
                    'day_name': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'][item['day_of_week'] - 2],  # Adjust for Django week_day
                    'order_count': item['order_count'],
                    'revenue': float(item['revenue'] or 0)
                }
                for item in daily_performance
            ],
            'efficiency_metrics': {
                'cancellation_rate': round(cancellation_rate, 2),
                'total_cancelled': cancelled_orders.count(),
                'completion_rate': round(((orders.filter(status__name='DELIVERED').count() / orders.count()) * 100) if orders.count() > 0 else 0, 2)
            },
            'period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat()
            }
        }

    def get_financial_summary(self, period_type='last_30_days', **kwargs):
        """Get comprehensive financial summary"""
        start_date, end_date = self._get_date_range(period_type, **kwargs)

        delivered_orders = Order.objects.filter(
            restaurant=self.restaurant,
            status__name='DELIVERED',
            created_at__date__range=[start_date, end_date]
        )

        # Revenue breakdown
        total_revenue = delivered_orders.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
        subtotal = delivered_orders.aggregate(Sum('subtotal'))['subtotal__sum'] or 0
        delivery_fees = delivered_orders.aggregate(Sum('delivery_fee'))['delivery_fee__sum'] or 0

        # Monthly comparison
        monthly_data = delivered_orders.annotate(
            month=TruncMonth('created_at')
        ).values('month').annotate(
            revenue=Sum('total_amount'),
            orders=Count('id')
        ).order_by('month')

        return {
            'financial_summary': {
                'total_revenue': float(total_revenue),
                'food_revenue': float(subtotal),
                'delivery_revenue': float(delivery_fees),
                'average_order_value': float(delivered_orders.aggregate(Avg('total_amount'))['total_amount__avg'] or 0),
                'total_orders': delivered_orders.count()
            },
            'monthly_trend': [
                {
                    'month': item['month'].strftime('%Y-%m'),
                    'revenue': float(item['revenue']),
                    'orders': item['orders']
                }
                for item in monthly_data
            ],
            'period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat()
            }
        }