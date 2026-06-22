# FoodSpot — Backend API (FoodSpotServer)

> REST API cho hệ thống đặt & giao đồ ăn đa nhà hàng FoodSpot, xây dựng bằng **Django REST Framework**. Quản lý nhà hàng, chi nhánh, thực đơn, giỏ hàng, đơn hàng, đánh giá và thống kê, với phân quyền theo vai trò.

Đây là phần **server** của hệ thống FoodSpot, phục vụ ứng dụng di động [FoodSpotApp](https://github.com/HomnayNghiabuon/FoodSpotApp).

---

## 1. Công nghệ

| Hạng mục | Công nghệ |
|----------|-----------|
| Ngôn ngữ | Python |
| Framework | Django 5.1, Django REST Framework 3.15 |
| Xác thực | OAuth2 (django-oauth-toolkit) + JWT (djangorestframework-simplejwt) |
| CSDL | MySQL (utf8mb4) |
| Lưu trữ ảnh | Cloudinary |
| Tài liệu API | DRF docs / schema (drf-yasg) |
| Bản địa hóa | vi-VN, múi giờ Asia/Ho_Chi_Minh |

---

## 2. Bắt đầu nhanh

```bash
python -m venv myenv
myenv\Scripts\activate          # Windows  (source myenv/bin/activate trên macOS/Linux)
pip install -r requirements.txt

# Tạo file .env (xem docs/INSTALLATION.md), tạo database MySQL
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

- API gốc: `http://localhost:8000/`
- Django Admin: `http://localhost:8000/admin/`
- Tài liệu API: `http://localhost:8000/docs/`

> Hướng dẫn đầy đủ: [docs/INSTALLATION.md](docs/INSTALLATION.md).

---

## 3. Tài liệu

| Tài liệu | Nội dung |
|----------|----------|
| [docs/INSTALLATION.md](docs/INSTALLATION.md) | Cài đặt, cấu hình `.env`, khởi tạo CSDL, chạy server |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Kiến trúc, mô hình dữ liệu, luồng nghiệp vụ |
| [docs/API.md](docs/API.md) | Tham chiếu REST API đầy đủ |
| [foodspots/STATISTICS_API.md](foodspots/STATISTICS_API.md) | API thống kê & phân tích chi tiết |
| [foodspots/management/commands/README_STATISTICS_COMMANDS.md](foodspots/management/commands/README_STATISTICS_COMMANDS.md) | Lệnh quản trị thống kê |
| [FRONTEND_API_GUIDE.md](FRONTEND_API_GUIDE.md) | Hướng dẫn tích hợp frontend |

---

## 4. Cấu trúc dự án

```
.
├── manage.py
├── requirements.txt
├── FoodspotServer/         # Cấu hình Django (settings, urls gốc, wsgi/asgi)
├── foodspots/              # App chính
│   ├── models.py           # Toàn bộ model + index hiệu năng
│   ├── views.py            # ViewSets, API views, endpoint thống kê
│   ├── serializers.py      # DRF serializers
│   ├── permissions.py      # Phân quyền theo vai trò
│   ├── statistics.py       # Service phân tích & báo cáo
│   ├── urls.py             # Định tuyến API
│   └── management/         # Lệnh quản trị (sinh dữ liệu, thống kê)
├── templates/
└── docs/                   # Tài liệu dự án
```

---

## 5. Tính năng chính

- **Người dùng & vai trò:** Customer, Restaurant Owner, Admin (model `User` tùy biến)
- **Nhà hàng & chi nhánh:** quản lý đa chi nhánh, đánh giá tổng hợp cấp chi nhánh
- **Thực đơn & tùy chỉnh:** món ăn, nhóm tùy chỉnh (size/topping), lịch bán & khuyến mãi theo chi nhánh
- **Giỏ hàng:** một giỏ/người dùng, nhóm theo nhà hàng (subcart)
- **Đơn hàng:** quy trình trạng thái nghiêm ngặt, lưu snapshot món tại thời điểm đặt
- **Tìm kiếm theo GPS:** lọc chi nhánh/món theo bán kính (công thức Haversine)
- **Thống kê:** doanh thu, khách hàng, món ăn, vận hành; xuất CSV/JSON; caching nhiều mức

---

## 6. Liên kết

- **Mobile App:** [FoodSpotApp](https://github.com/HomnayNghiabuon/FoodSpotApp)

---

## 7. Bảo mật & ghi chú

Thông tin nhạy cảm (kết nối MySQL, khóa OAuth, Cloudinary) cấu hình qua biến môi trường trong file `.env` — **không** commit lên repo. File `.env`, virtualenv `myenv/` và các bản dump CSDL đã được loại trừ qua `.gitignore`.
