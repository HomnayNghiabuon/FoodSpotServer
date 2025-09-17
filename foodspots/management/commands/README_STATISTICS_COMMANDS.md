# Statistics & Analytics Data Generation Commands

Bộ công cụ management commands để tạo dữ liệu test toàn diện cho hệ thống báo cáo thống kê.

## 📋 Danh sách Commands

### 1. `setup_analytics_environment` - **Command Chính**
Thiết lập môi trường analytics hoàn chỉnh với dữ liệu test.

```bash
# Thiết lập environment chuẩn
python manage.py setup_analytics_environment

# Các profile khác nhau
python manage.py setup_analytics_environment --profile=minimal      # Ít dữ liệu
python manage.py setup_analytics_environment --profile=standard     # Chuẩn (mặc định)
python manage.py setup_analytics_environment --profile=comprehensive # Toàn diện
python manage.py setup_analytics_environment --profile=demo         # Demo cho khách hàng

# Xóa dữ liệu cũ trước khi tạo mới
python manage.py setup_analytics_environment --clear-all

# Bỏ qua nếu đã có dữ liệu đủ
python manage.py setup_analytics_environment --skip-existing
```

**Profile Settings:**
- **Minimal**: 30 ngày, 20 orders/ngày, 2 nhà hàng, 50 khách hàng
- **Standard**: 90 ngày, 50 orders/ngày, 5 nhà hàng, 200 khách hàng
- **Comprehensive**: 180 ngày, 80 orders/ngày, 10 nhà hàng, 500 khách hàng
- **Demo**: 60 ngày, 100 orders/ngày, 3 nhà hàng, 150 khách hàng

### 2. `load_statistics_data` - Dữ liệu thống kê cơ bản
Tạo dữ liệu đơn hàng với patterns thực tế.

```bash
# Cơ bản - 90 ngày với 50 orders/ngày
python manage.py load_statistics_data

# Tùy chỉnh parameters
python manage.py load_statistics_data --days=180 --orders-per-day=100
python manage.py load_statistics_data --restaurants=3 --new-customers=300

# Xóa dữ liệu cũ trước khi tạo
python manage.py load_statistics_data --clear-data
```

**Features:**
- ✅ Customer segments (regular, frequent, VIP, occasional)
- ✅ Business patterns (weekday/weekend, peak hours)
- ✅ Realistic order status distribution
- ✅ Food popularity patterns
- ✅ Payment method distribution
- ✅ Delivery information và ratings

### 3. `load_advanced_analytics` - Scenarios phức tạp
Tạo dữ liệu cho các scenarios analytics nâng cao.

```bash
# Tất cả scenarios
python manage.py load_advanced_analytics --scenario=all

# Scenarios cụ thể
python manage.py load_advanced_analytics --scenario=seasonal      # Xu hướng theo mùa
python manage.py load_advanced_analytics --scenario=promotional   # Campaigns khuyến mãi
python manage.py load_advanced_analytics --scenario=lifecycle     # Customer lifecycle
python manage.py load_advanced_analytics --scenario=trends        # Food trends
python manage.py load_advanced_analytics --scenario=crisis        # Crisis scenarios

# Tùy chỉnh
python manage.py load_advanced_analytics --months=12 --intensity=1.5
```

**Advanced Scenarios:**
- 🌸 **Seasonal Trends**: Patterns theo mùa (mùa hè ↑ drinks, mùa đông ↑ hot food)
- 🎯 **Promotional Campaigns**: Tết, Summer, Black Friday, Christmas
- 👥 **Customer Lifecycle**: New → Growing → Loyal → Declining → Dormant
- 📈 **Food Trends**: Rising, Declining, Viral, Seasonal patterns
- ⚡ **Crisis Scenarios**: Lockdown, supply chain issues, weather events

### 4. `generate_dashboard_data` - Real-time dashboard data
Tạo dữ liệu cho dashboard real-time.

```bash
# Current day data
python manage.py generate_dashboard_data --mode=current --hours=24

# Business day simulation
python manage.py generate_dashboard_data --mode=simulation --intensity=high

# Live simulation (5 phút)
python manage.py generate_dashboard_data --mode=live --live-duration=300 --intensity=peak
```

**Dashboard Modes:**
- **Current**: Dữ liệu ngày hiện tại với hourly patterns
- **Simulation**: Mô phỏng một ngày kinh doanh hoàn chỉnh
- **Live**: Simulation real-time với order progression

**Intensity Levels:**
- `low`: 0.5x orders, interval 30s
- `medium`: 1x orders, interval 15s
- `high`: 1.5x orders, interval 10s
- `peak`: 2x orders, interval 5s

