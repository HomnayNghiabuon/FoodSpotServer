from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import connection
from django.conf import settings
from foodspots.models import *
import os

User = get_user_model()

class Command(BaseCommand):
    help = 'Reset database và migrations'

    def add_arguments(self, parser):
        parser.add_argument(
            '--hard-reset',
            action='store_true',
            help='Xóa tất cả migrations và reset hoàn toàn database'
        )
        parser.add_argument(
            '--keep-superuser',
            action='store_true',
            help='Giữ lại superuser sau khi reset'
        )
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Xác nhận thực hiện reset (bắt buộc)'
        )

    def handle(self, *args, **options):
        hard_reset = options['hard_reset']
        keep_superuser = options['keep_superuser']
        confirm = options['confirm']

        if not confirm:
            self.stdout.write(
                self.style.ERROR('❌ Phải sử dụng --confirm để xác nhận reset database')
            )
            return

        self.stdout.write(
            self.style.WARNING('⚠️  CẢNH BÁO: Thao tác này sẽ xóa TẤT CẢ dữ liệu!')
        )

        if hard_reset:
            self.stdout.write('🗑️  Hard reset: Xóa migrations và reset hoàn toàn...')
            self.hard_reset_database()
        else:
            self.stdout.write('🧹 Soft reset: Chỉ xóa dữ liệu...')

        # Backup superuser info nếu cần
        superuser_info = None
        if keep_superuser:
            try:
                superuser = User.objects.filter(is_superuser=True).first()
                if superuser:
                    superuser_info = {
                        'username': superuser.username,
                        'email': superuser.email,
                        'full_name': superuser.full_name,
                        'phone_number': superuser.phone_number
                    }
            except:
                pass

        # Reset data
        self.clear_all_data()

        if hard_reset:
            # Re-run migrations
            self.stdout.write('🔄 Chạy lại migrations...')
            self.run_migrations()

        # Recreate superuser nếu cần
        if keep_superuser and superuser_info:
            self.recreate_superuser(superuser_info)

        self.stdout.write(
            self.style.SUCCESS('✅ Đã reset database hoàn thành!')
        )

    def hard_reset_database(self):
        """Xóa tất cả migrations và reset hoàn toàn"""
        import shutil

        # Xóa migration files (trừ __init__.py)
        migrations_dir = 'foodspots/migrations'
        if os.path.exists(migrations_dir):
            for filename in os.listdir(migrations_dir):
                if filename != '__init__.py' and filename.endswith('.py'):
                    file_path = os.path.join(migrations_dir, filename)
                    os.remove(file_path)
                    self.stdout.write(f'  - Xóa migration: {filename}')

        # Xóa __pycache__ trong migrations
        pycache_dir = os.path.join(migrations_dir, '__pycache__')
        if os.path.exists(pycache_dir):
            shutil.rmtree(pycache_dir)

        # Drop tất cả tables
        self.drop_all_tables()

    def drop_all_tables(self):
        """Xóa tất cả tables trong database"""
        with connection.cursor() as cursor:
            # Lấy danh sách tất cả tables
            cursor.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = %s
                AND table_type = 'BASE TABLE'
            """, [settings.DATABASES['default']['NAME']])

            tables = [row[0] for row in cursor.fetchall()]

            if tables:
                # Tắt foreign key checks
                cursor.execute('SET FOREIGN_KEY_CHECKS = 0')

                # Xóa từng table
                for table in tables:
                    try:
                        cursor.execute(f'DROP TABLE `{table}`')
                        self.stdout.write(f'  - Xóa table: {table}')
                    except Exception as e:
                        self.stdout.write(f'  - Lỗi xóa table {table}: {e}')

                # Bật lại foreign key checks
                cursor.execute('SET FOREIGN_KEY_CHECKS = 1')

    def clear_all_data(self):
        """Xóa tất cả dữ liệu từ database"""
        self.stdout.write('🧹 Xóa tất cả dữ liệu...')

        # Danh sách các models theo thứ tự dependencies
        models_to_clear = [
            CustomerChoiceFoodCustomization,
            FoodRating,
            OrderDetail,
            Order,
            SubCartItem,
            SubCart,
            Cart,
            BranchFood,
            FoodCustomizationAssignment,
            CustomizationOption,
            FoodCustomization,
            Food,
            FoodCategory,
            Branch,
            Restaurant,
            DeliveryInformation,
            User,
            OrderStatus,
            Role,
        ]

        with connection.cursor() as cursor:
            # Tắt foreign key checks để tránh lỗi dependencies
            cursor.execute('SET FOREIGN_KEY_CHECKS = 0')

            total_deleted = 0
            for model in models_to_clear:
                try:
                    count = model.objects.count()
                    if count > 0:
                        model.objects.all().delete()
                        total_deleted += count
                        self.stdout.write(f'  - Xóa {count} records từ {model.__name__}')
                except Exception as e:
                    self.stdout.write(f'  - Lỗi xóa {model.__name__}: {e}')

            # Bật lại foreign key checks
            cursor.execute('SET FOREIGN_KEY_CHECKS = 1')

            self.stdout.write(f'  ✓ Tổng cộng đã xóa {total_deleted} records')

    def run_migrations(self):
        """Chạy migrations"""
        from django.core.management import call_command

        # Tạo migrations mới
        self.stdout.write('📝 Tạo migrations mới...')
        call_command('makemigrations', 'foodspots')

        # Chạy migrations
        self.stdout.write('⚡ Chạy migrations...')
        call_command('migrate')

    def recreate_superuser(self, superuser_info):
        """Tạo lại superuser"""
        try:
            # Tạo role admin nếu chưa có
            admin_role, created = Role.objects.get_or_create(
                name='ADMIN',
                defaults={'description': 'Quản trị viên'}
            )

            # Tạo superuser
            superuser = User.objects.create_user(
                username=superuser_info['username'],
                email=superuser_info['email'],
                password='admin123',  # Reset password
                full_name=superuser_info['full_name'],
                phone_number=superuser_info['phone_number'],
                role=admin_role,
                is_staff=True,
                is_superuser=True
            )

            self.stdout.write(f'  ✓ Đã tạo lại superuser: {superuser.username}')
            self.stdout.write(f'  ⚠️  Password đã được reset: admin123')

        except Exception as e:
            self.stdout.write(f'  ❌ Lỗi tạo lại superuser: {e}')