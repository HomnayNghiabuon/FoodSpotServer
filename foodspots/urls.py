from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework.schemas import get_schema_view
from rest_framework.documentation import include_docs_urls
from . import views

# Schema view
schema_view = get_schema_view(
    title='Food Delivery API',
    description='API đầy đủ cho ứng dụng giao đồ ăn',
    version='1.0.0'
)

router = DefaultRouter()

# Core Models
router.register(r'users', views.UserViewSet)

# Restaurant & Food System
router.register(r'restaurants', views.RestaurantViewSet)
router.register(r'branches', views.BranchViewSet)
router.register(r'categories', views.FoodCategoryViewSet)
router.register(r'foods', views.FoodViewSet)

# Food Customization System
router.register(r'food-customizations', views.FoodCustomizationViewSet)
router.register(r'customization-options', views.CustomizationOptionViewSet)
router.register(r'branch-foods', views.BranchFoodViewSet)
router.register(r'customer-choices', views.CustomerChoiceFoodCustomizationViewSet, basename='customerchoice')

# Cart System (Hoàn chỉnh)
router.register(r'carts', views.CartViewSet, basename='cart')
router.register(r'subcarts', views.SubCartViewSet, basename='subcart')
router.register(r'cart-items', views.SubCartItemViewSet, basename='cartitem')

# Order System (Hoàn chỉnh)
router.register(r'orders', views.OrderViewSet, basename='order')
router.register(r'order-details', views.OrderDetailViewSet, basename='orderdetail')
router.register(r'order-statuses', views.OrderStatusViewSet)

# Rating & Address
router.register(r'ratings', views.FoodRatingViewSet, basename='rating')
router.register(r'addresses', views.DeliveryInformationViewSet, basename='address')
router.register(r'role', views.RoleViewSet, basename='role')
urlpatterns = [
    # API Root
    path('', views.index, name='api_root'),

    # OAuth2 Authentication
    path('api/auth/register/', views.UserRegistrationView.as_view(), name='user_register'),
    path('api/auth/logout/', views.UserLogoutView.as_view(), name='user_logout'),

    # Business Logic Endpoints - TODO: Implement these views
    # path('api/cart/add/', views.CartManagementView.as_view(), name='add_to_cart'),
    # path('api/orders/create/', views.OrderProcessingView.as_view(), name='create_order'),
    # path('api/search/', views.SearchView.as_view(), name='search'),

    # API endpoints (Hoàn chỉnh tất cả models)
    path('api/', include(router.urls)),

    # DRF Authentication UI
    path('api-auth/', include('rest_framework.urls', namespace='rest_framework')),

    # Documentation
    path('schema/', schema_view, name='api_schema'),
    path('docs/', include_docs_urls(title='Food Delivery API - Complete'), name='api_docs'),
]