## 🎯 Use Cases & Workflows

### 🚀 **Khởi tạo lần đầu**
```bash
# Thiết lập environment hoàn chỉnh
python manage.py setup_analytics_environment --profile=standard
```

### 📊 **Development & Testing**
```bash
# Dữ liệu nhẹ cho dev
python manage.py setup_analytics_environment --profile=minimal

# Test specific scenarios
python manage.py load_advanced_analytics --scenario=promotional --intensity=2.0
```

### 🎪 **Demo cho khách hàng**
```bash
# Environment demo với dữ liệu đẹp
python manage.py setup_analytics_environment --profile=demo

# Live demo với real-time orders
python manage.py generate_dashboard_data --mode=live --live-duration=600 --intensity=peak
```

### 🔧 **Performance Testing**
```bash
# Stress test với dữ liệu lớn
python manage.py setup_analytics_environment --profile=comprehensive

# High volume scenarios
python manage.py load_statistics_data --days=365 --orders-per-day=200
```

### 🔄 **Refresh Data**
```bash
# Refresh với dữ liệu mới
python manage.py setup_analytics_environment --clear-all --profile=standard

# Thêm current day activity
python manage.py generate_dashboard_data --mode=simulation --intensity=high
```

## 📈 Statistics Generated

### **Basic Metrics:**
- 📊 Total orders, revenue, customers
- 📅 Time-based patterns (hourly, daily, weekly)
- 💰 Payment method distribution
- ⭐ Rating coverage và distribution
- 📍 Order status funnel

### **Advanced Analytics:**
- 🎯 Customer segmentation & lifecycle
- 📈 Food performance & trends
- 🌸 Seasonal business patterns
- 🎪 Promotional campaign effects
- ⚡ Crisis impact analysis
- 🕐 Peak hours & operational efficiency

### **Dashboard Ready Data:**
- 🔴 Active orders in different statuses
- ⏱️ Real-time order progression
- 📊 Current day metrics
- 🎯 Live KPI updates

## 🎨 Data Quality Features

### **Realistic Patterns:**
- ✅ Business hours (6AM-11PM)
- ✅ Peak lunch (11-2PM) và dinner (6-9PM)
- ✅ Weekend vs weekday differences
- ✅ Customer behavior segments
- ✅ Food popularity distribution

### **Business Intelligence:**
- ✅ Seasonal demand fluctuations
- ✅ Promotional boost effects
- ✅ Customer lifecycle transitions
- ✅ Food trend curves
- ✅ Crisis impact modeling

### **Dashboard Optimized:**
- ✅ Active order states
- ✅ Real-time progression
- ✅ Hourly activity patterns
- ✅ Current metrics calculation

## 🔗 Integration với Statistics API

Sau khi chạy commands, test các endpoints:

```bash
# Overview dashboard
curl "http://localhost:8000/api/orders/overview_statistics/?period_type=last_30_days"

# Revenue analytics with time series
curl "http://localhost:8000/api/orders/revenue_analytics/?group_by=week"

# Food performance
curl "http://localhost:8000/api/orders/food_analytics/"

# Customer behavior
curl "http://localhost:8000/api/orders/customer_analytics/"

# Export reports
curl "http://localhost:8000/api/orders/export_report/?report_type=overview&format=csv"
```

## ⚠️ Notes & Best Practices

### **Memory & Performance:**
- Comprehensive profile tạo 10,000+ orders → cần RAM đủ
- Sử dụng `--skip-existing` để tránh duplicate data
- Live simulation tốn CPU → chỉ chạy khi cần

### **Database Considerations:**
- Backup database trước khi chạy `--clear-all`
- Index đã được optimize cho statistics queries
- Transaction-safe, có thể interrupt safely

### **Development Workflow:**
1. Start với `--profile=minimal` cho development
2. Upgrade lên `standard` cho testing
3. Sử dụng `comprehensive` cho performance testing
4. `demo` profile cho presentation

### **Troubleshooting:**
- Nếu thiếu restaurants/foods → chạy `load_complete_data` trước
- Memory issues → giảm `--orders-per-day` hoặc `--days`
- Slow performance → check database indexes

## 🏆 Expected Results

Sau khi setup thành công:

- **Tổng orders**: 4,500+ (standard profile)
- **Time coverage**: 90 ngày historical data
- **Revenue data**: 200M+ VND realistic revenue
- **Customer segments**: 200+ customers với đa dạng behavior
- **Real-time data**: Active orders ở tất cả status states
- **Analytics ready**: Đầy đủ data cho tất cả statistics endpoints

---

**🎯 Ready to use với Frontend Dashboard hoặc BI Tools!**