# foodspots/views.py - COMPLETE WITH ALL VIEWSETS AND PERMISSIONS
from rest_framework import viewsets, permissions, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.http import HttpResponse
from django.db import models
from django.contrib.auth import logout
from oauth2_provider.models import AccessToken
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.http import HttpResponse
import csv
import json
from datetime import datetime

from .models import *
from .serializers import *
from .statistics import RestaurantStatistics
# Import các permissions
from .permissions import (
    IsOwnerOrReadOnly, IsCustomerOrReadOnly, IsRestaurantOwnerOrReadOnly,
    IsAdminUser, IsCustomer, IsRestaurantOwner, CanViewOwnOrders,
    CanManageOwnRestaurant, CanRateDeliveredOrder, IsOwnerOfProfile,
    CanManageCart
)


def index(request):
    return HttpResponse("foodspots")


# ============ CORE MODELS ============

class RoleViewSet(viewsets.ReadOnlyModelViewSet):
    """API cho Role - chỉ đọc"""
    queryset = Role.objects.all()
    serializer_class = RoleSerializer

    def get_permissions(self):
        return [permissions.AllowAny()]


class OrderStatusViewSet(viewsets.ReadOnlyModelViewSet):
    """API cho OrderStatus - chỉ đọc"""
    queryset = OrderStatus.objects.all()
    serializer_class = OrderStatusSerializer

    def get_permissions(self):
        return [permissions.AllowAny()]


class UserViewSet(viewsets.ModelViewSet):
    """API cho User Profile"""
    queryset = User.objects.all()
    serializer_class = UserProfileSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['username', 'full_name', 'email']
    ordering = ['-date_joined']

    def get_permissions(self):
        if self.action in ['list']:
            # Chỉ admin mới xem list user
            permission_classes = [IsAdminUser]
        elif self.action in ['retrieve', 'update', 'partial_update']:
            permission_classes = [IsOwnerOfProfile]
        elif self.action == 'create':
            # Ai cũng có thể tạo tài khoản
            permission_classes = [permissions.AllowAny]
        else:
            permission_classes = [permissions.IsAuthenticated]

        return [permission() for permission in permission_classes]

    def get_queryset(self):
        user = self.request.user

        if not user.is_authenticated:
            return User.objects.none()

        # Admin xem tất cả
        if user.is_staff or (hasattr(user, 'role') and user.role and user.role.name == 'ADMIN'):
            return User.objects.all()

        # User chỉ xem profile của mình
        return User.objects.filter(id=user.id)

    @action(detail=False, methods=['get', 'patch'])
    def me(self, request):
        """Endpoint để user xem/sửa profile của mình"""
        if request.method == 'GET':
            serializer = self.get_serializer(request.user)
            return Response(serializer.data)

        elif request.method == 'PATCH':
            serializer = self.get_serializer(
                request.user,
                data=request.data,
                partial=True
            )
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ============ RESTAURANT RELATED ============

