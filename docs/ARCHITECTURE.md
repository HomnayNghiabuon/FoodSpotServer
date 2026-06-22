# Kiến trúc — FoodSpotServer (Backend)

Tài liệu mô tả kiến trúc, mô hình dữ liệu và các luồng nghiệp vụ của backend FoodSpot.

---

## 1. Tổng quan

FoodSpotServer là backend REST API trong kiến trúc **client–server**, phục vụ ứng dụng di động [FoodSpotApp](https://github.com/HomnayNghiabuon/FoodSpotApp).

```
┌──────────────────────────┐                       ┌────────────────────────────┐
│        FoodSpotApp        │   REST + OAuth2/JWT    │       FoodSpotServer         │
│  (React Native + Expo)    │ ──────────────────────▶│   (Django REST Framework)    │
└──────────────────────────┘                        └──────────────┬───────────────┘
                                          ┌────────────────────────┼────────────────────────┐
                                          ▼                        ▼                        ▼
                                    ┌───────────┐           ┌────────────┐          ┌──────────────┐
                                    │   MySQL   │           │ Cloudinary │          │ OAuth2 / JWT │
                                    │  (data)   │           │  (images)  │          │   (auth)     │
                                    └───────────┘           └────────────┘          └──────────────┘
```

---

## 2. Cấu trúc dự án

```
.
├── manage.py
├── FoodspotServer/        # Cấu hình Django (settings, urls gốc, wsgi/asgi)
└── foodspots/             # App chính
    ├── models.py          # Toàn bộ model + index hiệu năng
    ├── views.py           # ViewSets, API views, endpoint thống kê
    ├── serializers.py     # DRF serializers
    ├── permissions.py     # Lớp phân quyền theo vai trò
    ├── statistics.py      # Service phân tích & báo cáo
    ├── urls.py            # Định tuyến API (router + endpoint nghiệp vụ)
    └── management/        # Lệnh quản trị (sinh dữ liệu, thống kê)
```

### Cấu hình chính (`FoodspotServer/settings.py`)
- `AUTH_USER_MODEL = 'foodspots.User'` — model người dùng tùy biến
- CSDL **MySQL** (utf8mb4), cấu hình qua biến môi trường `.env`
- Cloudinary cho lưu trữ ảnh
- CORS bật cho frontend
- OAuth2 provider + JWT (access + refresh token)
- Bản địa hóa `vi-VN`, múi giờ `Asia/Ho_Chi_Minh`

---

## 3. Lớp xử lý request

```
HTTP request
     │
     ▼
urls.py (DefaultRouter + path nghiệp vụ)
     │
     ▼
ViewSet / APIView ── permissions.py (kiểm tra vai trò)
     │
     ▼
serializers.py (validate & chuyển đổi dữ liệu)
     │
     ▼
models.py (ORM) ──► MySQL
     │
     └─ statistics.py (cho các endpoint phân tích, có caching)
```

- **ViewSets** cung cấp CRUD chuẩn cho mọi model.
- **APIViews nghiệp vụ** riêng cho các thao tác phức tạp: quản lý giỏ hàng, tạo đơn, tìm kiếm, hồ sơ khách hàng.
- **Phân quyền** theo vai trò qua các lớp trong `permissions.py`.

---

## 4. Mô hình dữ liệu

### Quản lý người dùng
- **User** (kế thừa `AbstractUser`) — vai trò: Customer, Restaurant Owner, Admin
- **Role** — phân quyền theo vai trò
- **DeliveryInformation** — địa chỉ giao hàng

### Hệ thống nhà hàng
- **Restaurant** — quan hệ 1-1 với User (chủ sở hữu)
- **Branch** — nhiều chi nhánh/nhà hàng; có thuộc tính tính toán `average_rating`, `total_ratings`, `rating_distribution`, `distance_km`
- **FoodCategory** — phân loại món ăn
- **Food** — món ăn, hỗ trợ tùy chỉnh

### Tùy chỉnh món ăn
- **FoodCustomization** — nhóm tùy chỉnh (size, topping…)
- **CustomizationOption** — lựa chọn trong nhóm
- **CustomerChoiceFoodCustomization** — lựa chọn của khách hàng
- **BranchFood** — món ăn theo chi nhánh (lịch bán, khuyến mãi)

### Giỏ hàng
- **Cart** — mỗi người dùng một giỏ
- **SubCart** — một subcart/nhà hàng trong giỏ
- **SubCartItem** — từng món kèm tùy chỉnh

### Đơn hàng
- **Order** — đơn hàng kèm thông tin giao & thanh toán
- **OrderDetail** — snapshot món tại thời điểm đặt
- **OrderStatus** — quy trình trạng thái
- **FoodRating** — đánh giá sau khi nhận hàng (gắn cả `food` và `branch`)

### Sơ đồ quan hệ rút gọn

```
User ──1:1── Restaurant ──1:N── Branch ──N:M── Food (qua BranchFood)
 │                                  │              │
 │                                  │              └── FoodCustomization ──1:N── CustomizationOption
 │                                  │
 └──1:1── Cart ──1:N── SubCart ──1:N── SubCartItem
 │
 └──1:N── Order ──1:N── OrderDetail
              │
              ├── OrderStatus
              └── FoodRating ── (food, branch)
```

---

## 5. Luồng nghiệp vụ quan trọng

### Quy trình trạng thái đơn hàng
```
PENDING → CONFIRMED → PREPARING → READY → DELIVERING → DELIVERED
```
Có kiểm tra hợp lệ khi chuyển trạng thái.

### Quy tắc nghiệp vụ
- Mỗi người dùng chỉ có **một giỏ hàng**, nhiều subcart (mỗi nhà hàng một subcart).
- `OrderDetail` lưu snapshot món để không bị ảnh hưởng khi thực đơn thay đổi.
- Chủ nhà hàng chỉ quản lý được nhà hàng và đơn hàng của chính mình.
- Món trong giỏ tự động nhóm theo nhà hàng khi đặt hàng.

### Đánh giá theo chi nhánh & tìm kiếm theo vị trí
- `FoodRating` gắn thêm `branch` → tổng hợp đánh giá ở cấp chi nhánh.
- Tìm kiếm chi nhánh/món hỗ trợ lọc theo bán kính GPS (Haversine), sắp xếp theo khoảng cách.

---

## 6. Hệ thống thống kê & phân tích

`foodspots/statistics.py` cung cấp chỉ số nghiệp vụ cho chủ nhà hàng: doanh thu, hành vi khách hàng, hiệu suất món ăn, hiệu quả vận hành. Hỗ trợ lọc theo kỳ (ngày/tuần/tháng), tối ưu bằng index và truy vấn tổng hợp, **caching nhiều mức (5–30 phút)** và xuất báo cáo CSV/JSON.

Chi tiết: [API.md](API.md#7-thống-kê--phân-tích) và [../foodspots/STATISTICS_API.md](../foodspots/STATISTICS_API.md).
