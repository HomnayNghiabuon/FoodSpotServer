# Restaurant Statistics API Documentation

## Overview
The enhanced statistics system provides comprehensive analytics and reporting for restaurant owners. The API includes multiple endpoints covering different aspects of business analytics.

## Authentication
All statistics endpoints require restaurant owner authentication. Users must have:
- Valid authentication token
- Role: `RESTAURANT_OWNER`
- Associated restaurant in the system

## Base URL
All endpoints are under: `/api/orders/`

## Endpoints

### 1. Overview Statistics
**GET** `/api/orders/overview_statistics/`

Provides dashboard-level overview metrics for restaurant owners.

**Parameters:**
- `period_type` (optional): `today`, `yesterday`, `this_week`, `last_week`, `this_month`, `last_month`, `last_7_days`, `last_30_days` (default)
- `date` (optional): Specific date in YYYY-MM-DD format
- `start_date` & `end_date` (optional): Date range in YYYY-MM-DD format

**Response Example:**
```json
{
  "overview": {
    "total_orders": 125,
    "delivered_orders": 118,
    "total_revenue": 15750000.0,
    "avg_order_value": 133559.32,
    "unique_customers": 85,
    "repeat_customers": 22,
    "completion_rate": 94.4,
    "revenue_growth": 12.5,
    "orders_growth": 8.3
  },
  "status_breakdown": [
    {"status__name": "DELIVERED", "count": 118},
    {"status__name": "PENDING", "count": 4},
    {"status__name": "CANCELLED", "count": 3}
  ],
  "period": {
    "start_date": "2025-08-18",
    "end_date": "2025-09-17",
    "type": "last_30_days"
  }
}
```

### 2. Revenue Analytics
**GET** `/api/orders/revenue_analytics/`

Detailed revenue analysis with time series data and breakdowns.

**Parameters:**
- `period_type` (optional): Same as overview
- `group_by` (optional): `day`, `week`, `month` (default: `day`)
- Date parameters: Same as overview

**Response Example:**
```json
{
  "time_series": [
    {
      "period": "2025-09-15",
      "revenue": 890000.0,
      "orders_count": 8,
      "avg_order_value": 111250.0
    }
  ],
  "payment_breakdown": [
    {
      "payment_method": "CASH",
      "revenue": 8950000.0,
      "count": 72,
      "percentage": 56.8
    }
  ],
  "hourly_revenue": [
    {
      "hour": 12,
      "revenue": 2150000.0,
      "orders_count": 18
    }
  ]
}
```

### 3. Food Analytics
**GET** `/api/orders/food_analytics/`

Analysis of food performance, best sellers, and underperforming items.

**Parameters:**
- Standard period parameters

**Response Example:**
```json
{
  "top_foods": [
    {
      "food_name": "Phở Bò Tái",
      "total_quantity": 45,
      "total_revenue": 2250000.0,
      "order_count": 32,
      "avg_price_per_unit": 50000.0
    }
  ],
  "low_performing": [
    {
      "food_name": "Bánh Xèo Đặc Biệt",
      "sales_count": 2,
      "total_revenue": 160000.0,
      "base_price": 80000.0,
      "is_available": true
    }
  ]
}
```

### 4. Customer Analytics
**GET** `/api/orders/customer_analytics/`

Customer behavior analysis, segmentation, and acquisition trends.

**Parameters:**
- Standard period parameters

**Response Example:**
```json
{
  "customer_segmentation": {
    "new_customers": 25,
    "returning_customers": 60,
    "vip_customers": 8,
    "total_customers": 85
  },
  "top_customers": [
    {
      "customer_id": 15,
      "total_orders": 12,
      "total_spent": 1850000.0,
      "avg_order_value": 154166.67,
      "first_order": "2025-08-20T10:30:00",
      "last_order": "2025-09-15T14:22:00"
    }
  ],
  "acquisition_trend": [
    {
      "date": "2025-09-15",
      "new_customers": 3
    }
  ]
}
```