class RestaurantViewSet(viewsets.ModelViewSet):
    """API cho Restaurant với phân quyền đầy đủ"""
    queryset = Restaurant.objects.filter(is_active=True)
    serializer_class = RestaurantSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['name', 'description']
    ordering = ['name']

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            # Ai cũng có thể xem danh sách và chi tiết nhà hàng
            permission_classes = [permissions.AllowAny]
        elif self.action in ['create']:
            # Chỉ restaurant owner mới tạo được nhà hàng
            permission_classes = [IsRestaurantOwner]
        elif self.action in ['update', 'partial_update', 'destroy']:
            # Chỉ owner hoặc admin mới sửa/xóa được
            permission_classes = [CanManageOwnRestaurant]
        else:
            permission_classes = [permissions.IsAuthenticated]

        return [permission() for permission in permission_classes]

    def get_queryset(self):
        user = self.request.user

        if not user.is_authenticated:
            return Restaurant.objects.filter(is_active=True)

        # Admin xem tất cả
        if user.is_staff or (hasattr(user, 'role') and user.role and user.role.name == 'ADMIN'):
            return Restaurant.objects.all()

        # Restaurant owner chỉ xem nhà hàng của mình
        if hasattr(user, 'role') and user.role and user.role.name == 'RESTAURANT_OWNER':
            return Restaurant.objects.filter(owner=user)

        # Customer xem nhà hàng active
        return Restaurant.objects.filter(is_active=True)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=False, methods=['get'])
    def my(self, request):
        """Endpoint để restaurant owner lấy nhà hàng của mình"""
        if not (hasattr(request.user, 'role') and
                request.user.role and
                request.user.role.name == 'RESTAURANT_OWNER'):
            return Response(
                {'error': 'Chỉ chủ nhà hàng mới có thể truy cập endpoint này'},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            restaurant = Restaurant.objects.get(owner=request.user)
            serializer = self.get_serializer(restaurant)
            return Response(serializer.data)
        except Restaurant.DoesNotExist:
            return Response(
                {'error': 'Không tìm thấy nhà hàng'},
                status=status.HTTP_404_NOT_FOUND
            )


class BranchViewSet(viewsets.ModelViewSet):
    """API cho Branch"""
    queryset = Branch.objects.filter(is_open=True)
    serializer_class = BranchSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['restaurant']

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            permission_classes = [permissions.AllowAny]
        else:
            permission_classes = [CanManageOwnRestaurant]

        return [permission() for permission in permission_classes]

    def get_queryset(self):
        user = self.request.user

        if not user.is_authenticated:
            return Branch.objects.filter(is_open=True)

        if user.is_staff or (hasattr(user, 'role') and user.role and user.role.name == 'ADMIN'):
            return Branch.objects.all()

        if hasattr(user, 'role') and user.role and user.role.name == 'RESTAURANT_OWNER':
            return Branch.objects.filter(restaurant__owner=user)

        return Branch.objects.filter(is_open=True)


# ============ FOOD RELATED ============

class FoodCategoryViewSet(viewsets.ModelViewSet):
    """API cho Category - CRUD cho restaurant owner"""
    queryset = FoodCategory.objects.all()
    serializer_class = FoodCategorySerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['restaurant', 'is_active']
    search_fields = ['name', 'description']
    ordering = ['display_order', 'name']

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            permission_classes = [permissions.AllowAny]
        else:
            permission_classes = [IsRestaurantOwner]
        return [permission() for permission in permission_classes]

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return FoodCategoryCreateUpdateSerializer
        return FoodCategorySerializer

    def get_queryset(self):
        user = self.request.user
        queryset = FoodCategory.objects.all()

        # *** FIXED *** - Hỗ trợ cả my_restaurant và my_categories parameter
        my_restaurant = self.request.query_params.get('my_restaurant')
        my_categories = self.request.query_params.get('my_categories')

        if (my_restaurant == 'true' or my_categories == 'true') and user.is_authenticated:
            if hasattr(user, 'role') and user.role and user.role.name == 'RESTAURANT_OWNER':
                try:
                    restaurant = Restaurant.objects.get(owner=user)
                    return queryset.filter(restaurant=restaurant)
                except Restaurant.DoesNotExist:
                    return queryset.none()

        # Chỉ hiển thị categories active cho public
        if not user.is_authenticated or not hasattr(user, 'role') or not user.role or user.role.name == 'CUSTOMER':
            return queryset.filter(is_active=True)

        return queryset

    def perform_create(self, serializer):
        if hasattr(self.request.user, 'role') and self.request.user.role and self.request.user.role.name == 'RESTAURANT_OWNER':
            try:
                restaurant = Restaurant.objects.get(owner=self.request.user)
                serializer.save(restaurant=restaurant)
            except Restaurant.DoesNotExist:
                raise serializers.ValidationError("Không tìm thấy nhà hàng của bạn")
        else:
            raise serializers.ValidationError("Chỉ chủ nhà hàng mới có thể tạo danh mục")


class FoodViewSet(viewsets.ModelViewSet):
    """API cho Food - UPDATED để hỗ trợ đầy đủ restaurant owner"""
    queryset = Food.objects.all().select_related('restaurant', 'category')
    serializer_class = FoodSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['category', 'restaurant', 'is_available']
    search_fields = ['name', 'description']
    ordering = ['-created_at']

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            permission_classes = [permissions.AllowAny]
        else:
            permission_classes = [IsRestaurantOwner]
        return [permission() for permission in permission_classes]

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return FoodCreateUpdateSerializer
        return FoodSerializer

    def filter_queryset(self, queryset):
        """Custom filter để xử lý category filter an toàn"""
        # Lấy category parameter từ request
        category_param = self.request.query_params.get('category')

        if category_param:
            try:
                # Kiểm tra category_param có phải là số nguyên hợp lệ không
                category_id = int(category_param)
                # Kiểm tra category có tồn tại không
                if FoodCategory.objects.filter(id=category_id).exists():
                    queryset = queryset.filter(category_id=category_id)
                # Nếu category không tồn tại, bỏ qua filter (không lỗi)
            except (ValueError, TypeError):
                # Nếu category_param không phải số, bỏ qua filter
                pass

        # Áp dụng các filter khác (loại bỏ category khỏi filterset_fields tạm thời)
        original_filterset_fields = self.filterset_fields
        self.filterset_fields = ['restaurant', 'is_available']
        queryset = super().filter_queryset(queryset)
        self.filterset_fields = original_filterset_fields

        return queryset

    def get_queryset(self):
        user = self.request.user
        queryset = Food.objects.select_related('restaurant', 'category')

        # *** FIXED *** - Xử lý parameter my_restaurant cho restaurant owner
        my_restaurant = self.request.query_params.get('my_restaurant')
        if my_restaurant == 'true':
            # Chỉ restaurant owner mới được dùng parameter này
            if (user.is_authenticated and
                    hasattr(user, 'role') and
                    user.role and
                    user.role.name == 'RESTAURANT_OWNER'):

                try:
                    restaurant = Restaurant.objects.get(owner=user)
                    return queryset.filter(restaurant=restaurant)
                except Restaurant.DoesNotExist:
                    return queryset.none()
            else:
                return queryset.none()

        # Logic cũ cho các trường hợp khác
        if not user.is_authenticated:
            return queryset.filter(is_available=True)

        if user.is_staff or (hasattr(user, 'role') and user.role and user.role.name == 'ADMIN'):
            return queryset.all()

        if hasattr(user, 'role') and user.role and user.role.name == 'RESTAURANT_OWNER':
            # Nếu không có my_restaurant=true, trả về foods available của tất cả nhà hàng
            return queryset.filter(is_available=True)

        return queryset.filter(is_available=True)

    def perform_create(self, serializer):
        # Tự động set restaurant của owner hiện tại
        if (hasattr(self.request.user, 'role') and
                self.request.user.role and
                self.request.user.role.name == 'RESTAURANT_OWNER'):

            try:
                restaurant = Restaurant.objects.get(owner=self.request.user)
                serializer.save(restaurant=restaurant)
            except Restaurant.DoesNotExist:
                raise serializers.ValidationError("Không tìm thấy nhà hàng của bạn")
        else:
            raise serializers.ValidationError("Chỉ chủ nhà hàng mới có thể tạo món ăn")

    @action(detail=True, methods=['get', 'post', 'patch'], url_path='customizations')
    def customizations(self, request, pk=None):
        """Quản lý customizations cho một món ăn cụ thể"""
        try:
            food = self.get_object()
        except Food.DoesNotExist:
            return Response({'error': 'Món ăn không tồn tại'}, status=status.HTTP_404_NOT_FOUND)

        # Kiểm tra quyền truy cập
        if request.method in ['POST', 'PATCH']:
            if not (hasattr(request.user, 'role') and
                   request.user.role and
                   request.user.role.name == 'RESTAURANT_OWNER'):
                return Response({'error': 'Chỉ chủ nhà hàng mới có thể chỉnh sửa'},
                              status=status.HTTP_403_FORBIDDEN)

            # Kiểm tra xem user có sở hữu nhà hàng này không
            try:
                restaurant = Restaurant.objects.get(owner=request.user)
                if food.restaurant != restaurant:
                    return Response({'error': 'Bạn chỉ có thể chỉnh sửa món ăn của nhà hàng mình'},
                                  status=status.HTTP_403_FORBIDDEN)
            except Restaurant.DoesNotExist:
                return Response({'error': 'Không tìm thấy nhà hàng của bạn'},
                              status=status.HTTP_403_FORBIDDEN)

        if request.method == 'GET':
            # Lấy danh sách customizations đã gán cho món ăn
            assignments = food.customization_assignments.select_related('customization').all()
            serializer = FoodCustomizationAssignmentSerializer(assignments, many=True)
            return Response(serializer.data)

        elif request.method == 'POST':
            # Gán customization mới cho món ăn
            customization_id = request.data.get('customization_id')
            is_required = request.data.get('is_required', False)

            if not customization_id:
                return Response({'error': 'customization_id là bắt buộc'},
                              status=status.HTTP_400_BAD_REQUEST)

            try:
                customization = FoodCustomization.objects.get(
                    id=customization_id,
                    restaurant=food.restaurant
                )
            except FoodCustomization.DoesNotExist:
                return Response({'error': 'Customization không tồn tại hoặc không thuộc nhà hàng này'},
                              status=status.HTTP_400_BAD_REQUEST)

            # Tạo hoặc cập nhật assignment
            assignment, created = FoodCustomizationAssignment.objects.get_or_create(
                food=food,
                customization=customization,
                defaults={'is_required': is_required}
            )

            if not created:
                assignment.is_required = is_required
                assignment.save()

            serializer = FoodCustomizationAssignmentSerializer(assignment)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        elif request.method == 'PATCH':
            # Cập nhật nhiều customizations cùng lúc
            customizations_data = request.data.get('customizations', [])

            if not isinstance(customizations_data, list):
                return Response({'error': 'customizations phải là một array'},
                              status=status.HTTP_400_BAD_REQUEST)

            # Xóa tất cả assignments hiện tại
            food.customization_assignments.all().delete()

            # Tạo assignments mới
            assignments = []
            for custom_data in customizations_data:
                customization_id = custom_data.get('customization_id')
                is_required = custom_data.get('is_required', False)

                if not customization_id:
                    continue

                try:
                    customization = FoodCustomization.objects.get(
                        id=customization_id,
                        restaurant=food.restaurant
                    )
                    assignment = FoodCustomizationAssignment.objects.create(
                        food=food,
                        customization=customization,
                        is_required=is_required
                    )
                    assignments.append(assignment)
                except FoodCustomization.DoesNotExist:
                    continue

            serializer = FoodCustomizationAssignmentSerializer(assignments, many=True)
            return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='top-selling')
    def top_selling(self, request):
        """Top món ăn bán chạy cho analytics dashboard"""
        from datetime import date, datetime, timedelta
        from django.db.models import Sum, Count

        # Get query parameters
        start_date_param = request.query_params.get('start_date')
        end_date_param = request.query_params.get('end_date')
        limit = min(int(request.query_params.get('limit', 10)), 50)  # Max 50 items
        restaurant_id = request.query_params.get('restaurant_id')

        # Parse dates
        try:
            if start_date_param and end_date_param:
                start_date = datetime.strptime(start_date_param, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date_param, '%Y-%m-%d').date()
            else:
                # Default to last 30 days
                end_date = date.today()
                start_date = end_date - timedelta(days=29)
        except ValueError:
            return Response(
                {'error': 'Định dạng ngày không hợp lệ. Sử dụng YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Base queryset for order details
        order_details = OrderDetail.objects.filter(
            order__status__name='DELIVERED',
            order__created_at__date__range=[start_date, end_date]
        )

        # Filter by restaurant if provided
        if restaurant_id:
            try:
                restaurant_id = int(restaurant_id)
                order_details = order_details.filter(order__restaurant_id=restaurant_id)
            except (ValueError, TypeError):
                return Response(
                    {'error': 'Restaurant ID không hợp lệ'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # Get top selling foods
        top_foods = order_details.values('food_name').annotate(
            total_quantity=Sum('quantity'),
            total_revenue=Sum('subtotal'),
            order_count=Count('order', distinct=True)
        ).order_by('-total_quantity')[:limit]

        # Format response
        result = []
        for food in top_foods:
            avg_price = float(food['total_revenue'] / food['total_quantity']) if food['total_quantity'] > 0 else 0
            result.append({
                'food_name': food['food_name'],
                'total_quantity': food['total_quantity'],
                'total_revenue': float(food['total_revenue']),
                'order_count': food['order_count'],
                'avg_price_per_unit': round(avg_price, 2)
            })

        return Response({
            'top_foods': result,
            'period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat()
            },
            'total_items': len(result)
        })


class FoodCustomizationViewSet(viewsets.ModelViewSet):
    """API cho FoodCustomization - CRUD cho restaurant owner"""
    queryset = FoodCustomization.objects.all().select_related('restaurant').prefetch_related('options')
    serializer_class = FoodCustomizationSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['restaurant', 'customization_type', 'is_required', 'is_active']
    search_fields = ['name', 'description']
    ordering = ['display_order', 'name']

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            permission_classes = [permissions.AllowAny]
        else:
            permission_classes = [IsRestaurantOwner]
        return [permission() for permission in permission_classes]

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return FoodCustomizationCreateUpdateSerializer
        return FoodCustomizationSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = FoodCustomization.objects.select_related('restaurant').prefetch_related('options')

        # Lọc customizations của restaurant owner
        my_customizations = self.request.query_params.get('my_customizations')
        if my_customizations == 'true' and user.is_authenticated:
            if hasattr(user, 'role') and user.role and user.role.name == 'RESTAURANT_OWNER':
                try:
                    restaurant = Restaurant.objects.get(owner=user)
                    return queryset.filter(restaurant=restaurant)
                except Restaurant.DoesNotExist:
                    return queryset.none()

        # Chỉ hiển thị customizations active cho public
        if not user.is_authenticated or not hasattr(user, 'role') or not user.role or user.role.name == 'CUSTOMER':
            return queryset.filter(is_active=True)

        return queryset

    def perform_create(self, serializer):
        if hasattr(self.request.user, 'role') and self.request.user.role and self.request.user.role.name == 'RESTAURANT_OWNER':
            try:
                restaurant = Restaurant.objects.get(owner=self.request.user)

                # Kiểm tra trùng lặp trước khi save
                name = serializer.validated_data.get('name')
                if FoodCustomization.objects.filter(restaurant=restaurant, name=name).exists():
                    raise serializers.ValidationError({
                        'name': f'Tùy chỉnh "{name}" đã tồn tại trong nhà hàng của bạn'
                    })

                # Auto set restaurant from user - không cần gửi từ frontend
                serializer.validated_data.pop('restaurant', None)
                serializer.save(restaurant=restaurant)
            except Restaurant.DoesNotExist:
                raise serializers.ValidationError("Không tìm thấy nhà hàng của bạn")
        else:
            raise serializers.ValidationError("Chỉ chủ nhà hàng mới có thể tạo tùy chỉnh")

    def perform_update(self, serializer):
        if hasattr(self.request.user, 'role') and self.request.user.role and self.request.user.role.name == 'RESTAURANT_OWNER':
            try:
                restaurant = Restaurant.objects.get(owner=self.request.user)

                # Kiểm tra ownership
                if serializer.instance.restaurant != restaurant:
                    raise serializers.ValidationError("Bạn chỉ có thể chỉnh sửa tùy chỉnh của nhà hàng mình")

                # Kiểm tra trùng lặp name nếu có thay đổi
                name = serializer.validated_data.get('name')
                if name and name != serializer.instance.name:
                    if FoodCustomization.objects.filter(restaurant=restaurant, name=name).exists():
                        raise serializers.ValidationError({
                            'name': f'Tùy chỉnh "{name}" đã tồn tại trong nhà hàng của bạn'
                        })

                serializer.save()
            except Restaurant.DoesNotExist:
                raise serializers.ValidationError("Không tìm thấy nhà hàng của bạn")
        else:
            raise serializers.ValidationError("Chỉ chủ nhà hàng mới có thể chỉnh sửa tùy chỉnh")


class CustomizationOptionViewSet(viewsets.ModelViewSet):
    """API cho CustomizationOption - CRUD cho restaurant owner"""
    queryset = CustomizationOption.objects.all().select_related('customization')
    serializer_class = CustomizationOptionSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['customization', 'is_available']
    search_fields = ['name']
    ordering = ['display_order', 'name']

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            permission_classes = [permissions.AllowAny]
        else:
            permission_classes = [IsRestaurantOwner]
        return [permission() for permission in permission_classes]

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return CustomizationOptionCreateUpdateSerializer
        return CustomizationOptionSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = CustomizationOption.objects.select_related('customization', 'customization__restaurant')

        # Lọc options của restaurant owner
        my_options = self.request.query_params.get('my_options')
        if my_options == 'true' and user.is_authenticated:
            if hasattr(user, 'role') and user.role and user.role.name == 'RESTAURANT_OWNER':
                try:
                    restaurant = Restaurant.objects.get(owner=user)
                    return queryset.filter(customization__restaurant=restaurant)
                except Restaurant.DoesNotExist:
                    return queryset.none()

        # Chỉ hiển thị options available cho public
        if not user.is_authenticated or not hasattr(user, 'role') or not user.role or user.role.name == 'CUSTOMER':
            return queryset.filter(is_available=True, customization__is_active=True)

        return queryset

    def perform_create(self, serializer):
        customization = serializer.validated_data.get('customization')
        if hasattr(self.request.user, 'role') and self.request.user.role and self.request.user.role.name == 'RESTAURANT_OWNER':
            try:
                restaurant = Restaurant.objects.get(owner=self.request.user)
                if customization.restaurant != restaurant:
                    raise serializers.ValidationError("Bạn chỉ có thể thêm lựa chọn cho tùy chỉnh của nhà hàng mình")

                # Check for duplicate before saving
                name = serializer.validated_data.get('name')
                if CustomizationOption.objects.filter(customization=customization, name=name).exists():
                    raise serializers.ValidationError({
                        'name': f'Lựa chọn "{name}" đã tồn tại trong tùy chỉnh này'
                    })

                serializer.save()
            except Restaurant.DoesNotExist:
                raise serializers.ValidationError("Không tìm thấy nhà hàng của bạn")
        else:
            raise serializers.ValidationError("Chỉ chủ nhà hàng mới có thể tạo lựa chọn tùy chỉnh")


class BranchFoodViewSet(viewsets.ModelViewSet):
    """API cho BranchFood - quản lý món ăn theo chi nhánh"""
    queryset = BranchFood.objects.all().select_related('branch', 'food', 'branch__restaurant', 'food__restaurant')
    serializer_class = BranchFoodSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['branch', 'food', 'is_available']
    ordering = ['-created_at']

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            permission_classes = [permissions.AllowAny]
        else:
            permission_classes = [IsRestaurantOwner]
        return [permission() for permission in permission_classes]

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return BranchFoodCreateUpdateSerializer
        return BranchFoodSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = BranchFood.objects.select_related('branch', 'food', 'branch__restaurant', 'food__restaurant')

        # Lọc branch foods của restaurant owner
        my_branch_foods = self.request.query_params.get('my_branch_foods')
        if my_branch_foods == 'true' and user.is_authenticated:
            if hasattr(user, 'role') and user.role and user.role.name == 'RESTAURANT_OWNER':
                try:
                    restaurant = Restaurant.objects.get(owner=user)
                    return queryset.filter(branch__restaurant=restaurant)
                except Restaurant.DoesNotExist:
                    return queryset.none()

        # Lọc theo branch cho public
        branch_id = self.request.query_params.get('branch')
        if branch_id and not user.is_authenticated:
            return queryset.filter(branch_id=branch_id, is_available=True, food__is_available=True)

        return queryset

    def perform_create(self, serializer):
        branch = serializer.validated_data.get('branch')
        if hasattr(self.request.user, 'role') and self.request.user.role and self.request.user.role.name == 'RESTAURANT_OWNER':
            try:
                restaurant = Restaurant.objects.get(owner=self.request.user)
                if branch.restaurant != restaurant:
                    raise serializers.ValidationError("Bạn chỉ có thể gán món ăn cho chi nhánh của nhà hàng mình")
                serializer.save()
            except Restaurant.DoesNotExist:
                raise serializers.ValidationError("Không tìm thấy nhà hàng của bạn")
        else:
            raise serializers.ValidationError("Chỉ chủ nhà hàng mới có thể gán món ăn cho chi nhánh")

    @action(detail=False, methods=['post'], permission_classes=[IsRestaurantOwner])
    def bulk_assign(self, request):
        """Bulk assign foods to branch"""
        branch_id = request.data.get('branch')
        foods_data = request.data.get('foods', [])

        if not branch_id or not foods_data:
            return Response({'error': 'Cần có branch và foods'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            restaurant = Restaurant.objects.get(owner=request.user)
            branch = Branch.objects.get(id=branch_id, restaurant=restaurant)
        except (Restaurant.DoesNotExist, Branch.DoesNotExist):
            return Response({'error': 'Chi nhánh không tồn tại hoặc không thuộc nhà hàng của bạn'},
                          status=status.HTTP_400_BAD_REQUEST)

        created_assignments = []
        for food_data in foods_data:
            food_id = food_data.get('food')
            is_available = food_data.get('is_available', True)

            try:
                food = Food.objects.get(id=food_id, restaurant=restaurant)
                branch_food, created = BranchFood.objects.get_or_create(
                    branch=branch,
                    food=food,
                    defaults={'is_available': is_available}
                )
                if not created:
                    branch_food.is_available = is_available
                    branch_food.save()

                created_assignments.append(BranchFoodSerializer(branch_food).data)
            except Food.DoesNotExist:
                continue

        return Response({
            'message': f'Đã gán {len(created_assignments)} món ăn cho chi nhánh',
            'assignments': created_assignments
        }, status=status.HTTP_201_CREATED)


# ============ CART RELATED ============

class CartViewSet(viewsets.ModelViewSet):
    """API cho Cart - chỉ customer"""
    serializer_class = CartSerializer

    def get_permissions(self):
        return [CanManageCart()]

    def get_queryset(self):
        return Cart.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class SubCartViewSet(viewsets.ModelViewSet):
    """API cho SubCart"""
    serializer_class = SubCartSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['restaurant']

    def get_permissions(self):
        return [CanManageCart()]

    def get_queryset(self):
        return SubCart.objects.filter(cart__user=self.request.user).select_related('restaurant')


class SubCartItemViewSet(viewsets.ModelViewSet):
    """API cho SubCartItem"""
    serializer_class = SubCartItemSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['food', 'subcart']

    def get_permissions(self):
        return [CanManageCart()]

    def get_queryset(self):
        return SubCartItem.objects.filter(subcart__cart__user=self.request.user)


class CustomerChoiceFoodCustomizationViewSet(viewsets.ModelViewSet):
    """API cho CustomerChoice"""
    serializer_class = CustomerChoiceSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['subcart_item', 'order_detail', 'customization_option']

    def get_permissions(self):
        return [IsCustomerOrReadOnly()]

    def get_queryset(self):
        # Chỉ cho phép user xem choices của mình
        return CustomerChoiceFoodCustomization.objects.filter(
            models.Q(subcart_item__subcart__cart__user=self.request.user) |
            models.Q(order_detail__order__customer=self.request.user)
        ).select_related('customization_option', 'subcart_item', 'order_detail')


# ============ ORDER RELATED ============

class OrderViewSet(viewsets.ModelViewSet):
    """API cho Order - FIXED để hỗ trợ restaurant owner"""
    serializer_class = OrderSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['payment_method']
    ordering = ['-created_at']

    def filter_queryset(self, queryset):
        """Custom filter để xử lý multiple status values"""
        # Áp dụng tất cả filter backend khác trước
        queryset = super().filter_queryset(queryset)

        # Xử lý custom status filtering
        status_values = self.request.query_params.getlist('status')
        if status_values:
            # Convert string status names to OrderStatus IDs
            valid_status_ids = []
            for status_name in status_values:
                # Skip empty values
                if not status_name or not status_name.strip():
                    continue

                status_name = status_name.strip()
                try:
                    # Try to get OrderStatus by name first
                    status_obj = OrderStatus.objects.get(name=status_name)
                    valid_status_ids.append(status_obj.id)
                except OrderStatus.DoesNotExist:
                    # If not found by name, try as integer ID
                    try:
                        status_id = int(status_name)
                        if OrderStatus.objects.filter(id=status_id).exists():
                            valid_status_ids.append(status_id)
                    except (ValueError, TypeError):
                        # Skip invalid values
                        continue

            # Apply status filter if we have valid IDs
            if valid_status_ids:
                queryset = queryset.filter(status_id__in=valid_status_ids)

        return queryset

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            permission_classes = [CanViewOwnOrders]
        elif self.action == 'create':
            permission_classes = [IsCustomer]
        elif self.action in ['update', 'partial_update']:
            # Restaurant owner có thể cập nhật trạng thái đơn hàng
            permission_classes = [CanViewOwnOrders]
        else:
            permission_classes = [permissions.IsAuthenticated]

        return [permission() for permission in permission_classes]

    def get_queryset(self):
        user = self.request.user
        queryset = Order.objects.all()

        # *** FIXED *** - Xử lý parameter my_restaurant cho restaurant owner
        my_restaurant = self.request.query_params.get('my_restaurant')
        if my_restaurant == 'true':
            # Chỉ restaurant owner mới được dùng parameter này
            if (user.is_authenticated and
                    hasattr(user, 'role') and
                    user.role and
                    user.role.name == 'RESTAURANT_OWNER'):

                try:
                    restaurant = Restaurant.objects.get(owner=user)
                    return queryset.filter(restaurant=restaurant)
                except Restaurant.DoesNotExist:
                    return queryset.none()
            else:
                return queryset.none()

        # Logic cũ cho các trường hợp khác
        # Admin xem tất cả đơn hàng
        if user.is_staff or (hasattr(user, 'role') and user.role and user.role.name == 'ADMIN'):
            return queryset

        # Customer xem đơn hàng của mình
        if hasattr(user, 'role') and user.role and user.role.name == 'CUSTOMER':
            return queryset.filter(customer=user)

        # Restaurant owner xem đơn hàng của nhà hàng mình
        if hasattr(user, 'role') and user.role and user.role.name == 'RESTAURANT_OWNER':
            try:
                restaurant = Restaurant.objects.get(owner=user)
                return queryset.filter(restaurant=restaurant)
            except Restaurant.DoesNotExist:
                return queryset.none()

        return queryset.none()

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)

    def _check_restaurant_owner_permission(self, request):
        """Helper method to check restaurant owner permission"""
        if not (hasattr(request.user, 'role') and
                request.user.role and
                request.user.role.name == 'RESTAURANT_OWNER'):
            return False, Response(
                {'error': 'Chỉ chủ nhà hàng mới có thể xem thống kê'},
                status=status.HTTP_403_FORBIDDEN
            )
        return True, None

    def _get_restaurant_or_error(self, request):
        """Helper method to get restaurant or return error"""
        try:
            return Restaurant.objects.get(owner=request.user), None
        except Restaurant.DoesNotExist:
            return None, Response(
                {'error': 'Không tìm thấy nhà hàng'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['get'])
    @method_decorator(cache_page(60 * 5))  # Cache for 5 minutes
    def overview_statistics(self, request):
        """Thống kê tổng quan cho restaurant owner - Dashboard chính"""
        has_permission, error_response = self._check_restaurant_owner_permission(request)
        if not has_permission:
            return error_response

        restaurant, error_response = self._get_restaurant_or_error(request)
        if error_response:
            return error_response

        stats_service = RestaurantStatistics(restaurant)

        # Get query parameters
        period_type = request.query_params.get('period_type', 'last_30_days')
        date_param = request.query_params.get('date')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        try:
            data = stats_service.get_overview_stats(
                period_type=period_type,
                date_param=date_param,
                start_date=start_date,
                end_date=end_date
            )
            return Response(data)
        except Exception as e:
            return Response(
                {'error': f'Lỗi khi tính toán thống kê: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    @method_decorator(cache_page(60 * 10))  # Cache for 10 minutes
    def revenue_analytics(self, request):
        """Phân tích doanh thu chi tiết với biểu đồ thời gian"""
        has_permission, error_response = self._check_restaurant_owner_permission(request)
        if not has_permission:
            return error_response

        restaurant, error_response = self._get_restaurant_or_error(request)
        if error_response:
            return error_response

        stats_service = RestaurantStatistics(restaurant)

        # Get query parameters
        period_type = request.query_params.get('period_type', 'last_30_days')
        group_by = request.query_params.get('group_by', 'day')  # day, week, month
        date_param = request.query_params.get('date')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        try:
            data = stats_service.get_revenue_analytics(
                period_type=period_type,
                group_by=group_by,
                date_param=date_param,
                start_date=start_date,
                end_date=end_date
            )
            return Response(data)
        except Exception as e:
            return Response(
                {'error': f'Lỗi khi phân tích doanh thu: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    @method_decorator(cache_page(60 * 15))  # Cache for 15 minutes
    def food_analytics(self, request):
        """Phân tích hiệu suất món ăn - Top bán chạy, ít bán"""
        has_permission, error_response = self._check_restaurant_owner_permission(request)
        if not has_permission:
            return error_response

        restaurant, error_response = self._get_restaurant_or_error(request)
        if error_response:
            return error_response

        stats_service = RestaurantStatistics(restaurant)

        # Get query parameters
        period_type = request.query_params.get('period_type', 'last_30_days')
        date_param = request.query_params.get('date')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        try:
            data = stats_service.get_food_analytics(
                period_type=period_type,
                date_param=date_param,
                start_date=start_date,
                end_date=end_date
            )
            return Response(data)
        except Exception as e:
            return Response(
                {'error': f'Lỗi khi phân tích món ăn: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    @method_decorator(cache_page(60 * 10))  # Cache for 10 minutes
    def customer_analytics(self, request):
        """Phân tích hành vi khách hàng - Khách mới, khách quen, VIP"""
        has_permission, error_response = self._check_restaurant_owner_permission(request)
        if not has_permission:
            return error_response

        restaurant, error_response = self._get_restaurant_or_error(request)
        if error_response:
            return error_response

        stats_service = RestaurantStatistics(restaurant)

        # Get query parameters
        period_type = request.query_params.get('period_type', 'last_30_days')
        date_param = request.query_params.get('date')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        try:
            data = stats_service.get_customer_analytics(
                period_type=period_type,
                date_param=date_param,
                start_date=start_date,
                end_date=end_date
            )
            return Response(data)
        except Exception as e:
            return Response(
                {'error': f'Lỗi khi phân tích khách hàng: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    @method_decorator(cache_page(60 * 15))  # Cache for 15 minutes
    def operational_analytics(self, request):
        """Phân tích hoạt động - Giờ cao điểm, tỷ lệ hủy, hiệu suất"""
        has_permission, error_response = self._check_restaurant_owner_permission(request)
        if not has_permission:
            return error_response

        restaurant, error_response = self._get_restaurant_or_error(request)
        if error_response:
            return error_response

        stats_service = RestaurantStatistics(restaurant)

        # Get query parameters
        period_type = request.query_params.get('period_type', 'last_30_days')
        date_param = request.query_params.get('date')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        try:
            data = stats_service.get_operational_analytics(
                period_type=period_type,
                date_param=date_param,
                start_date=start_date,
                end_date=end_date
            )
            return Response(data)
        except Exception as e:
            return Response(
                {'error': f'Lỗi khi phân tích hoạt động: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    @method_decorator(cache_page(60 * 30))  # Cache for 30 minutes
    def financial_summary(self, request):
        """Báo cáo tài chính tổng hợp - Doanh thu, chi phí, lợi nhuận"""
        has_permission, error_response = self._check_restaurant_owner_permission(request)
        if not has_permission:
            return error_response

        restaurant, error_response = self._get_restaurant_or_error(request)
        if error_response:
            return error_response

        stats_service = RestaurantStatistics(restaurant)

        # Get query parameters
        period_type = request.query_params.get('period_type', 'last_30_days')
        date_param = request.query_params.get('date')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        try:
            data = stats_service.get_financial_summary(
                period_type=period_type,
                date_param=date_param,
                start_date=start_date,
                end_date=end_date
            )
            return Response(data)
        except Exception as e:
            return Response(
                {'error': f'Lỗi khi tạo báo cáo tài chính: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def export_report(self, request):
        """Xuất báo cáo thống kê ra file CSV hoặc JSON"""
        has_permission, error_response = self._check_restaurant_owner_permission(request)
        if not has_permission:
            return error_response

        restaurant, error_response = self._get_restaurant_or_error(request)
        if error_response:
            return error_response

        # Get query parameters
        report_type = request.query_params.get('report_type', 'overview')  # overview, revenue, food, customer, operational
        format_type = request.query_params.get('format', 'json')  # json, csv
        period_type = request.query_params.get('period_type', 'last_30_days')
        date_param = request.query_params.get('date')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        stats_service = RestaurantStatistics(restaurant)

        try:
            # Get data based on report type
            if report_type == 'overview':
                data = stats_service.get_overview_stats(
                    period_type=period_type,
                    date_param=date_param,
                    start_date=start_date,
                    end_date=end_date
                )
            elif report_type == 'revenue':
                data = stats_service.get_revenue_analytics(
                    period_type=period_type,
                    group_by=request.query_params.get('group_by', 'day'),
                    date_param=date_param,
                    start_date=start_date,
                    end_date=end_date
                )
            elif report_type == 'food':
                data = stats_service.get_food_analytics(
                    period_type=period_type,
                    date_param=date_param,
                    start_date=start_date,
                    end_date=end_date
                )
            elif report_type == 'customer':
                data = stats_service.get_customer_analytics(
                    period_type=period_type,
                    date_param=date_param,
                    start_date=start_date,
                    end_date=end_date
                )
            elif report_type == 'operational':
                data = stats_service.get_operational_analytics(
                    period_type=period_type,
                    date_param=date_param,
                    start_date=start_date,
                    end_date=end_date
                )
            elif report_type == 'financial':
                data = stats_service.get_financial_summary(
                    period_type=period_type,
                    date_param=date_param,
                    start_date=start_date,
                    end_date=end_date
                )
            else:
                return Response(
                    {'error': 'Loại báo cáo không hợp lệ'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'{restaurant.name}_{report_type}_report_{timestamp}'

            if format_type == 'csv':
                return self._export_to_csv(data, filename, report_type)
            else:
                return self._export_to_json(data, filename)

        except Exception as e:
            return Response(
                {'error': f'Lỗi khi xuất báo cáo: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _export_to_json(self, data, filename):
        """Export data to JSON format"""
        response = HttpResponse(content_type='application/json')
        response['Content-Disposition'] = f'attachment; filename="{filename}.json"'

        # Add metadata
        export_data = {
            'export_info': {
                'exported_at': datetime.now().isoformat(),
                'filename': filename,
                'format': 'json'
            },
            'data': data
        }

        response.write(json.dumps(export_data, ensure_ascii=False, indent=2))
        return response

    def _export_to_csv(self, data, filename, report_type):
        """Export data to CSV format"""
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}.csv"'

        writer = csv.writer(response)

        # Write different CSV formats based on report type
        if report_type == 'overview':
            self._write_overview_csv(writer, data)
        elif report_type == 'revenue':
            self._write_revenue_csv(writer, data)
        elif report_type == 'food':
            self._write_food_csv(writer, data)
        elif report_type == 'customer':
            self._write_customer_csv(writer, data)
        elif report_type == 'operational':
            self._write_operational_csv(writer, data)
        elif report_type == 'financial':
            self._write_financial_csv(writer, data)

        return response

    def _write_overview_csv(self, writer, data):
        """Write overview data to CSV"""
        # Header
        writer.writerow(['Báo cáo tổng quan'])
        writer.writerow(['Thời gian', data['period']['start_date'], 'đến', data['period']['end_date']])
        writer.writerow([])

        # Overview metrics
        writer.writerow(['Chỉ số', 'Giá trị'])
        overview = data['overview']
        writer.writerow(['Tổng đơn hàng', overview['total_orders']])
        writer.writerow(['Đơn đã giao', overview['delivered_orders']])
        writer.writerow(['Tổng doanh thu', f"{overview['total_revenue']:,.0f} VND"])
        writer.writerow(['Giá trị đơn hàng trung bình', f"{overview['avg_order_value']:,.0f} VND"])
        writer.writerow(['Khách hàng duy nhất', overview['unique_customers']])
        writer.writerow(['Tỷ lệ hoàn thành', f"{overview['completion_rate']}%"])
        writer.writerow(['Tăng trưởng doanh thu', f"{overview['revenue_growth']}%"])
        writer.writerow(['Tăng trưởng đơn hàng', f"{overview['orders_growth']}%"])

    def _write_revenue_csv(self, writer, data):
        """Write revenue analytics data to CSV"""
        writer.writerow(['Phân tích doanh thu'])
        writer.writerow(['Thời gian', data['period']['start_date'], 'đến', data['period']['end_date']])
        writer.writerow([])

        # Time series data
        writer.writerow(['Dữ liệu theo thời gian'])
        writer.writerow(['Ngày', 'Doanh thu', 'Số đơn hàng', 'Giá trị TB/đơn'])
        for item in data['time_series']:
            writer.writerow([
                item['period'],
                f"{item['revenue']:,.0f}",
                item['orders_count'],
                f"{item['avg_order_value']:,.0f}"
            ])

    def _write_food_csv(self, writer, data):
        """Write food analytics data to CSV"""
        writer.writerow(['Phân tích món ăn'])
        writer.writerow(['Thời gian', data['period']['start_date'], 'đến', data['period']['end_date']])
        writer.writerow([])

        # Top foods
        writer.writerow(['Top món bán chạy'])
        writer.writerow(['Tên món', 'Số lượng bán', 'Doanh thu', 'Số đơn hàng'])
        for item in data['top_foods']:
            writer.writerow([
                item['food_name'],
                item['total_quantity'],
                f"{item['total_revenue']:,.0f}",
                item['order_count']
            ])

    def _write_customer_csv(self, writer, data):
        """Write customer analytics data to CSV"""
        writer.writerow(['Phân tích khách hàng'])
        writer.writerow(['Thời gian', data['period']['start_date'], 'đến', data['period']['end_date']])
        writer.writerow([])

        # Customer segmentation
        seg = data['customer_segmentation']
        writer.writerow(['Phân khúc khách hàng'])
        writer.writerow(['Khách mới', seg['new_customers']])
        writer.writerow(['Khách quen', seg['returning_customers']])
        writer.writerow(['Khách VIP', seg['vip_customers']])

    def _write_operational_csv(self, writer, data):
        """Write operational analytics data to CSV"""
        writer.writerow(['Phân tích hoạt động'])
        writer.writerow(['Thời gian', data['period']['start_date'], 'đến', data['period']['end_date']])
        writer.writerow([])

        # Efficiency metrics
        eff = data['efficiency_metrics']
        writer.writerow(['Chỉ số hiệu suất'])
        writer.writerow(['Tỷ lệ hủy đơn', f"{eff['cancellation_rate']}%"])
        writer.writerow(['Tỷ lệ hoàn thành', f"{eff['completion_rate']}%"])

    def _write_financial_csv(self, writer, data):
        """Write financial summary data to CSV"""
        writer.writerow(['Báo cáo tài chính'])
        writer.writerow(['Thời gian', data['period']['start_date'], 'đến', data['period']['end_date']])
        writer.writerow([])

        # Financial summary
        fin = data['financial_summary']
        writer.writerow(['Chỉ số tài chính', 'Giá trị'])
        writer.writerow(['Tổng doanh thu', f"{fin['total_revenue']:,.0f} VND"])
        writer.writerow(['Doanh thu món ăn', f"{fin['food_revenue']:,.0f} VND"])
        writer.writerow(['Doanh thu giao hàng', f"{fin['delivery_revenue']:,.0f} VND"])

    # Legacy endpoints for backward compatibility
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Legacy endpoint - chuyển hướng đến overview_statistics"""
        return self.overview_statistics(request)

    @action(detail=False, methods=['get'])
    def revenue(self, request):
        """Legacy endpoint - chuyển hướng đến revenue_analytics"""
        return self.revenue_analytics(request)

    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        """Restaurant owner cập nhật trạng thái đơn hàng"""
        order = self.get_object()

        # Kiểm tra quyền
        if not (hasattr(request.user, 'role') and
                request.user.role and
                request.user.role.name == 'RESTAURANT_OWNER'):
            return Response(
                {'error': 'Chỉ chủ nhà hàng mới có thể cập nhật trạng thái'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Kiểm tra xem có phải đơn hàng của nhà hàng mình không
        if order.restaurant.owner != request.user:
            return Response(
                {'error': 'Bạn không có quyền cập nhật đơn hàng này'},
                status=status.HTTP_403_FORBIDDEN
            )

        new_status = request.data.get('status')
        if new_status:
            try:
                order_status = OrderStatus.objects.get(name=new_status)
                order.status = order_status
                order.save()

                serializer = self.get_serializer(order)
                return Response(serializer.data)
            except OrderStatus.DoesNotExist:
                return Response(
                    {'error': 'Trạng thái không hợp lệ'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        return Response(
            {'error': 'Vui lòng cung cấp trạng thái mới'},
            status=status.HTTP_400_BAD_REQUEST
        )


class OrderDetailViewSet(viewsets.ReadOnlyModelViewSet):
    """API cho OrderDetail"""
    serializer_class = OrderDetailSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['order']

    def get_permissions(self):
        return [CanViewOwnOrders()]

    def get_queryset(self):
        user = self.request.user

        if user.is_staff or (hasattr(user, 'role') and user.role and user.role.name == 'ADMIN'):
            return OrderDetail.objects.all().select_related('order').prefetch_related('customization_choices')

        if hasattr(user, 'role') and user.role and user.role.name == 'CUSTOMER':
            return OrderDetail.objects.filter(
                order__customer=user
            ).select_related('order').prefetch_related('customization_choices')

        if hasattr(user, 'role') and user.role and user.role.name == 'RESTAURANT_OWNER':
            return OrderDetail.objects.filter(
                order__restaurant__owner=user
            ).select_related('order').prefetch_related('customization_choices')

        return OrderDetail.objects.none()


# ============ RATING & DELIVERY ============

class FoodRatingViewSet(viewsets.ModelViewSet):
    """API cho Rating"""
    serializer_class = FoodRatingSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['rating', 'food_name']
    search_fields = ['food_name', 'comment']
    ordering = ['-created_at']

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            # Ai cũng có thể xem rating
            permission_classes = [permissions.AllowAny]
        else:
            # Chỉ customer mới có thể tạo/sửa rating
            permission_classes = [CanRateDeliveredOrder]

        return [permission() for permission in permission_classes]

    def get_queryset(self):
        if self.action in ['list', 'retrieve']:
            # Ai cũng có thể xem rating
            return FoodRating.objects.all()
        else:
            # Chỉ customer xem rating của mình khi create/update
            return FoodRating.objects.filter(customer=self.request.user)

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)


class DeliveryInformationViewSet(viewsets.ModelViewSet):
    """API cho DeliveryInformation"""
    serializer_class = DeliveryInformationSerializer

    def get_permissions(self):
        return [IsCustomerOrReadOnly()]

    def get_queryset(self):
        return DeliveryInformation.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        # Nếu là default, cập nhật các địa chỉ khác
        if serializer.validated_data.get('is_default', False):
            DeliveryInformation.objects.filter(user=self.request.user).update(is_default=False)
        serializer.save(user=self.request.user)


# ============ AUTHENTICATION VIEWS ============

class UserRegistrationView(generics.CreateAPIView):
    """API for user registration using OAuth2"""
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        return Response({
            'message': 'User created successfully',
            'user_id': user.id,
            'username': user.username,
            'email': user.email
        }, status=status.HTTP_201_CREATED)


class UserLogoutView(APIView):
    """API for user logout using OAuth2"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            # Get the access token from the request
            token = request.auth
            if token and hasattr(token, 'token'):
                # Delete the access token
                AccessToken.objects.filter(token=token.token).delete()

            # Django logout
            logout(request)

            return Response({
                'message': 'Successfully logged out'
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'error': 'Logout failed',
                'detail': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)