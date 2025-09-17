from rest_framework import serializers
from django.contrib.auth import authenticate
from django.db import models
from .models import *

class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'full_name', 'phone_number', 'password', 'password_confirm', 'gender', 'date_of_birth')

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Mật khẩu không khớp")
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')

        # Tạo user với role customer mặc định
        customer_role = Role.objects.get(name='CUSTOMER')
        user = User.objects.create(**validated_data, role=customer_role)
        user.set_password(password)
        user.save()

        # Tạo cart cho user
        Cart.objects.create(user=user)

        return user

class UserLoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()

    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')

        if username and password:
            user = authenticate(username=username, password=password)
            if not user:
                raise serializers.ValidationError('Thông tin đăng nhập không đúng')
            if not user.is_active:
                raise serializers.ValidationError('Tài khoản đã bị khóa')
            attrs['user'] = user
        return attrs

class UserProfileSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source='role.get_name_display', read_only=True)
    restaurant = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'full_name', 'phone_number', 'date_of_birth',
                  'gender', 'avatar', 'role_name', 'restaurant', 'created_at')
        read_only_fields = ('username', 'created_at')

    def get_restaurant(self, obj):
        """Trả về restaurant ID nếu user là restaurant owner"""
        if hasattr(obj, 'restaurant'):
            return obj.restaurant.id
        return None

class DeliveryInformationSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryInformation
        fields = '__all__'
        read_only_fields = ('user',)

class FoodCategorySerializer(serializers.ModelSerializer):
    foods_count = serializers.SerializerMethodField()
    restaurant_name = serializers.CharField(source='restaurant.name', read_only=True)

    class Meta:
        model = FoodCategory
        fields = ('id', 'name', 'description', 'image', 'is_active', 'display_order',
                  'restaurant', 'restaurant_name', 'foods_count', 'created_at', 'updated_at')
        read_only_fields = ('created_at', 'updated_at')

    def get_foods_count(self, obj):
        return obj.food_set.filter(is_available=True).count()

class FoodCategoryCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = FoodCategory
        fields = ('name', 'description', 'image', 'is_active', 'display_order', 'restaurant')

    def validate(self, attrs):
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            restaurant = attrs.get('restaurant')
            if restaurant and restaurant.owner != request.user:
                raise serializers.ValidationError("Bạn không có quyền tạo danh mục cho nhà hàng này")
        return attrs

class CustomizationOptionSerializer(serializers.ModelSerializer):
    customization_name = serializers.CharField(source='customization.name', read_only=True)

    class Meta:
        model = CustomizationOption
        fields = ('id', 'name', 'price_adjustment', 'display_order', 'is_available',
                  'customization', 'customization_name', 'created_at', 'updated_at')
        read_only_fields = ('created_at', 'updated_at')

class CustomizationOptionCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomizationOption
        fields = ('name', 'price_adjustment', 'display_order', 'is_available', 'customization')

    def validate(self, attrs):
        customization = attrs.get('customization')
        name = attrs.get('name')

        # Check for duplicate name within the same customization
        if customization and name:
            # For updates, exclude current instance
            queryset = CustomizationOption.objects.filter(
                customization=customization,
                name=name
            )
            if self.instance:
                queryset = queryset.exclude(pk=self.instance.pk)

            if queryset.exists():
                raise serializers.ValidationError({
                    'name': f'Lựa chọn "{name}" đã tồn tại trong tùy chỉnh này'
                })

        return attrs

class FoodCustomizationSerializer(serializers.ModelSerializer):
    options = CustomizationOptionSerializer(many=True, read_only=True)
    restaurant_name = serializers.CharField(source='restaurant.name', read_only=True)
    options_count = serializers.SerializerMethodField()

    class Meta:
        model = FoodCustomization
        fields = ('id', 'name', 'description', 'customization_type', 'is_required',
                  'display_order', 'is_active', 'restaurant', 'restaurant_name',
                  'options', 'options_count', 'created_at', 'updated_at')
        read_only_fields = ('created_at', 'updated_at')

    def get_options_count(self, obj):
        return obj.options.filter(is_available=True).count()

