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

## File Structure
- `FoodspotServer/settings.py` - Main Django configuration
- `foodspots/` - Main application with models, views, serializers
- `foodspots/models.py` - All database models
- `foodspots/views.py` - API views and business logic
- `foodspots/urls.py` - URL routing and API endpoints
- `foodspots/permissions.py` - Custom permission classes
- `foodspots/serializers.py` - DRF serializers for API responses