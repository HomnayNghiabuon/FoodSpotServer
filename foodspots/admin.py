# ================================
# FIX LỖI ADMIN 500 - CẬP NHẬT ADMIN.PY
# ================================

# Thay thế hoàn toàn nội dung file foodspots/admin.py:

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.safestring import mark_safe
from django.urls import reverse
from django.utils.html import format_html
from .models import *

# ================================
# USER ADMIN
# ================================

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'full_name', 'email', 'phone_number', 'get_role', 'is_active')
    list_filter = ('role', 'is_active', 'date_joined')
    search_fields = ('username', 'full_name', 'email', 'phone_number')
    ordering = ('-date_joined',)

    def get_role(self, obj):
        return obj.role.get_name_display() if obj.role else 'No role'
    get_role.short_description = 'Role'
    get_role.admin_order_field = 'role'

    fieldsets = BaseUserAdmin.fieldsets + (
        ('Thông tin bổ sung', {
            'fields': ('full_name', 'phone_number', 'date_of_birth', 'gender', 'avatar', 'role')
        }),
    )

# ================================
# ROLE & BASIC MODELS
# ================================

@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'get_display_name', 'description', 'user_count')
    list_filter = ('name',)
    search_fields = ('name', 'description')

    def get_display_name(self, obj):
        return obj.get_name_display()
    get_display_name.short_description = 'Display Name'

    def user_count(self, obj):
        return obj.user_set.count()
    user_count.short_description = 'Users Count'

@admin.register(OrderStatus)
class OrderStatusAdmin(admin.ModelAdmin):
    list_display = ('name', 'get_display_name', 'description', 'order_count')
    list_filter = ('name',)

    def get_display_name(self, obj):
        return obj.get_name_display()
    get_display_name.short_description = 'Display Name'

    def order_count(self, obj):
        return obj.order_set.count()
    order_count.short_description = 'Orders Count'

# ================================
# RESTAURANT SYSTEM
# ================================

class BranchInline(admin.TabularInline):
    model = Branch
    extra = 0
    fields = ('name', 'address', 'phone_number', 'is_open')

@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ('name', 'get_owner', 'phone_number', 'email', 'is_active', 'foods_count', 'branches_count')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'owner__full_name', 'owner__username')
    inlines = [BranchInline]

    def get_owner(self, obj):
        if obj.owner:
            return obj.owner.full_name or obj.owner.username
        return 'No owner'
    get_owner.short_description = 'Owner'
    get_owner.admin_order_field = 'owner__full_name'

    def foods_count(self, obj):
        return obj.foods.count()
    foods_count.short_description = 'Foods'

    def branches_count(self, obj):
        return obj.branches.count()
    branches_count.short_description = 'Branches'

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('name', 'get_restaurant', 'address', 'phone_number', 'is_open', 'created_at')
    list_filter = ('is_open', 'restaurant', 'created_at')
    search_fields = ('name', 'restaurant__name', 'address')

    def get_restaurant(self, obj):
        return obj.restaurant.name if obj.restaurant else 'No restaurant'
    get_restaurant.short_description = 'Restaurant'
    get_restaurant.admin_order_field = 'restaurant__name'

# ================================
# FOOD SYSTEM
# ================================

@admin.register(FoodCategory)
class FoodCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'is_active', 'foods_count')
    list_filter = ('is_active',)
    search_fields = ('name', 'description')

    def foods_count(self, obj):
        return obj.food_set.count()
    foods_count.short_description = 'Foods Count'

# Inline for Food Customizations
class CustomizationOptionInline(admin.TabularInline):
    model = CustomizationOption
    extra = 0
    fields = ('name', 'price_adjustment', 'display_order', 'is_available')

class FoodCustomizationAssignmentInline(admin.TabularInline):
    model = FoodCustomizationAssignment
    extra = 0
    fields = ('customization', 'is_required')
    show_change_link = True

@admin.register(Food)
class FoodAdmin(admin.ModelAdmin):
    list_display = ('name', 'get_restaurant', 'get_category', 'base_price', 'preparation_time', 'is_available', 'customizations_count')
    list_filter = ('category', 'is_available', 'restaurant', 'created_at')
    search_fields = ('name', 'restaurant__name', 'description')
    list_editable = ('is_available',)
    inlines = [FoodCustomizationAssignmentInline]

    def get_restaurant(self, obj):
        return obj.restaurant.name if obj.restaurant else 'No restaurant'
    get_restaurant.short_description = 'Restaurant'
    get_restaurant.admin_order_field = 'restaurant__name'

    def get_category(self, obj):
        return obj.category.name if obj.category else 'No category'
    get_category.short_description = 'Category'
    get_category.admin_order_field = 'category__name'

    def customizations_count(self, obj):
        return obj.customization_assignments.count()
    customizations_count.short_description = 'Customizations'

