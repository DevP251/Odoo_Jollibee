# jollibee_complaint_report - Module báo cáo (A6 + B8), Odoo 17 Community

Mẫu in PDF và dashboard cho model `jollibee.order.complaint` của module chức năng `jollibee_order_complaint`.
Module này **không sửa code** của module chức năng, chỉ mở rộng bằng `_inherit`.

## 1. Cài đặt
1. Thư mục `jollibee_order_complaint` (module chức năng) và `jollibee_complaint_report` nằm cạnh nhau trong `custom_addons/` (docker-compose đã mount vào `/mnt/extra-addons`).
2. `docker compose restart web`.
3. Bật Developer mode: `http://localhost:8069/web?debug=1`.
4. Apps > Update Apps List > bỏ bộ lọc "Apps" > tìm "Jollibee Complaint Report" > Install. Đã cài từ trước mà vừa đổi code thì bấm Upgrade.
5. Nếu dashboard hiện trắng: F5, hoặc mở `...web?debug=assets`.

Menu: **Customer Care > Dashboard phản ánh**. Mẫu in: vào **Customer Care > Order Complaints**, chọn các dòng > Action (Hành động) > "Danh sách phản ánh đơn hàng (PDF)".

## 2. Công cụ dùng (Odoo Community không có Studio và Dashboards)
- Trường bổ sung bằng module Python (`_inherit` model có sẵn): `resolved_at`, `resolve_hours`, `team_id` (lấy từ đơn bán).
- Mẫu in: QWeb PDF (`ir.actions.report`), có logo công ty, bảng dữ liệu, dòng tổng.
- Dashboard: OWL client action, biểu đồ bằng Chart.js có sẵn của Odoo (không thêm thư viện).

Các trường bổ sung:
| Trường | Ý nghĩa |
|---|---|
| `team_id` | Sales team của đơn bán gắn với phản ánh (related, lưu sẵn để lọc và nhóm) |
| `resolved_at` | Thời điểm chuyển sang "Resolved". Tự ghi khi đổi trạng thái, tự xóa nếu mở lại |
| `resolve_hours` | (resolved_at - submitted_at) tính bằng giờ |

Lưu ý: phản ánh đã "Resolved" **trước khi cài module** chưa có `resolved_at`; lúc cài module tạm lấy ngày sửa gần nhất (`write_date`) cho các bản ghi đó, nên KPI "Giờ xử lý trung bình" của dữ liệu cũ chỉ là ước tính.

## 3. Bảng KPI cho báo cáo (B8)
Mục tiêu B1 lấy từ mục "Mục tiêu triển khai CRM" của phần mô tả case study (3 mục tiêu: 1 tiếp nhận đúng nhu cầu; 2 bàn giao đủ thông tin trước khi xác nhận đơn; 3 theo dõi phản hồi đến khi khách nhận kết quả). Khi nhóm hoàn thiện bảng pain point/KPI ở B1, hãy đối chiếu lại cột này. Mục tiêu 2 là khâu trước khi xác nhận đơn nên dữ liệu phản ánh sau giao hàng không đo được mục tiêu này.

| KPI / biểu đồ | Công thức | Mục tiêu B1 |
|---|---|---|
| Tổng phản ánh | Số phản ánh có Ngày tiếp nhận (`submitted_at`) trong khoảng lọc, đúng Sales team nếu có chọn | 3 |
| Phản ánh xác định rõ món bị lỗi (%) | Số phản ánh có "Affected item" / tổng phản ánh x 100 | 1 |
| Tỷ lệ đã giải quyết (%) | Số phản ánh Resolved / tổng phản ánh x 100 | 3 |
| Giờ xử lý trung bình | Trung bình (`resolved_at` - `submitted_at`) tính bằng giờ, chỉ phản ánh Resolved | 3 |
| Đang tồn đọng | Số phản ánh ở trạng thái New hoặc In progress | 3 |
| Biểu đồ tròn: phản ánh theo loại lỗi | Đếm theo Issue type | 1 |
| Biểu đồ cột: phản ánh theo tháng | Đếm theo tháng của Ngày tiếp nhận | 3 |
| Biểu đồ cột chồng: Sales team theo trạng thái | Đếm theo Sales team và Trạng thái | 3 |
| Biểu đồ cột: giờ xử lý TB theo người phụ trách | Như "Giờ xử lý trung bình", nhóm theo Assigned to | 3 |

## 4. Hướng dẫn sử dụng dashboard (1 trang, cho người dùng cuối)
1. **Mở dashboard:** Customer Care > Dashboard phản ánh.
2. **Chọn khoảng thời gian:** ô "Thời gian tiếp nhận" lọc theo ngày khách gửi phản ánh. Chọn "Tùy chọn" rồi nhập ngày bắt đầu và kết thúc nếu cần khoảng riêng.
3. **Chọn Sales team:** ô "Sales team" chỉ giữ phản ánh của đơn thuộc team đó (ví dụ BÁN HÀNG ONLINE hoặc CSKH). Chọn "Tất cả team" để xem toàn bộ.
4. **Đọc 5 thẻ số:** tổng phản ánh, tỷ lệ phản ánh xác định rõ món lỗi, tỷ lệ đã giải quyết, giờ xử lý trung bình, số phản ánh đang tồn đọng. Dòng chữ xanh nhỏ dưới mỗi thẻ cho biết thẻ đó đo mục tiêu B1 nào.
5. **Đọc 4 biểu đồ:** theo loại lỗi, theo tháng, theo Sales team và trạng thái, và giờ xử lý theo người phụ trách. Rê chuột lên biểu đồ để xem số chính xác; bấm vào chú thích để ẩn/hiện một nhóm.
6. **Khi con số nhìn lạ:** chọn "Tất cả" thời gian và "Tất cả team". Muốn xem từng bản ghi tạo nên con số, vào Customer Care > Order Complaints và lọc cùng điều kiện.
7. **Theo dõi hằng ngày:** thẻ "Đang tồn đọng" khác 0 nghĩa là còn phản ánh chưa giải quyết; "Giờ xử lý trung bình" tăng nghĩa là xử lý đang chậm lại.

## 5. Chạy thử nhanh (làm minh chứng B8)
1. Tạo vài đơn bán có Sales team (ví dụ BÁN HÀNG ONLINE và CSKH), mỗi đơn có sản phẩm.
2. Customer Care > Order Complaints > New: chọn đơn, chọn món bị lỗi, loại lỗi, mô tả. Bấm Start processing, nhập Resolution rồi bấm Resolve.
3. Mở Dashboard phản ánh, thử các bộ lọc thời gian và Sales team.
4. Order Complaints > chọn nhiều dòng > Action > in PDF.
