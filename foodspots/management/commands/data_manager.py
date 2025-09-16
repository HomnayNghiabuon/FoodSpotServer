from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.core import serializers
from django.apps import apps
from django.utils import timezone
from foodspots.models import *
import json
import os
from decimal import Decimal

User = get_user_model()

class Command(BaseCommand):
    help = 'Quản lý import/export dữ liệu'

    def add_arguments(self, parser):
        parser.add_argument(
            'action',
            type=str,
            choices=['export', 'import', 'validate'],
            help='Hành động: export, import, hoặc validate dữ liệu'
        )
        parser.add_argument(
            '--file',
            type=str,
            help='File path để export/import'
        )
        parser.add_argument(
            '--format',
            type=str,
            choices=['json', 'yaml'],
            default='json',
            help='Format file (json hoặc yaml)'
        )
        parser.add_argument(
            '--models',
            type=str,
            help='Danh sách models cần export (ngăn cách bằng dấu phẩy)'
        )
        parser.add_argument(
            '--exclude',
            type=str,
            help='Danh sách models cần loại trừ (ngăn cách bằng dấu phẩy)'
        )

    def handle(self, *args, **options):
        action = options['action']
        file_path = options['file']
        file_format = options['format']
        models_str = options.get('models')
        exclude_str = options.get('exclude')

        if action == 'export':
            self.export_data(file_path, file_format, models_str, exclude_str)
        elif action == 'import':
            self.import_data(file_path, file_format)
        elif action == 'validate':
            self.validate_data()

    def export_data(self, file_path, file_format, models_str, exclude_str):
        """Export dữ liệu ra file"""
        if not file_path:
            timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
            file_path = f'foodspots_export_{timestamp}.{file_format}'

        self.stdout.write(f'📤 Export dữ liệu vào {file_path}...')

        # Xác định models cần export
        models_to_export = self.get_models_to_export(models_str, exclude_str)

        # Export theo thứ tự dependencies
        export_data = {
            'metadata': {
                'export_time': timezone.now().isoformat(),
                'models_count': len(models_to_export),
                'format': file_format
            },
            'data': {}
        }

        total_records = 0
        for model in models_to_export:
            model_name = model.__name__
            queryset = model.objects.all()
            count = queryset.count()

            if count > 0:
                # Serialize model data
                serialized_data = serializers.serialize('json', queryset)
                export_data['data'][model_name] = json.loads(serialized_data)
                total_records += count

                self.stdout.write(f'  - {model_name}: {count} records')

        # Ghi file
        with open(file_path, 'w', encoding='utf-8') as f:
            if file_format == 'json':
                json.dump(export_data, f, ensure_ascii=False, indent=2, default=str)
            else:  # yaml
                import yaml
                yaml.dump(export_data, f, default_flow_style=False, allow_unicode=True)

        self.stdout.write(
            self.style.SUCCESS(f'✅ Đã export {total_records} records vào {file_path}')
        )

    def import_data(self, file_path, file_format):
        """Import dữ liệu từ file"""
        if not file_path or not os.path.exists(file_path):
            self.stdout.write(
                self.style.ERROR(f'❌ File không tồn tại: {file_path}')
            )
            return

        self.stdout.write(f'📥 Import dữ liệu từ {file_path}...')

        # Đọc file
        with open(file_path, 'r', encoding='utf-8') as f:
            if file_format == 'json':
                import_data = json.load(f)
            else:  # yaml
                import yaml
                import_data = yaml.load(f, Loader=yaml.SafeLoader)

        # Kiểm tra format
        if 'data' not in import_data:
            self.stdout.write(
                self.style.ERROR('❌ File format không đúng. Cần có trường "data"')
            )
            return

        # Import theo thứ tự dependencies
        models_order = [
            'Role', 'OrderStatus', 'User', 'Restaurant', 'Branch',
            'FoodCategory', 'Food', 'FoodCustomization', 'CustomizationOption',
            'FoodCustomizationAssignment', 'BranchFood', 'DeliveryInformation',
            'Cart', 'SubCart', 'SubCartItem', 'Order', 'OrderDetail',
            'CustomerChoiceFoodCustomization', 'FoodRating'
        ]

        total_imported = 0
        for model_name in models_order:
            if model_name in import_data['data']:
                model_data = import_data['data'][model_name]
                count = self.import_model_data(model_name, model_data)
                total_imported += count
                self.stdout.write(f'  - {model_name}: {count} records')

        self.stdout.write(
            self.style.SUCCESS(f'✅ Đã import {total_imported} records')
        )

    def import_model_data(self, model_name, model_data):
        """Import data cho 1 model"""
        try:
            # Lấy model class
            model_class = apps.get_model('foodspots', model_name)

            # Deserialize và save
            for obj in serializers.deserialize('json', json.dumps(model_data)):
                try:
                    obj.save()
                except Exception as e:
                    self.stdout.write(f'    ⚠️  Lỗi import record: {e}')

            return len(model_data)

        except Exception as e:
            self.stdout.write(f'    ❌ Lỗi import {model_name}: {e}')
            return 0

    def validate_data(self):
        """Validate tính nhất quán của dữ liệu"""
        self.stdout.write('🔍 Kiểm tra tính nhất quán dữ liệu...')

        issues = []

        # 1. Kiểm tra Users không có role
        users_no_role = User.objects.filter(role__isnull=True).count()
        if users_no_role > 0:
            issues.append(f'Có {users_no_role} users không có role')

        # 2. Kiểm tra Restaurants không có owner
        restaurants_no_owner = Restaurant.objects.filter(owner__isnull=True).count()
        if restaurants_no_owner > 0:
            issues.append(f'Có {restaurants_no_owner} restaurants không có owner')

        # 3. Kiểm tra Foods không có category
        foods_no_category = Food.objects.filter(category__isnull=True).count()
        if foods_no_category > 0:
            issues.append(f'Có {foods_no_category} foods không có category')

        # 4. Kiểm tra Foods không có trong branch nào
        foods_no_branch = Food.objects.exclude(
            id__in=BranchFood.objects.values_list('food_id', flat=True)
        ).count()
        if foods_no_branch > 0:
            issues.append(f'Có {foods_no_branch} foods không được assign vào branch nào')

        # 5. Kiểm tra Orders không có details
        orders_no_details = Order.objects.exclude(
            id__in=OrderDetail.objects.values_list('order_id', flat=True)
        ).count()
        if orders_no_details > 0:
            issues.append(f'Có {orders_no_details} orders không có details')

        # 6. Kiểm tra CustomizationOptions không có customization
        options_no_custom = CustomizationOption.objects.filter(
            customization__isnull=True
        ).count()
        if options_no_custom > 0:
            issues.append(f'Có {options_no_custom} options không có customization')

        # 7. Kiểm tra tính nhất quán giá
        price_issues = []
        for order_detail in OrderDetail.objects.all():
            if order_detail.food_price <= 0:
                price_issues.append(f'OrderDetail {order_detail.id} có giá <= 0')

        if price_issues:
            issues.extend(price_issues[:5])  # Chỉ hiện 5 lỗi đầu

        # 8. Kiểm tra delivery addresses mặc định
        users_no_default_address = []
        for user in User.objects.filter(role__name='CUSTOMER'):
            default_addresses = user.delivery_addresses.filter(is_default=True).count()
            if default_addresses == 0:
                users_no_default_address.append(user.username)
            elif default_addresses > 1:
                issues.append(f'User {user.username} có nhiều hơn 1 địa chỉ mặc định')

        if users_no_default_address:
            issues.append(f'Có {len(users_no_default_address)} users không có địa chỉ mặc định')

        # Tổng kết
        if issues:
            self.stdout.write(self.style.WARNING(f'⚠️  Tìm thấy {len(issues)} vấn đề:'))
            for issue in issues:
                self.stdout.write(f'  - {issue}')
        else:
            self.stdout.write(self.style.SUCCESS('✅ Dữ liệu nhất quán, không có vấn đề'))

        # Hiển thị thống kê tổng quan
        self.show_data_statistics()

    def show_data_statistics(self):
        """Hiển thị thống kê dữ liệu"""
        self.stdout.write('\n📊 Thống kê dữ liệu:')

        stats = [
            ('Users', User.objects.count()),
            ('Restaurants', Restaurant.objects.count()),
            ('Branches', Branch.objects.count()),
            ('Food Categories', FoodCategory.objects.count()),
            ('Foods', Food.objects.count()),
            ('Customizations', FoodCustomization.objects.count()),
            ('Customization Options', CustomizationOption.objects.count()),
            ('Orders', Order.objects.count()),
            ('Order Details', OrderDetail.objects.count()),
            ('Food Ratings', FoodRating.objects.count()),
        ]

        for name, count in stats:
            self.stdout.write(f'  - {name}: {count}')

        # Thống kê theo role
        self.stdout.write('\n👥 Thống kê Users theo Role:')
        for role in Role.objects.all():
            count = User.objects.filter(role=role).count()
            self.stdout.write(f'  - {role.get_name_display()}: {count}')

        # Thống kê orders theo status
        self.stdout.write('\n📦 Thống kê Orders theo Status:')
        for status in OrderStatus.objects.all():
            count = Order.objects.filter(status=status).count()
            if count > 0:
                self.stdout.write(f'  - {status.get_name_display()}: {count}')

    def get_models_to_export(self, models_str, exclude_str):
        """Lấy danh sách models cần export"""
        # Tất cả models của app foodspots
        all_models = [
            Role, OrderStatus, User, Restaurant, Branch,
            FoodCategory, Food, FoodCustomization, CustomizationOption,
            FoodCustomizationAssignment, BranchFood, DeliveryInformation,
            Cart, SubCart, SubCartItem, Order, OrderDetail,
            CustomerChoiceFoodCustomization, FoodRating
        ]

        if models_str:
            # Chỉ export các models được chỉ định
            model_names = [name.strip() for name in models_str.split(',')]
            models_to_export = []
            for model in all_models:
                if model.__name__ in model_names:
                    models_to_export.append(model)
        else:
            models_to_export = all_models

        if exclude_str:
            # Loại trừ các models được chỉ định
            exclude_names = [name.strip() for name in exclude_str.split(',')]
            models_to_export = [
                model for model in models_to_export
                if model.__name__ not in exclude_names
            ]

        return models_to_export