class FoodCustomizationCreateUpdateSerializer(serializers.ModelSerializer):
    # Thêm read_only=True để không yêu cầu từ frontend
    restaurant = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = FoodCustomization
        fields = ('id', 'name', 'description', 'customization_type', 'is_required',
                  'display_order', 'is_active', 'restaurant')

    def validate(self, attrs):
        # Bỏ validation restaurant vì đã tự động gán trong perform_create
        return attrs

class RestaurantSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source='owner.full_name', read_only=True)
    foods_count = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    branches = serializers.SerializerMethodField()

    class Meta:
        model = Restaurant
        fields = ('id', 'name', 'description', 'avatar', 'phone_number', 'email',
                  'is_active', 'owner_name', 'foods_count', 'average_rating', 'branches')

    def get_foods_count(self, obj):
        return obj.foods.filter(is_available=True).count()

    def get_average_rating(self, obj):
        ratings = FoodRating.objects.filter(order__restaurant=obj)
        if ratings.exists():
            return round(ratings.aggregate(avg=models.Avg('rating'))['avg'], 1)
        return 0

    def get_branches(self, obj):
        return BranchSerializer(obj.branches.all(), many=True).data

class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = ('id', 'name', 'address', 'phone_number', 'opening_time', 'closing_time', 'is_open')

class FoodCustomizationAssignmentSerializer(serializers.ModelSerializer):
    customization_name = serializers.CharField(source='customization.name', read_only=True)
    customization_type = serializers.CharField(source='customization.customization_type', read_only=True)
    customization_details = FoodCustomizationSerializer(source='customization', read_only=True)

    class Meta:
        model = FoodCustomizationAssignment
        fields = ('id', 'customization', 'customization_name', 'customization_type',
                  'is_required', 'customization_details', 'created_at')

class BranchFoodSerializer(serializers.ModelSerializer):
    food_name = serializers.CharField(source='food.name', read_only=True)
    food_image = serializers.ImageField(source='food.image', read_only=True)
    food_base_price = serializers.DecimalField(source='food.base_price', max_digits=10, decimal_places=2, read_only=True)
    branch_name = serializers.CharField(source='branch.name', read_only=True)

    class Meta:
        model = BranchFood
        fields = ('id', 'branch', 'branch_name', 'food', 'food_name', 'food_image',
                  'food_base_price', 'is_available', 'stock_quantity', 'daily_limit',
                  'price_override', 'effective_price', 'created_at', 'updated_at')
        read_only_fields = ('effective_price', 'created_at', 'updated_at')

class BranchFoodCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = BranchFood
        fields = ('branch', 'food', 'is_available', 'stock_quantity', 'daily_limit', 'price_override')

    def validate(self, attrs):
        branch = attrs.get('branch')
        food = attrs.get('food')
        if branch and food and branch.restaurant != food.restaurant:
            raise serializers.ValidationError("Món ăn và chi nhánh phải thuộc cùng một nhà hàng")
        return attrs

