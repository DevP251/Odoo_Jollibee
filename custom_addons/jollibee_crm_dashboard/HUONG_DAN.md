# Jollibee CRM Dashboard (Module báo cáo – B8)

Odoo 17 Community. Dashboard và mẫu in PDF tổng hợp số liệu **Lead / Cơ hội** của CRM và **Phản ánh đơn hàng** (2 tab).

## 1. Cài đặt
1. Chép thư mục `jollibee_crm_dashboard` vào `custom_addons/` rồi restart Odoo.
2. Bật chế độ nhà phát triển > Apps > Update Apps List > cài **Jollibee CRM Dashboard** (phụ thuộc `crm`, `sale_crm`, `sale_management`, `jollibee_order_complaint`; module phản ánh phải có trong `custom_addons/`). Nếu đã cài bản cũ thì bấm **Upgrade**.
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

## 4. KPI: công thức và pain point ở B1
Mỗi KPI gắn với pain point P1–P6 trong Bảng 3 của B1. KPI không đo pain point nào ghi là "Bổ trợ".

**Tab Lead / Cơ hội**
| KPI | Công thức | Pain point B1 (mục tiêu) |
|---|---|---|
| Cơ hội đủ thông tin | Cơ hội có khách hàng + (SĐT hoặc email) + doanh thu dự kiến > 0 / tổng cơ hội × 100 | P6 (100%) |
| Cơ hội đang mở có hoạt động theo dõi | Bản ghi đang mở có Activity / tổng bản ghi đang mở × 100 (kèm số quá hạn) | P5 (1) (≥ 80%) |
| Cơ hội Lost có quản lý theo dõi | Lost có người dùng thuộc nhóm Sales Administrator trong danh sách theo dõi / tổng Lost × 100 | P5 (2) (100%) |
| Lost đủ 7 ngày có lịch liên hệ lại | Lost có ngày đóng cách nay ≥ 7 ngày và có Activity đang chờ hoặc đã hoàn thành sau ngày đóng / tổng Lost đủ 7 ngày × 100 | P4 (100%) |
| Đơn bán liên kết đúng khách và cơ hội | Đơn đã xác nhận có cơ hội, khách trên đơn trùng khách của cơ hội (so theo công ty mẹ) / tổng đơn đã xác nhận × 100 | P1 (100%) |
| Lead / cơ hội mới | Số bản ghi tạo trong kỳ (Lead + Opportunity) | Bổ trợ |
| Tỷ lệ chốt thành công | Won / (Won + Lost) × 100 | Bổ trợ |
| Doanh thu đã chốt | Tổng doanh thu dự kiến của Won (kèm pipeline đang mở) | Bổ trợ |

**Tab Phản ánh đơn hàng**
| KPI | Công thức | Pain point B1 (mục tiêu) |
|---|---|---|
| Hồ sơ giải quyết đầy đủ thông tin | Phản ánh Resolved có đơn bán, nội dung và kết quả xử lý (không để trống) / tổng Resolved × 100 | P2 (100%) |
| Tổng phản ánh | Số phản ánh tiếp nhận trong kỳ | Bổ trợ P2 |
| Phản ánh xác định rõ món bị lỗi | Có "Affected item" / tổng phản ánh × 100 | Bổ trợ P2 |
| Tỷ lệ đã giải quyết | Resolved / tổng phản ánh × 100 | Bổ trợ P2 |
| Giờ xử lý trung bình | Trung bình (`resolved_at` - `submitted_at`), chỉ phản ánh Resolved | Bổ trợ P2 |
| Đang tồn đọng | Số phản ánh New hoặc In progress | Bổ trợ P2 |

Chưa có KPI cho **P3** (đơn giao thành công có ý kiến khách): Odoo của nhóm chưa lưu trạng thái giao hàng và ý kiến khách theo từng đơn.

Ghi chú tính toán:
- Bấm vào thẻ KPI sẽ mở danh sách **toàn bộ bản ghi trong phạm vi** của KPI đó (mẫu số), ví dụ thẻ P1 mở các đơn đã xác nhận. Thẻ P1 mở danh sách đơn bán, các thẻ còn lại mở danh sách của tab đang chọn.
- Nếu phạm vi lọc không có bản ghi nào (mẫu số = 0) thì thẻ hiện "–" thay vì 0%.
- P1 lọc theo ngày đặt hàng (`date_order`) và Sales team của đơn. P4 và P5 (2) chỉ lọc theo ngày tạo và Sales team của cơ hội.
- P4: độ trễ 7 ngày là hằng số `LOST_FOLLOWUP_DAYS` trong `models/crm_lead.py`, giữ khớp với rule [B10].
- P5 (2): "quản lý" là người dùng thuộc nhóm Sales Administrator (rule [A7] Lost thêm Administrator).

Biểu đồ tab Lead: phễu theo giai đoạn, lead mới theo tháng, kết quả theo Sales team, lý do thất bại, nguồn lead.

## 5. Hướng dẫn sử dụng (1 trang)
1. Vào **CRM > Reporting > Dashboard báo cáo**.
2. Chọn **Ngày tạo**: Tất cả / Tháng này / 30 ngày gần đây / Quý này / Năm nay / Tùy chọn (chọn Từ ngày, Đến ngày).
3. Chọn **Sales team** để xem riêng từng team (để "Tất cả team" để xem toàn bộ).
4. Đọc các thẻ KPI phía trên; dòng nhỏ màu xanh dưới mỗi thẻ cho biết pain point ở B1 mà thẻ đo và mục tiêu.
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
