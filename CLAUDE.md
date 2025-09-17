# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview
This is a Django REST API for a food delivery application called FoodspotServer. The system handles restaurant management, food ordering, cart functionality, and user management with role-based access control.

## Development Environment Setup
- Python Django project using virtual environment in `myenv/`
- MySQL database (configured via environment variables in `.env`)
- Cloudinary for image storage
- JWT authentication with django-rest-framework-simplejwt

## Key Commands

### Database Management
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```

### Development Server
```bash
python manage.py runserver
```

### Testing
```bash
python manage.py test
```

## Architecture Overview

### Core Models and Relationships
The application follows a structured food delivery model:

**User Management:**
- `User` (custom AbstractUser) with roles (Customer, Restaurant Owner, Admin)
- `Role` model for role-based permissions
- `DeliveryInformation` for user addresses

**Restaurant System:**
- `Restaurant` (one-to-one with User owner)
- `Branch` (multiple branches per restaurant)
- `FoodCategory` for food classification
- `Food` with customization support

**Food Customization:**
- `FoodCustomization` (e.g., size, toppings)
- `CustomizationOption` (specific options within customizations)
- `CustomerChoiceFoodCustomization` (tracks user selections)

**Cart System:**
- `Cart` (one per user)
- `SubCart` (one per restaurant within a cart)
- `SubCartItem` (individual food items with customizations)

**Order Management:**
- `Order` with delivery information and payment details
- `OrderDetail` (snapshot of food items at order time)
- `OrderStatus` (workflow states: PENDING → CONFIRMED → PREPARING → READY → DELIVERING → DELIVERED)
- `FoodRating` for post-delivery feedback

### API Structure
- RESTful API using Django REST Framework
- JWT token authentication (access + refresh tokens)
- ViewSets for CRUD operations on all models
- Custom business logic endpoints for cart management, order processing, search, and statistics
- Role-based permissions using custom permission classes

### Key Configuration
- Custom user model: `AUTH_USER_MODEL = 'foodspots.User'`
- Cloudinary integration for file uploads
- CORS enabled for frontend integration
- OAuth2 provider configured for third-party authentication
- Vietnamese localization (vi-VN, Asia/Ho_Chi_Minh timezone)

## Important Business Logic
- Users can only have one cart, but multiple subcarts (one per restaurant)
- Order details store food information as snapshots to handle menu changes
- Restaurant owners can only manage their own restaurant and orders
- Order status follows a strict workflow with validation
- Cart items automatically group by restaurant for ordering

## Enhanced Statistics & Analytics System
The application includes a comprehensive statistics and reporting system for restaurant owners:

**Statistics Service:**
- `foodspots/statistics.py` - Core analytics service with business intelligence calculations
- Comprehensive metrics: revenue, customer behavior, food performance, operational efficiency
- Time-based analytics with flexible period filtering (day/week/month)
- Performance optimized with database indexes and query optimization

**Statistics API Endpoints:**
- `/api/orders/overview_statistics/` - Dashboard overview with KPIs
- `/api/orders/revenue_analytics/` - Detailed revenue analysis with time series
- `/api/orders/food_analytics/` - Food performance and sales analytics
- `/api/orders/customer_analytics/` - Customer segmentation and behavior analysis
- `/api/orders/operational_analytics/` - Operational efficiency metrics
- `/api/orders/financial_summary/` - Comprehensive financial reporting
- `/api/orders/export_report/` - Data export in CSV/JSON formats

**Performance Features:**
- Multi-level caching (5-30 minutes based on endpoint)
- Database indexes for query optimization
- Efficient aggregation queries
- Export functionality for business reporting

## File Structure
- `FoodspotServer/settings.py` - Main Django configuration
- `foodspots/` - Main application with models, views, serializers
- `foodspots/models.py` - All database models with performance indexes
- `foodspots/views.py` - API views, business logic, and statistics endpoints
- `foodspots/statistics.py` - Analytics service for business intelligence
- `foodspots/urls.py` - URL routing and API endpoints
- `foodspots/permissions.py` - Custom permission classes
- `foodspots/serializers.py` - DRF serializers for API responses
- `foodspots/STATISTICS_API.md` - Comprehensive API documentation for statistics