class FoodSerializer(serializers.ModelSerializer):
    restaurant_name = serializers.CharField(source='restaurant.name', read_only=True)
    restaurant_id = serializers.IntegerField(source='restaurant.id', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    assigned_customizations = FoodCustomizationAssignmentSerializer(source='customization_assignments', many=True, read_only=True)
    branch_assignments = BranchFoodSerializer(many=True, read_only=True)
    average_rating = serializers.SerializerMethodField()
    total_reviews = serializers.SerializerMethodField()

    class Meta:
        model = Food
        fields = ('id', 'name', 'description', 'image', 'base_price', 'preparation_time',
                  'is_available', 'restaurant', 'restaurant_name', 'restaurant_id',
                  'category', 'category_name', 'assigned_customizations', 'branch_assignments',
                  'average_rating', 'total_reviews', 'created_at', 'updated_at')
        read_only_fields = ('created_at', 'updated_at')

    def get_average_rating(self, obj):
        ratings = FoodRating.objects.filter(food_name=obj.name)
        if ratings.exists():
            return round(ratings.aggregate(avg=models.Avg('rating'))['avg'], 1)
        return 0

    def get_total_reviews(self, obj):
        return FoodRating.objects.filter(food_name=obj.name).count()

class FoodCreateUpdateSerializer(serializers.ModelSerializer):
    restaurant = serializers.PrimaryKeyRelatedField(read_only=True)
    customization_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        allow_empty=True
    )

    class Meta:
        model = Food
        fields = ('name', 'description', 'image', 'base_price', 'preparation_time',
                  'is_available', 'restaurant', 'category', 'customization_ids')

    def validate(self, attrs):
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            try:
                restaurant = Restaurant.objects.get(owner=request.user)
            except Restaurant.DoesNotExist:
                raise serializers.ValidationError("Bạn chưa có nhà hàng")

            category = attrs.get('category')
            if category and category.restaurant and category.restaurant != restaurant:
                raise serializers.ValidationError("Danh mục phải thuộc cùng nhà hàng với món ăn")

        return attrs


    def create(self, validated_data):
        customization_ids = validated_data.pop('customization_ids', [])
        food = Food.objects.create(**validated_data)

        # Gán customizations cho food
        for customization_id in customization_ids:
            try:
                customization = FoodCustomization.objects.get(
                    id=customization_id,
                    restaurant=food.restaurant
                )
                FoodCustomizationAssignment.objects.create(
                    food=food,
                    customization=customization
                )
            except FoodCustomization.DoesNotExist:
                pass

        return food

    def update(self, instance, validated_data):
        customization_ids = validated_data.pop('customization_ids', None)

        # Update food fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Update customizations if provided
        if customization_ids is not None:
            instance.customization_assignments.all().delete()
            for customization_id in customization_ids:
                try:
                    customization = FoodCustomization.objects.get(
                        id=customization_id,
                        restaurant=instance.restaurant
                    )
                    FoodCustomizationAssignment.objects.create(
                        food=instance,
                        customization=customization
                    )
                except FoodCustomization.DoesNotExist:
                    pass

        return instance

class CustomerChoiceSerializer(serializers.ModelSerializer):
    option_name = serializers.CharField(source='customization_option.name', read_only=True)
    additional_price = serializers.DecimalField(source='customization_option.additional_price', max_digits=10, decimal_places=2, read_only=True)
    customization_name = serializers.CharField(source='customization_option.customization.name', read_only=True)

    class Meta:
        model = CustomerChoiceFoodCustomization
        fields = ('customization_option', 'option_name', 'additional_price', 'customization_name')

class SubCartItemSerializer(serializers.ModelSerializer):
    food_name = serializers.CharField(source='food.name', read_only=True)
    food_price = serializers.DecimalField(source='food.base_price', max_digits=10, decimal_places=2, read_only=True)
    food_image = serializers.ImageField(source='food.image', read_only=True)
    customization_choices = CustomerChoiceSerializer(many=True, read_only=True)
    item_total = serializers.SerializerMethodField()

    class Meta:
        model = SubCartItem
        fields = ('id', 'food', 'food_name', 'food_price', 'food_image', 'quantity',
                  'note', 'customization_choices', 'item_total')

    def get_item_total(self, obj):
        base_total = obj.food.base_price * obj.quantity
        customization_total = sum([
            choice.customization_option.additional_price * obj.quantity
            for choice in obj.customization_choices.all()
        ])
        return base_total + customization_total

