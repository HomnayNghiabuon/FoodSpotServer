# Hướng dẫn cài đặt & chạy — FoodSpotServer (Backend)

## 1. Yêu cầu môi trường

| Thành phần | Phiên bản khuyến nghị |
|------------|----------------------|
| Python | 3.11+ |
| MySQL | 8.x |
| Tài khoản Cloudinary | để lưu trữ ảnh (tùy chọn khi dev) |

---

## 2. Tạo môi trường ảo & cài thư viện

```bash
python -m venv myenv
myenv\Scripts\activate          # Windows
# source myenv/bin/activate     # macOS/Linux

pip install -r requirements.txt
```

---

## 3. Cấu hình biến môi trường

Tạo file `.env` cùng cấp với `manage.py`:

```ini
# Database (MySQL)
DB_NAME=foodspot_db
DB_USER=root
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=3306

# Cloudinary (lưu trữ ảnh)
CLOUDINARY_CLOUD_NAME=your_cloud_name
CLOUDINARY_API_KEY=your_api_key
CLOUDINARY_API_SECRET=your_api_secret
```

Tạo trước database trong MySQL:

```sql
CREATE DATABASE foodspot_db CHARACTER SET utf8mb4;
```

> **Bảo mật:** file `.env` đã được liệt kê trong `.gitignore` — không commit lên repo.

---

## 4. Khởi tạo CSDL

```bash
python manage.py migrate
python manage.py createsuperuser
```

---

## 5. (Tùy chọn) Sinh dữ liệu mẫu & lệnh thống kê

Xem [../foodspots/management/commands/README_STATISTICS_COMMANDS.md](../foodspots/management/commands/README_STATISTICS_COMMANDS.md).

---

## 6. Chạy server

```bash
python manage.py runserver 0.0.0.0:8000
```

| Đường dẫn | Mục đích |
|-----------|----------|
| `http://localhost:8000/` | API gốc |
| `http://localhost:8000/admin/` | Django Admin |
| `http://localhost:8000/docs/` | Tài liệu API (DRF docs) |
| `http://localhost:8000/schema/` | API schema |

> Dùng `0.0.0.0:8000` để thiết bị di động trong cùng LAN truy cập được qua IP máy tính (cần cho [FoodSpotApp](https://github.com/HomnayNghiabuon/FoodSpotApp)).

---

## 7. Đăng ký OAuth2 Application

Để mobile app đăng nhập được, tạo một OAuth2 Application:

1. Vào Django Admin → **Django OAuth Toolkit → Applications → Add**.
2. Chọn `Client type = Confidential`, `Authorization grant type = Resource owner password-based`.
3. Lưu lại `Client ID` và `Client Secret` → đưa vào `.env` của FoodSpotApp.

---

## 8. Khắc phục sự cố

| Triệu chứng | Nguyên nhân & cách xử lý |
|-------------|--------------------------|
| `django.db.utils.OperationalError` | Sai thông tin MySQL trong `.env`, chưa tạo database, hoặc MySQL chưa chạy. |
| App không gọi được API | Server chưa chạy `0.0.0.0`, firewall chặn cổng 8000, hoặc khác mạng LAN. |
| Lỗi 401/403 | Token sai/hết hạn hoặc vai trò không đủ quyền. |
| Ảnh không tải lên | Thiếu/không đúng cấu hình Cloudinary trong `.env`. |

Xem thêm: [../FRONTEND_REACT_TROUBLESHOOTING.md](../FRONTEND_REACT_TROUBLESHOOTING.md).
