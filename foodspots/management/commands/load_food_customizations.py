from django.core.management.base import BaseCommand
from foodspots.models import (
    Food, FoodCustomization, CustomizationOption,
    SubCartItem, OrderDetail, CustomerChoiceFoodCustomization,
    Cart, Order
)
from decimal import Decimal
import random

class Command(BaseCommand):
    help = 'Load food customization data'

    def handle(self, *args, **options):
        self.stdout.write('Bắt đầu tạo dữ liệu tùy chỉnh món ăn...')

        # Tạo customizations cho tất cả món ăn
        self.create_food_customizations()

        # Tạo customer choices cho cart items và order details
        self.create_customer_choices()

        self.stdout.write(
            self.style.SUCCESS('✅ Đã tạo xong dữ liệu tùy chỉnh món ăn!')
        )

    def create_food_customizations(self):
        """Tạo các nhóm tùy chỉnh và options cho món ăn"""

        # Template tùy chỉnh cho từng loại món ăn
        customization_templates = {
            'Phở': [
                {
                    'name': 'Size',
                    'is_required': True,
                    'allow_multiple': False,
                    'options': [
                        ('Nhỏ', 0),
                        ('Vừa', 5000),
                        ('Lớn', 10000),
                        ('Đại', 15000)
                    ]
                },
                {
                    'name': 'Thịt thêm',
                    'is_required': False,
                    'allow_multiple': True,
                    'options': [
                        ('Thịt bò thêm', 15000),
                        ('Gân', 10000),
                        ('Sách', 12000),
                        ('Viên bò', 8000),
                        ('Trứng', 5000)
                    ]
                },
                {
                    'name': 'Rau gia vị',
                    'is_required': False,
                    'allow_multiple': True,
                    'options': [
                        ('Rau thêm', 3000),
                        ('Hành lá', 0),
                        ('Ngò gai', 0),
                        ('Giá đỗ', 2000)
                    ]
                }
            ],
            'Cơm': [
                {
                    'name': 'Size',
                    'is_required': True,
                    'allow_multiple': False,
                    'options': [
                        ('Bình thường', 0),
                        ('Thêm cơm', 3000),
                        ('Ít cơm', 0)
                    ]
                },
                {
                    'name': 'Thêm món',
                    'is_required': False,
                    'allow_multiple': True,
                    'options': [
                        ('Thêm sườn', 15000),
                        ('Thêm chả', 8000),
                        ('Thêm bì', 5000),
                        ('Thêm trứng ốp la', 5000),
                        ('Thêm dưa chua', 2000)
                    ]
                }
            ],
            'Bún': [
                {
                    'name': 'Độ cay',
                    'is_required': True,
                    'allow_multiple': False,
                    'options': [
                        ('Không cay', 0),
                        ('Cay nhẹ', 0),
                        ('Cay vừa', 0),
                        ('Cay nhiều', 0),
                        ('Cay đặc biệt', 0)
                    ]
                },
                {
                    'name': 'Size',
                    'is_required': False,
                    'allow_multiple': False,
                    'options': [
                        ('Nhỏ', -5000),
                        ('Vừa', 0),
                        ('Lớn', 8000)
                    ]
                },
                {
                    'name': 'Thêm topping',
                    'is_required': False,
                    'allow_multiple': True,
                    'options': [
                        ('Thêm thịt bò', 12000),
                        ('Thêm chả cua', 10000),
                        ('Thêm giò heo', 8000),
                        ('Thêm tôm', 15000)
                    ]
                }
            ],
            'Bánh mì': [
                {
                    'name': 'Rau cần tây',
                    'is_required': True,
                    'allow_multiple': False,
                    'options': [
                        ('Có rau cần tây', 0),
                        ('Không rau cần tây', 0),
                        ('Thêm rau', 2000)
                    ]
                },
                {
                    'name': 'Độ cay',
                    'is_required': False,
                    'allow_multiple': False,
                    'options': [
                        ('Không cay', 0),
                        ('Cay vừa', 0),
                        ('Cay nhiều', 0)
                    ]
                },
                {
                    'name': 'Thêm món',
                    'is_required': False,
                    'allow_multiple': True,
                    'options': [
                        ('Thêm pate', 3000),
                        ('Thêm thịt', 8000),
                        ('Thêm trứng ốp la', 5000),
                        ('Thêm phô mai', 5000)
                    ]
                }
            ],
            'Lẩu': [
                {
                    'name': 'Size',
                    'is_required': True,
                    'allow_multiple': False,
                    'options': [
                        ('2-3 người', 0),
                        ('4-5 người', 50000),
                        ('6-8 người', 100000),
                        ('Trên 8 người', 150000)
                    ]
                },
                {
                    'name': 'Độ cay',
                    'is_required': True,
                    'allow_multiple': False,
                    'options': [
                        ('Không cay', 0),
                        ('Cay nhẹ', 0),
                        ('Cay vừa', 0),
                        ('Cay nhiều', 0)
                    ]
                },
                {
                    'name': 'Thêm hải sản',
                    'is_required': False,
                    'allow_multiple': True,
                    'options': [
                        ('Thêm tôm', 30000),
                        ('Thêm cua', 25000),
                        ('Thêm mực', 20000),
                        ('Thêm cá', 25000)
                    ]
                }
            ],
            'Đồ uống': [
                {
                    'name': 'Đá',
                    'is_required': False,
                    'allow_multiple': False,
                    'options': [
                        ('Bình thường', 0),
                        ('Ít đá', 0),
                        ('Nhiều đá', 0),
                        ('Không đá', 0)
                    ]
                },
                {
                    'name': 'Độ ngọt',
                    'is_required': False,
                    'allow_multiple': False,
                    'options': [
                        ('Bình thường', 0),
                        ('Ít đường', 0),
                        ('Nhiều đường', 0),
                        ('Không đường', 0)
                    ]
                },
                {
                    'name': 'Topping',
                    'is_required': False,
                    'allow_multiple': True,
                    'options': [
                        ('Trân châu', 5000),
                        ('Thạch', 3000),
                        ('Pudding', 5000),
                        ('Kem', 8000)
                    ]
                }
            ]
        }

        # Tạo customizations cho tất cả món ăn
        foods = Food.objects.all()

        for food in foods:
            category_name = food.category.name if food.category else 'Đồ uống'

            # Tìm template phù hợp
            template = None
            for template_name, template_data in customization_templates.items():
                if template_name in category_name:
                    template = template_data
                    break

            # Nếu không tìm thấy template cụ thể, dùng template cơ bản
            if not template:
                if 'Mì' in category_name or 'Gỏi' in category_name:
                    template = customization_templates['Bún']  # Tương tự bún
                elif 'Nướng' in category_name or 'Chả' in category_name:
                    template = customization_templates['Cơm']  # Tương tự cơm
                else:
                    template = customization_templates['Đồ uống']  # Mặc định

            # Tạo customizations
            for custom_data in template:
                customization, created = FoodCustomization.objects.get_or_create(
                    food=food,
                    name=custom_data['name'],
                    defaults={
                        'is_required': custom_data['is_required'],
                        'allow_multiple': custom_data['allow_multiple']
                    }
                )

                if created:
                    # Tạo options
                    for option_name, price in custom_data['options']:
                        CustomizationOption.objects.create(
                            customization=customization,
                            name=option_name,
                            additional_price=Decimal(str(price)),
                            is_available=True
                        )

                    self.stdout.write(f'Tạo tùy chỉnh "{custom_data["name"]}" cho {food.name}')

    def create_customer_choices(self):
        """Tạo lựa chọn tùy chỉnh của khách hàng cho cart items và order details"""

        # Tạo choices cho cart items
        cart_items = SubCartItem.objects.all()
        for item in cart_items:
            self.create_choices_for_food(item.food, subcart_item=item)

        # Tạo choices cho order details
        order_details = OrderDetail.objects.all()
        for detail in order_details:
            # Tìm food tương ứng với order detail
            food = Food.objects.filter(name=detail.food_name).first()
            if food:
                self.create_choices_for_food(food, order_detail=detail)

        self.stdout.write(f'Tạo lựa chọn tùy chỉnh cho {cart_items.count()} cart items và {order_details.count()} order details')

    def create_choices_for_food(self, food, subcart_item=None, order_detail=None):
        """Tạo lựa chọn tùy chỉnh cho một món ăn cụ thể"""
        customizations = food.customizations.all()

        for customization in customizations:
            options = customization.options.filter(is_available=True)

            if not options.exists():
                continue

            # Nếu bắt buộc chọn hoặc 70% khả năng chọn
            if customization.is_required or random.random() < 0.7:
                if customization.allow_multiple:
                    # Cho phép chọn nhiều: chọn 1-3 options ngẫu nhiên
                    selected_options = random.sample(
                        list(options),
                        min(random.randint(1, 3), options.count())
                    )
                else:
                    # Chỉ chọn 1: chọn ngẫu nhiên 1 option
                    selected_options = [random.choice(options)]

                # Tạo CustomerChoiceFoodCustomization
                for option in selected_options:
                    CustomerChoiceFoodCustomization.objects.get_or_create(
                        subcart_item=subcart_item,
                        order_detail=order_detail,
                        customization_option=option
                    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear-customizations',
            action='store_true',
            help='Clear existing customization data before loading new data',
        )

    def handle(self, *args, **options):
        if options['clear_customizations']:
            self.stdout.write('Xóa dữ liệu tùy chỉnh cũ...')
            CustomerChoiceFoodCustomization.objects.all().delete()
            CustomizationOption.objects.all().delete()
            FoodCustomization.objects.all().delete()

        self.stdout.write('Bắt đầu tạo dữ liệu tùy chỉnh món ăn...')

        # Tạo customizations cho tất cả món ăn
        self.create_food_customizations()

        # Tạo customer choices cho cart items và order details
        self.create_customer_choices()

        # In thống kê
        self.print_customization_statistics()

        self.stdout.write(
            self.style.SUCCESS('✅ Đã tạo xong dữ liệu tùy chỉnh món ăn!')
        )

    def print_customization_statistics(self):
        """In thống kê dữ liệu tùy chỉnh"""
        self.stdout.write('\n=== THỐNG KÊ TÙY CHỈNH ===')
        self.stdout.write(f'Food Customizations: {FoodCustomization.objects.count()}')
        self.stdout.write(f'Customization Options: {CustomizationOption.objects.count()}')
        self.stdout.write(f'Customer Choices: {CustomerChoiceFoodCustomization.objects.count()}')

        # Thống kê theo loại tùy chỉnh
        from django.db.models import Count
        customization_stats = FoodCustomization.objects.values('name').annotate(
            count=Count('id')
        ).order_by('-count')

        self.stdout.write('\nTùy chỉnh phổ biến:')
        for stat in customization_stats[:5]:
            self.stdout.write(f'  {stat["name"]}: {stat["count"]} món ăn')

        self.stdout.write('===========================\n')