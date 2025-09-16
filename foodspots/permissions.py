# foodspots/permissions.py
from rest_framework import permissions
from rest_framework.permissions import BasePermission
from .models import Restaurant, Order, SubCart, DeliveryInformation


class IsOwnerOrReadOnly(BasePermission):
    """
    Custom permission to only allow owners of an object to edit it.
    """
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request,
        # so we'll always allow GET, HEAD or OPTIONS requests.
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write permissions are only allowed to the owner of the object.
        return obj.user == request.user or obj.owner == request.user


class IsCustomerOrReadOnly(BasePermission):
    """
    Permission cho customer - chỉ cho phép thao tác trên dữ liệu của chính họ
    """
    def has_permission(self, request, view):
        # Cho phép tất cả authenticated users
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Read permissions cho tất cả
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write permissions chỉ cho owner
        if hasattr(obj, 'user'):
            return obj.user == request.user
        elif hasattr(obj, 'customer'):
            return obj.customer == request.user
        elif hasattr(obj, 'cart') and hasattr(obj.cart, 'user'):
            return obj.cart.user == request.user
        elif hasattr(obj, 'subcart') and hasattr(obj.subcart, 'cart'):
            return obj.subcart.cart.user == request.user
        elif hasattr(obj, 'order') and hasattr(obj.order, 'customer'):
            return obj.order.customer == request.user

        return False


class IsRestaurantOwnerOrReadOnly(BasePermission):
    """
    Permission cho restaurant owner - chỉ cho phép thao tác trên nhà hàng của họ
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True

        return (request.user and
                request.user.is_authenticated and
                hasattr(request.user, 'role') and
                request.user.role and
                request.user.role.name == 'RESTAURANT_OWNER')

    def has_object_permission(self, request, view, obj):
        # Read permissions cho tất cả
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write permissions chỉ cho restaurant owner
        if hasattr(obj, 'restaurant'):
            return obj.restaurant.owner == request.user
        elif hasattr(obj, 'owner'):
            return obj.owner == request.user
        elif isinstance(obj, Restaurant):
            return obj.owner == request.user

        return False


class IsAdminUser(BasePermission):
    """
    Permission cho admin users
    """
    def has_permission(self, request, view):
        return (request.user and
                request.user.is_authenticated and
                (request.user.is_staff or
                 (hasattr(request.user, 'role') and
                  request.user.role and
                  request.user.role.name == 'ADMIN')))


class IsCustomer(BasePermission):
    """
    Chỉ cho phép customer
    """
    def has_permission(self, request, view):
        return (request.user and
                request.user.is_authenticated and
                hasattr(request.user, 'role') and
                request.user.role and
                request.user.role.name == 'CUSTOMER')


class IsRestaurantOwner(BasePermission):
    """
    Chỉ cho phép restaurant owner
    """
    def has_permission(self, request, view):
        return (request.user and
                request.user.is_authenticated and
                hasattr(request.user, 'role') and
                request.user.role and
                request.user.role.name == 'RESTAURANT_OWNER')


class CanViewOwnOrders(BasePermission):
    """
    Cho phép customer xem đơn hàng của mình
    Restaurant owner xem đơn hàng của nhà hàng mình
    Admin xem tất cả
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        user = request.user

        # Admin có thể xem tất cả
        if user.is_staff or (hasattr(user, 'role') and user.role and user.role.name == 'ADMIN'):
            return True

        # Customer chỉ xem đơn hàng của mình
        if hasattr(user, 'role') and user.role and user.role.name == 'CUSTOMER':
            return obj.customer == user

        # Restaurant owner xem đơn hàng của nhà hàng mình
        if hasattr(user, 'role') and user.role and user.role.name == 'RESTAURANT_OWNER':
            return obj.restaurant.owner == user

        return False


class CanManageOwnRestaurant(BasePermission):
    """
    Cho phép restaurant owner quản lý nhà hàng của mình
    """
    def has_permission(self, request, view):
        return (request.user and
                request.user.is_authenticated and
                hasattr(request.user, 'role') and
                request.user.role and
                request.user.role.name in ['RESTAURANT_OWNER', 'ADMIN'])

    def has_object_permission(self, request, view, obj):
        user = request.user

        # Admin có thể quản lý tất cả
        if user.is_staff or (hasattr(user, 'role') and user.role and user.role.name == 'ADMIN'):
            return True

        # Restaurant owner chỉ quản lý nhà hàng của mình
        if hasattr(user, 'role') and user.role and user.role.name == 'RESTAURANT_OWNER':
            if hasattr(obj, 'restaurant'):
                return obj.restaurant.owner == user
            elif isinstance(obj, Restaurant):
                return obj.owner == user
            elif hasattr(obj, 'owner'):
                return obj.owner == user

        return False


class CanRateDeliveredOrder(BasePermission):
    """
    Chỉ cho phép đánh giá đơn hàng đã giao và là khách hàng của đơn hàng đó
    """
    def has_permission(self, request, view):
        return (request.user and
                request.user.is_authenticated and
                hasattr(request.user, 'role') and
                request.user.role and
                request.user.role.name == 'CUSTOMER')

    def has_object_permission(self, request, view, obj):
        # Chỉ customer có thể đánh giá
        if not (hasattr(request.user, 'role') and
                request.user.role and
                request.user.role.name == 'CUSTOMER'):
            return False

        # Chỉ đánh giá đơn hàng của mình
        return obj.customer == request.user


class IsOwnerOfProfile(BasePermission):
    """
    Chỉ cho phép user chỉnh sửa profile của chính mình
    """
    def has_object_permission(self, request, view, obj):
        # Read permissions cho tất cả authenticated users
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write permissions chỉ cho chính user đó hoặc admin
        return (obj == request.user or
                request.user.is_staff or
                (hasattr(request.user, 'role') and
                 request.user.role and
                 request.user.role.name == 'ADMIN'))


class CanManageCart(BasePermission):
    """
    Chỉ customer mới có thể quản lý giỏ hàng
    """
    def has_permission(self, request, view):
        return (request.user and
                request.user.is_authenticated and
                hasattr(request.user, 'role') and
                request.user.role and
                request.user.role.name == 'CUSTOMER')

    def has_object_permission(self, request, view, obj):
        # Kiểm tra ownership dựa trên loại object
        if hasattr(obj, 'user'):  # Cart
            return obj.user == request.user
        elif hasattr(obj, 'cart'):  # SubCart
            return obj.cart.user == request.user
        elif hasattr(obj, 'subcart'):  # SubCartItem
            return obj.subcart.cart.user == request.user

        return False