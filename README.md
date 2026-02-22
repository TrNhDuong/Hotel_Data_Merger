# 🏨 Hotel Data Crawler

Thu thập và hợp nhất dữ liệu khách sạn từ nhiều supplier, chuẩn hóa về một schema thống nhất.

## Kiến Trúc

```
fetchHotels()  ←  Entry Point
    │
    ├── Supplier Layer (fetch + parse)
    │   ├── Acme        → lat/lng, city, country
    │   ├── Patagonia   → amenity images, info
    │   └── Paperflies  → room/site images, booking conditions
    │
    ├── HotelsService (merge + filter)
    │   ├── merge_and_save()    → gộp theo hotel ID
    │   ├── _merge_strategies() → chọn data tốt nhất
    │   └── find()              → lọc theo ID/destination
    │
    └── Output: JSON
```

**Design Patterns:**
- **Strategy Pattern** — mỗi supplier kế thừa `BaseSupplier`, chỉ cần override `endpoint()` và `parse()`
- **Open/Closed** — thêm supplier mới không cần sửa code cũ

### Ý Nghĩa & Ứng Dụng

| Pattern | Ý nghĩa | Ứng dụng thực tế |
|---|---|---|
| **Strategy Pattern** | Tách biệt logic parse của từng nguồn dữ liệu ra khỏi luồng xử lý chính. Khi thêm/sửa supplier, chỉ thay đổi class tương ứng mà không ảnh hưởng phần còn lại. | Tích hợp nhiều cổng thanh toán (Stripe, PayPal, VNPay), kết nối nhiều API bên thứ 3, hoặc hỗ trợ nhiều format file (CSV, JSON, XML). |
| **Open/Closed Principle** | Hệ thống **mở để mở rộng** (thêm supplier) nhưng **đóng để sửa đổi** (không cần sửa `HotelsService` hay `fetchHotels`). Giảm rủi ro regression khi scale. | Hệ thống plugin, pipeline ETL cần thêm nguồn dữ liệu liên tục mà không muốn deploy lại toàn bộ. |
| **Data Normalization** | Các supplier trả về schema khác nhau → chuẩn hóa về 1 model duy nhất (`Hotel`). Giúp downstream code không cần biết dữ liệu đến từ đâu. | Data warehouse, data lake — nơi dữ liệu từ nhiều source cần được thống nhất trước khi phân tích. |
| **Merge Strategy** | Khi cùng một entity xuất hiện ở nhiều nguồn, cần quy tắc rõ ràng để chọn/gộp dữ liệu. Tránh mất thông tin hoặc trùng lặp. | Master Data Management (MDM), hệ thống CRM gộp thông tin khách hàng từ nhiều kênh. |

> **Tóm lại:** Thiết kế này phù hợp cho bất kỳ bài toán nào cần **tổng hợp dữ liệu từ nhiều nguồn không đồng nhất** — một pattern rất phổ biến trong Data Engineering và System Integration.

## Data Models

```python
Hotel(id, destination_id, name, location, description, amenities, images, booking_conditions)
├── Location(lat, lng, address, city, country)
├── Images(rooms[], site[], amenities[])    # mỗi item: { link, description }
└── Amenities(general[], room[])
```

## Supplier Mapping

| Trường | Acme | Patagonia | Paperflies |
|---|---|---|---|
| `id` | `Id` | `id` | `hotel_id` |
| `destination_id` | `DestinationId` | `destination` | `destination_id` |
| `name` | `Name` | `name` | `hotel_name` |
| `description` | `Description` | `info` | `details` |
| `location` | `Lat/Lng/Address/City/Country` | `lat/lng/address` | `location.address/country` |
| `images` | ❌ | `images.amenities` | `images.rooms/site` |
| `booking_conditions` | ❌ | ❌ | ✅ |

## Chiến Lược Merge

Khi cùng `id` xuất hiện từ nhiều supplier:

| Trường | Chiến lược |
|---|---|
| `name`, `description`, `address`, `city`, `country` | Chọn chuỗi **dài hơn** |
| `lat`, `lng` | Fallback: lấy giá trị non-null đầu tiên |
| `amenities` | Chọn danh sách **dài hơn** |
| `booking_conditions` | Gộp + loại trùng |
| `images` (rooms/site/amenities) | Gộp + loại trùng theo `link` |

## Luồng Xử Lý

```
1. Fetch    → Gọi API từ 3 suppliers, parse JSON → list[Hotel]
2. Merge    → Gộp theo hotel.id, áp dụng merge strategies
3. Filter   → Lọc theo hotel_ids và/hoặc destination_ids (rỗng = match tất cả)
4. Output   → dataclass → dict → JSON string
```

## Sử Dụng

```bash
pip install requests
python crawler.py
```

```python
from crawler import fetchHotels

result = fetchHotels(hotel_ids=["iJhz"], destination_ids=[5432])
print(result)  # JSON string
```

## Mở Rộng Supplier

```python
class NewSupplier(BaseSupplier):
    def endpoint(self):
        return 'https://api.example.com/hotels'

    def parse(self, dto: dict) -> Hotel:
        return Hotel(id=dto['code'], destination_id=dto['dest'], ...)
```

```diff
- suppliers = [Acme(), Patagonia(), Paperflies()]
+ suppliers = [Acme(), Patagonia(), Paperflies(), NewSupplier()]
```
