# Jollibee CRM Dashboard (Module báo cáo – B8)

Odoo 17 Community. Dashboard và mẫu in PDF tổng hợp số liệu **Lead / Cơ hội** của CRM và **Phản ánh đơn hàng** (2 tab).

## 1. Cài đặt
1. Chép thư mục `jollibee_crm_dashboard` vào `custom_addons/` rồi restart Odoo.
2. Bật chế độ nhà phát triển > Apps > Update Apps List > cài **Jollibee CRM Dashboard** (phụ thuộc `crm`, `sale_management`, `jollibee_order_complaint`; module phản ánh phải có trong `custom_addons/`). Nếu đã cài bản cũ thì bấm **Upgrade**.
3. Menu: **CRM > Reporting > Dashboard báo cáo**.
4. Mẫu in: CRM > Pipeline (dạng danh sách) > chọn bản ghi > **Print > Báo cáo Lead / Cơ hội (PDF)**.

## 2. Công cụ làm tương đương (Community không có Studio / Dashboards)
| Yêu cầu | Cách làm |
|---|---|
| Mẫu in PDF | QWeb report (`report/crm_lead_report.xml`), có logo công ty, bảng dữ liệu, dòng tổng |
| Dashboard | Client action OWL + Chart.js (`static/src/dashboard/`), số liệu từ `crm.lead` và `jollibee.order.complaint` |

## 3. Quy ước tính
- **Thành công (Won):** giai đoạn được tick "Is Won Stage" **hoặc** xác suất = 100%.
- **Thất bại (Lost):** bản ghi đã lưu trữ (archived) khi đánh dấu Lost.
- **Đang mở:** còn lại.
- Bộ lọc thời gian dựa trên **ngày tạo** (theo múi giờ của người dùng); bộ lọc Sales team theo `team_id`.

## 4. KPI: công thức và mục tiêu B1
| KPI | Công thức | Mục tiêu B1 |
|---|---|---|
| Lead / cơ hội mới | Số bản ghi tạo trong kỳ (Lead + Opportunity) | 1 – Tiếp nhận đúng nhu cầu |
| Tỷ lệ chốt thành công | Won / (Won + Lost) × 100 | 1 – Tiếp nhận đúng nhu cầu |
| Cơ hội đủ thông tin | Cơ hội có khách hàng + (SĐT hoặc email) + doanh thu dự kiến > 0 / tổng cơ hội × 100 | 2 – Bàn giao đủ thông tin |
| Doanh thu đã chốt | Tổng doanh thu dự kiến của Won (kèm pipeline đang mở) | 3 – Theo dõi đến khi có kết quả |
| Cơ hội đang mở có hoạt động theo dõi | Bản ghi đang mở có Activity / tổng bản ghi đang mở × 100 (kèm số quá hạn) | 3 – Theo dõi đến khi có kết quả |

Bấm vào thẻ KPI: Lead/cơ hội mới = tất cả bản ghi trong kỳ; Tỷ lệ chốt = Won + Lost; Cơ hội đủ thông tin = các cơ hội đủ thông tin; Doanh thu đã chốt = Won; Hoạt động theo dõi = bản ghi đang mở có Activity.

Biểu đồ: phễu theo giai đoạn, lead mới theo tháng, kết quả theo Sales team (đang xử lý / thành công / thất bại),
lý do thất bại, nguồn lead.

### Tab "Phản ánh đơn hàng"
| KPI | Công thức | Mục tiêu B1 |
|---|---|---|
| Tổng phản ánh | Số phản ánh tiếp nhận trong kỳ | 3 – Theo dõi đến khi có kết quả |
| Phản ánh xác định rõ món bị lỗi | Có "Affected item" / tổng phản ánh × 100 | 1 – Tiếp nhận đúng nhu cầu |
| Tỷ lệ đã giải quyết | Resolved / tổng phản ánh × 100 | 3 |
| Giờ xử lý trung bình | Trung bình (`resolved_at` - `submitted_at`), chỉ phản ánh Resolved | 3 |
| Đang tồn đọng | Số phản ánh New hoặc In progress | 3 |

Biểu đồ: theo loại lỗi, theo tháng, Sales team theo trạng thái, giờ xử lý theo người phụ trách.
Bộ lọc thời gian dùng **ngày tiếp nhận** (`submitted_at`); Sales team lấy từ đơn bán.
Phản ánh đã Resolved trước khi cài module lấy tạm ngày sửa gần nhất làm `resolved_at`, nên giờ xử lý của dữ liệu cũ chỉ là ước tính.
In PDF: nút **In PDF** trên tab này, hoặc Customer Care > Order Complaints > chọn dòng > Print > "Danh sách phản ánh đơn hàng (PDF)".

> Cột "Mục tiêu B1" ghi theo 3 mục tiêu trong case study; cần đối chiếu lại khi nhóm hoàn thiện bảng pain-point B1.

## 5. Hướng dẫn sử dụng (1 trang)
1. Vào **CRM > Reporting > Dashboard báo cáo**.
2. Chọn **Ngày tạo**: Tất cả / Tháng này / 30 ngày gần đây / Quý này / Năm nay / Tùy chọn (chọn Từ ngày, Đến ngày).
3. Chọn **Sales team** để xem riêng từng team (để "Tất cả team" để xem toàn bộ).
4. Đọc 5 thẻ KPI phía trên; dòng nhỏ màu xanh dưới mỗi thẻ là mục tiêu B1 tương ứng.
5. Rê chuột lên biểu đồ để xem số liệu chi tiết.
6. **Kiểm tra số liệu (drill-down):** bấm vào thẻ KPI hoặc vào cột / lát của biểu đồ để mở danh sách đúng các bản ghi
   tạo nên con số đó (có cả bản ghi Lost). Bấm đường dẫn phía trên danh sách để quay lại dashboard.
7. **In PDF:** bấm nút **In PDF** ở góc trên: in toàn bộ bản ghi theo bộ lọc thời gian và Sales team đang chọn.
8. In danh sách tùy chọn: CRM > Pipeline > dạng danh sách > chọn bản ghi > Print > "Báo cáo Lead / Cơ hội (PDF)".

## 6. Lưu ý dữ liệu
- Nếu stage "Won" của một team chưa tick "Is Won Stage" (CRM > Configuration > Stages) thì dashboard vẫn tính Won
  khi xác suất = 100%, nhưng nên tick đúng để các báo cáo chuẩn của Odoo cũng đúng.
- Lead đã lưu trữ không phải do Lost cũng được tính là thất bại.
- Nút In PDF truyền danh sách id qua đường dẫn, nên nên lọc trước nếu có vài trăm bản ghi trở lên.
- Module tính trực tiếp từ dữ liệu, không lưu thêm trường nào trong `crm.lead`; có thêm `team_id`, `resolved_at`, `resolve_hours` vào phản ánh.