class SubCartSerializer(serializers.ModelSerializer):
    restaurant_name = serializers.CharField(source='restaurant.name', read_only=True)
    restaurant_image = serializers.ImageField(source='restaurant.avatar', read_only=True)
    items = SubCartItemSerializer(many=True, read_only=True)
    subtotal = serializers.SerializerMethodField()

    class Meta:
        model = SubCart
        fields = ('id', 'restaurant', 'restaurant_name', 'restaurant_image', 'items', 'subtotal')

    def get_subtotal(self, obj):
        total = 0
        for item in obj.items.all():
            base_total = item.food.base_price * item.quantity
            customization_total = sum([
                choice.customization_option.additional_price * item.quantity
                for choice in item.customization_choices.all()
            ])
            total += base_total + customization_total
        return total

class CartSerializer(serializers.ModelSerializer):
    subcarts = SubCartSerializer(many=True, read_only=True)
    total_amount = serializers.SerializerMethodField()
    total_items = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ('id', 'subcarts', 'total_amount', 'total_items', 'updated_at')

    def get_total_amount(self, obj):
        return sum([subcart.subtotal for subcart in obj.subcarts.all()])

    def get_total_items(self, obj):
        return sum([item.quantity for subcart in obj.subcarts.all() for item in subcart.items.all()])

# Serializer cho thêm vào giỏ hàng
class AddToCartSerializer(serializers.Serializer):
    food_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1, default=1)
    note = serializers.CharField(required=False, allow_blank=True)
    customization_options = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        allow_empty=True
    )

class OrderDetailSerializer(serializers.ModelSerializer):
    customization_choices = CustomerChoiceSerializer(many=True, read_only=True)

    class Meta:
        model = OrderDetail
        fields = ('id', 'food_name', 'food_image', 'food_price', 'quantity',
                  'customizations', 'note', 'subtotal', 'customization_choices')

class OrderSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    restaurant_name = serializers.CharField(source='restaurant.name', read_only=True)
    restaurant_image = serializers.ImageField(source='restaurant.avatar', read_only=True)
    status_display = serializers.CharField(source='status.get_name_display', read_only=True)
    details = OrderDetailSerializer(many=True, read_only=True)
    can_cancel = serializers.SerializerMethodField()
    can_rate = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ('id', 'order_code', 'customer_name', 'restaurant_name', 'restaurant_image',
                  'delivery_name', 'delivery_phone', 'delivery_address', 'payment_method',
                  'subtotal', 'delivery_fee', 'total_amount', 'status', 'status_display',
                  'note', 'rejection_reason', 'details', 'can_cancel', 'can_rate',
                  'created_at', 'confirmed_at', 'delivered_at')

    def get_can_cancel(self, obj):
        return obj.status.name in ['PENDING', 'CONFIRMED']

    def get_can_rate(self, obj):
        return obj.status.name == 'DELIVERED'

class CreateOrderSerializer(serializers.Serializer):
    delivery_information_id = serializers.IntegerField()
    payment_method = serializers.ChoiceField(choices=Order.PAYMENT_METHODS)
    note = serializers.CharField(required=False, allow_blank=True)

class FoodRatingSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    customer_avatar = serializers.ImageField(source='customer.avatar', read_only=True)

    class Meta:
        model = FoodRating
        fields = ('id', 'food_name', 'rating', 'comment', 'customer_name', 'customer_avatar', 'created_at')

class CreateRatingSerializer(serializers.ModelSerializer):
    class Meta:
        model = FoodRating
        fields = ('order', 'food_name', 'rating', 'comment')

    def validate(self, attrs):
        order = attrs['order']
        if order.customer != self.context['request'].user:
            raise serializers.ValidationError("Bạn không có quyền đánh giá đơn hàng này")
        if order.status.name != 'DELIVERED':
            raise serializers.ValidationError("Chỉ có thể đánh giá đơn hàng đã giao")
        return attrs

class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = '__all__'

class OrderStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderStatus
        fields = '__all__'

class BranchSerializer(serializers.ModelSerializer):
    restaurant_name = serializers.CharField(source='restaurant.name', read_only=True)

    class Meta:
        model = Branch
        fields = '__all__'