@admin.register(FoodCustomization)
class FoodCustomizationAdmin(admin.ModelAdmin):
    list_display = ('get_restaurant', 'name', 'customization_type', 'is_required', 'is_active', 'options_count')
    list_filter = ('customization_type', 'is_required', 'is_active', 'restaurant')
    search_fields = ('restaurant__name', 'name', 'description')
    inlines = [CustomizationOptionInline]

    def get_restaurant(self, obj):
        return obj.restaurant.name if obj.restaurant else 'No restaurant'
    get_restaurant.short_description = 'Restaurant'
    get_restaurant.admin_order_field = 'restaurant__name'

    def options_count(self, obj):
        return obj.options.count()
    options_count.short_description = 'Options'

@admin.register(CustomizationOption)
class CustomizationOptionAdmin(admin.ModelAdmin):
    list_display = ('name', 'get_customization', 'get_restaurant', 'price_adjustment', 'display_order', 'is_available', 'choice_count')
    list_filter = ('is_available', 'customization__restaurant')
    search_fields = ('name', 'customization__name', 'customization__restaurant__name')

    def get_customization(self, obj):
        return obj.customization.name if obj.customization else 'No customization'
    get_customization.short_description = 'Customization'

    def get_restaurant(self, obj):
        return obj.customization.restaurant.name if obj.customization and obj.customization.restaurant else 'No restaurant'
    get_restaurant.short_description = 'Restaurant'

    def choice_count(self, obj):
        return obj.customerchoicefoodcustomization_set.count()
    choice_count.short_description = 'Times Chosen'

@admin.register(FoodCustomizationAssignment)
class FoodCustomizationAssignmentAdmin(admin.ModelAdmin):
    list_display = ('get_food', 'get_customization', 'is_required', 'created_at')
    list_filter = ('is_required', 'customization__restaurant', 'food__restaurant')
    search_fields = ('food__name', 'customization__name')

    def get_food(self, obj):
        return obj.food.name if obj.food else 'No food'
    get_food.short_description = 'Food'

    def get_customization(self, obj):
        return obj.customization.name if obj.customization else 'No customization'
    get_customization.short_description = 'Customization'

@admin.register(BranchFood)
class BranchFoodAdmin(admin.ModelAdmin):
    list_display = ('get_branch', 'get_food', 'get_restaurant', 'is_available', 'stock_quantity', 'effective_price', 'created_at')
    list_filter = ('is_available', 'branch__restaurant', 'branch')
    search_fields = ('branch__name', 'food__name', 'branch__restaurant__name')

    def get_branch(self, obj):
        return obj.branch.name if obj.branch else 'No branch'
    get_branch.short_description = 'Branch'

    def get_food(self, obj):
        return obj.food.name if obj.food else 'No food'
    get_food.short_description = 'Food'

    def get_restaurant(self, obj):
        return obj.branch.restaurant.name if obj.branch and obj.branch.restaurant else 'No restaurant'
    get_restaurant.short_description = 'Restaurant'

# ================================
# CART SYSTEM
# ================================

class SubCartItemInline(admin.TabularInline):
    model = SubCartItem
    extra = 0
    fields = ('food', 'quantity', 'note')
    readonly_fields = ('created_at',)

class SubCartInline(admin.TabularInline):
    model = SubCart
    extra = 0
    fields = ('restaurant', 'created_at')
    readonly_fields = ('created_at',)
    show_change_link = True

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('get_user', 'items_count', 'restaurants_count', 'created_at', 'updated_at')
    list_filter = ('created_at', 'updated_at')
    search_fields = ('user__username', 'user__full_name')
    inlines = [SubCartInline]

    def get_user(self, obj):
        return obj.user.full_name or obj.user.username if obj.user else 'No user'
    get_user.short_description = 'User'
    get_user.admin_order_field = 'user__full_name'

    def items_count(self, obj):
        return sum([subcart.items.count() for subcart in obj.subcarts.all()])
    items_count.short_description = 'Total Items'

    def restaurants_count(self, obj):
        return obj.subcarts.count()
    restaurants_count.short_description = 'Restaurants'

@admin.register(SubCart)
class SubCartAdmin(admin.ModelAdmin):
    list_display = ('get_user', 'get_restaurant', 'items_count', 'created_at')
    list_filter = ('restaurant', 'created_at')
    search_fields = ('cart__user__username', 'restaurant__name')
    inlines = [SubCartItemInline]

    def get_user(self, obj):
        return obj.cart.user.full_name or obj.cart.user.username if obj.cart and obj.cart.user else 'No user'
    get_user.short_description = 'User'

    def get_restaurant(self, obj):
        return obj.restaurant.name if obj.restaurant else 'No restaurant'
    get_restaurant.short_description = 'Restaurant'

    def items_count(self, obj):
        return obj.items.count()
    items_count.short_description = 'Items'

