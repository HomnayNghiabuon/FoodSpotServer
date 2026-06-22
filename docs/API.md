# Tài liệu API — FoodSpotServer

Tham chiếu REST API. Base URL mặc định khi phát triển: `http://localhost:8000`.

> Tài liệu tương tác: `http://localhost:8000/docs/` · Schema: `http://localhost:8000/schema/`

---

## 1. Quy ước chung

- Mọi endpoint tài nguyên có tiền tố `/api/`.
- Định dạng: `application/json`; upload ảnh dùng `multipart/form-data`.
- Phân trang chuẩn DRF (`?page=`, mặc định 20/trang).
- Tìm kiếm/sắp xếp: `?search=`, `?ordering=` trên nhiều ViewSet.
- Bản địa hóa: thông báo trả về bằng tiếng Việt.

---

## 2. Xác thực (OAuth2)

| Phương thức | Endpoint | Mô tả |
|-------------|----------|-------|
| `POST` | `/api/auth/register/` | Đăng ký người dùng mới |
| `POST` | `/o/token/` | Lấy access + refresh token |
| `POST` | `/o/revoke_token/` | Thu hồi token |
| `POST` | `/api/auth/logout/` | Đăng xuất |
| `GET` | `/api/users/me/` | Thông tin người dùng hiện tại |

### Lấy token (đăng nhập)

```http
POST /o/token/
Content-Type: application/x-www-form-urlencoded

grant_type=password
&username=<email>
&password=<password>
&client_id=<OAUTH_CLIENT_ID>
&client_secret=<OAUTH_CLIENT_SECRET>
```

Phản hồi:

```json
{
  "access_token": "…",
  "refresh_token": "…",
  "token_type": "Bearer",
  "expires_in": 36000,
  "scope": "read write"
}
```

Gọi API có xác thực: thêm header `Authorization: Bearer <access_token>`.

---

## 3. Người dùng & vai trò

| Phương thức | Endpoint | Mô tả |
|-------------|----------|-------|
| `GET` | `/api/users/` | Danh sách người dùng (admin) |
| `GET` | `/api/users/me/` | Hồ sơ người dùng hiện tại |
| `GET/PUT` | `/api/customer/profile/` | Xem/cập nhật hồ sơ khách hàng |
| `GET` | `/api/role/` | Danh sách vai trò |
| `GET/POST/PUT/DELETE` | `/api/addresses/` | Quản lý địa chỉ giao hàng |

---

## 4. Nhà hàng & món ăn

| Phương thức | Endpoint | Mô tả |
|-------------|----------|-------|
| `GET/POST/PUT/DELETE` | `/api/restaurants/` | CRUD nhà hàng |
| `GET/POST/PUT/DELETE` | `/api/branches/` | CRUD chi nhánh |
| `GET` | `/api/branches/nearby/` | Tìm chi nhánh trong bán kính GPS |
| `GET` | `/api/categories/` | Danh mục món ăn |
| `GET/POST/PUT/DELETE` | `/api/foods/` | CRUD món ăn |
| `GET` | `/api/foods/{id}/customizations/` | Tùy chọn của một món |
| `GET/POST/PUT/DELETE` | `/api/branch-foods/` | Món theo chi nhánh (lịch bán, khuyến mãi) |

Tham số GPS (vd `nearby`): `lat`, `lng` (float), `radius` (km).

---

## 5. Tùy chỉnh món ăn

| Phương thức | Endpoint | Mô tả |
|-------------|----------|-------|
| `GET/POST/PUT/DELETE` | `/api/food-customizations/` | Nhóm tùy chỉnh (size, topping…) |
| `GET/POST/PUT/DELETE` | `/api/customization-options/` | Lựa chọn trong nhóm |
| `GET/POST` | `/api/customer-choices/` | Lựa chọn của khách hàng |

---

## 6. Giỏ hàng & đơn hàng

### Giỏ hàng

| Phương thức | Endpoint | Mô tả |
|-------------|----------|-------|
| `GET` | `/api/carts/` | Giỏ hàng của người dùng |
| `GET` | `/api/subcarts/` | Subcart theo nhà hàng |
| `GET/POST/PUT/DELETE` | `/api/cart-items/` | Món trong giỏ |
| `POST` | `/api/cart/manage/` | Thêm/sửa/xóa món kèm tùy chỉnh (nghiệp vụ) |

### Đơn hàng

| Phương thức | Endpoint | Mô tả |
|-------------|----------|-------|
| `GET` | `/api/orders/` | Danh sách đơn hàng |
| `POST` | `/api/orders/create/` | Tạo đơn từ giỏ hàng (nghiệp vụ) |
| `GET` | `/api/order-details/` | Chi tiết món trong đơn (snapshot) |
| `GET` | `/api/order-statuses/` | Trạng thái đơn hàng |

Quy trình trạng thái: `PENDING → CONFIRMED → PREPARING → READY → DELIVERING → DELIVERED`.

---

## 7. Thống kê & phân tích

Dành cho **chủ nhà hàng**. Có caching nhiều mức (5–30 phút), lọc theo kỳ (`?period=day|week|month`).

| Phương thức | Endpoint | Mô tả |
|-------------|----------|-------|
| `GET` | `/api/orders/overview_statistics/` | Tổng quan KPI dashboard |
| `GET` | `/api/orders/revenue_analytics/` | Phân tích doanh thu theo thời gian |
| `GET` | `/api/orders/food_analytics/` | Hiệu suất & doanh số món ăn |
| `GET` | `/api/orders/customer_analytics/` | Phân khúc & hành vi khách hàng |
| `GET` | `/api/orders/operational_analytics/` | Hiệu quả vận hành |
| `GET` | `/api/orders/financial_summary/` | Báo cáo tài chính tổng hợp |
| `GET` | `/api/orders/export_report/` | Xuất báo cáo (CSV/JSON) |

Chi tiết tham số & cấu trúc phản hồi: [../foodspots/STATISTICS_API.md](../foodspots/STATISTICS_API.md).

---

## 8. Tìm kiếm & đánh giá

| Phương thức | Endpoint | Mô tả |
|-------------|----------|-------|
| `GET` | `/api/search/` | Tìm kiếm chi nhánh/món theo tên + vị trí GPS |
| `GET/POST` | `/api/ratings/` | Xem/tạo đánh giá món ăn & chi nhánh |

Tham số tìm kiếm: `q`/`search` (từ khóa), `lat`/`lng` (vị trí), `radius` (km), `ordering` (sắp xếp).

---

## 9. Mã trạng thái HTTP

| Mã | Ý nghĩa |
|----|---------|
| `200` | Thành công |
| `201` | Tạo mới thành công |
| `400` | Dữ liệu không hợp lệ |
| `401` | Chưa xác thực / token hết hạn |
| `403` | Không đủ quyền (sai vai trò) |
| `404` | Không tìm thấy tài nguyên |
| `500` | Lỗi máy chủ |

---

## 10. Tài liệu liên quan

- [ARCHITECTURE.md](ARCHITECTURE.md) — mô hình dữ liệu & luồng nghiệp vụ
- [../FRONTEND_API_GUIDE.md](../FRONTEND_API_GUIDE.md) — hướng dẫn tích hợp frontend
- [../foodspots/STATISTICS_API.md](../foodspots/STATISTICS_API.md) — API thống kê chi tiết