### 5. Operational Analytics
**GET** `/api/orders/operational_analytics/`

Operational efficiency metrics, peak hours, and performance indicators.

**Parameters:**
- Standard period parameters

**Response Example:**
```json
{
  "order_funnel": {
    "PENDING": 4,
    "CONFIRMED": 8,
    "PREPARING": 12,
    "DELIVERED": 118,
    "CANCELLED": 3
  },
  "peak_hours": [
    {
      "hour": 12,
      "order_count": 28,
      "percentage": 22.4
    }
  ],
  "daily_performance": [
    {
      "day_of_week": 2,
      "day_name": "Monday",
      "order_count": 18,
      "revenue": 2250000.0
    }
  ],
  "efficiency_metrics": {
    "cancellation_rate": 2.4,
    "total_cancelled": 3,
    "completion_rate": 94.4
  }
}
```

### 6. Financial Summary
**GET** `/api/orders/financial_summary/`

Comprehensive financial overview with revenue breakdowns.

**Parameters:**
- Standard period parameters

**Response Example:**
```json
{
  "financial_summary": {
    "total_revenue": 15750000.0,
    "food_revenue": 14250000.0,
    "delivery_revenue": 1500000.0,
    "average_order_value": 133559.32,
    "total_orders": 118
  },
  "monthly_trend": [
    {
      "month": "2025-08",
      "revenue": 12500000.0,
      "orders": 95
    }
  ]
}
```

### 7. Export Reports
**GET** `/api/orders/export_report/`

Export statistics data in CSV or JSON format.

**Parameters:**
- `report_type` (required): `overview`, `revenue`, `food`, `customer`, `operational`, `financial`
- `format` (optional): `json` (default), `csv`
- Standard period parameters

**Response:**
Returns a downloadable file with the requested format.

## Caching
All endpoints include intelligent caching:
- Overview statistics: 5 minutes
- Revenue analytics: 10 minutes
- Food analytics: 15 minutes
- Customer analytics: 10 minutes
- Operational analytics: 15 minutes
- Financial summary: 30 minutes

## Performance Optimizations
1. **Database Indexes**: Optimized queries with proper indexing
2. **Query Optimization**: Efficient aggregations and joins
3. **Caching**: Redis-based caching for frequently accessed data
4. **Pagination**: Large datasets are paginated automatically
5. **Select Related**: Optimized ORM queries to reduce database hits

## Error Handling
All endpoints return standardized error responses:

```json
{
  "error": "Error message in Vietnamese",
  "status": 400
}
```

Common error codes:
- `403`: Insufficient permissions (not a restaurant owner)
- `404`: Restaurant not found
- `400`: Invalid parameters
- `500`: Server error during calculation

## Usage Examples

### Get last 7 days overview:
```
GET /api/orders/overview_statistics/?period_type=last_7_days
```

### Get revenue by week for current month:
```
GET /api/orders/revenue_analytics/?period_type=this_month&group_by=week
```

### Export food analytics as CSV:
```
GET /api/orders/export_report/?report_type=food&format=csv&period_type=last_30_days
```

### Custom date range:
```
GET /api/orders/customer_analytics/?start_date=2025-09-01&end_date=2025-09-15
```

## Legacy Endpoints
For backward compatibility:
- `/api/orders/statistics/` → redirects to `overview_statistics`
- `/api/orders/revenue/` → redirects to `revenue_analytics`

## Frontend Integration
The API is designed to support modern dashboard interfaces with:
- Real-time data updates
- Interactive charts and graphs
- Exportable reports
- Mobile-responsive displays
- Customizable date ranges

## Best Practices
1. Use appropriate caching headers for better performance
2. Implement proper error handling in frontend applications
3. Use specific date ranges when possible to improve query performance
4. Consider using WebSocket connections for real-time updates
5. Implement proper loading states for better UX