@admin.register(SubCartItem)
class SubCartItemAdmin(admin.ModelAdmin):
    list_display = ('get_user', 'get_food', 'quantity', 'get_restaurant', 'created_at')
    list_filter = ('subcart__restaurant', 'created_at')
    search_fields = ('food__name', 'subcart__cart__user__username')

    def get_user(self, obj):
        return obj.subcart.cart.user.full_name if obj.subcart and obj.subcart.cart and obj.subcart.cart.user else 'No user'
    get_user.short_description = 'User'

    def get_food(self, obj):
        return obj.food.name if obj.food else 'No food'
    get_food.short_description = 'Food'

    def get_restaurant(self, obj):
        return obj.subcart.restaurant.name if obj.subcart and obj.subcart.restaurant else 'No restaurant'
    get_restaurant.short_description = 'Restaurant'

# ================================
# ORDER SYSTEM
# ================================

class OrderDetailInline(admin.TabularInline):
    model = OrderDetail
    extra = 0
    fields = ('food_name', 'food_price', 'quantity', 'subtotal')
    readonly_fields = ('subtotal',)

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_code', 'get_customer', 'get_restaurant', 'get_status', 'total_amount', 'payment_method', 'created_at')
    list_filter = ('status', 'payment_method', 'created_at', 'restaurant')
    search_fields = ('order_code', 'customer__username', 'customer__full_name', 'restaurant__name')
    readonly_fields = ('order_code', 'created_at', 'updated_at')
    inlines = [OrderDetailInline]

    def get_customer(self, obj):
        return obj.customer.full_name or obj.customer.username if obj.customer else 'No customer'
    get_customer.short_description = 'Customer'

    def get_restaurant(self, obj):
        return obj.restaurant.name if obj.restaurant else 'No restaurant'
    get_restaurant.short_description = 'Restaurant'

    def get_status(self, obj):
        return obj.status.get_name_display() if obj.status else 'No status'
    get_status.short_description = 'Status'

@admin.register(OrderDetail)
class OrderDetailAdmin(admin.ModelAdmin):
    list_display = ('get_order_code', 'food_name', 'food_price', 'quantity', 'subtotal', 'get_customer')
    list_filter = ('order__status', 'order__created_at')
    search_fields = ('food_name', 'order__order_code', 'order__customer__username')

    def get_order_code(self, obj):
        return obj.order.order_code if obj.order else 'No order'
    get_order_code.short_description = 'Order Code'

    def get_customer(self, obj):
        return obj.order.customer.full_name if obj.order and obj.order.customer else 'No customer'
    get_customer.short_description = 'Customer'

# ================================
# OTHER MODELS
# ================================

@admin.register(DeliveryInformation)
class DeliveryInformationAdmin(admin.ModelAdmin):
    list_display = ('address_name', 'get_user', 'phone_number', 'is_default', 'created_at')
    list_filter = ('is_default', 'created_at')
    search_fields = ('address_name', 'user__username', 'full_address')

    def get_user(self, obj):
        return obj.user.full_name or obj.user.username if obj.user else 'No user'
    get_user.short_description = 'User'

@admin.register(CustomerChoiceFoodCustomization)
class CustomerChoiceFoodCustomizationAdmin(admin.ModelAdmin):
    list_display = ('get_customer', 'get_food', 'get_customization', 'get_option', 'get_type')
    list_filter = ('customization_option__customization__name',)
    search_fields = ('customization_option__name',)

    def get_customer(self, obj):
        if obj.subcart_item and obj.subcart_item.subcart and obj.subcart_item.subcart.cart:
            user = obj.subcart_item.subcart.cart.user
            return user.full_name or user.username
        elif obj.order_detail and obj.order_detail.order:
            user = obj.order_detail.order.customer
            return user.full_name or user.username
        return 'No customer'
    get_customer.short_description = 'Customer'

    def get_food(self, obj):
        if obj.subcart_item and obj.subcart_item.food:
            return obj.subcart_item.food.name
        elif obj.order_detail:
            return obj.order_detail.food_name
        return 'No food'
    get_food.short_description = 'Food'

    def get_customization(self, obj):
        return obj.customization_option.customization.name if obj.customization_option and obj.customization_option.customization else 'No customization'
    get_customization.short_description = 'Customization'

    def get_option(self, obj):
        return obj.customization_option.name if obj.customization_option else 'No option'
    get_option.short_description = 'Option'

    def get_type(self, obj):
        if obj.subcart_item:
            return 'Cart Item'
        elif obj.order_detail:
            return 'Order Detail'
        return 'Unknown'
    get_type.short_description = 'Type'

@admin.register(FoodRating)
class FoodRatingAdmin(admin.ModelAdmin):
    list_display = ('get_customer', 'food_name', 'rating', 'get_order_code', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('food_name', 'customer__username', 'comment', 'order__order_code')

    def get_customer(self, obj):
        return obj.customer.full_name or obj.customer.username if obj.customer else 'No customer'
    get_customer.short_description = 'Customer'

    def get_order_code(self, obj):
        return obj.order.order_code if obj.order else 'No order'
    get_order_code.short_description = 'Order Code'