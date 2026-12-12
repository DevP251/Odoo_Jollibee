# jb_order_request - Yêu cầu / phản ánh gắn đơn hàng (Odoo 17 Community)

Module cho B7 + B8 của Nhóm 11 (case Jollibee, đơn hàng online).

## 1. Cài đặt
1. Chép cả thư mục `jb_order_request` vào `custom_addons/` của repo (docker-compose đã mount sẵn vào `/mnt/extra-addons`).
2. Khởi động lại Odoo: `docker compose restart web`.
3. Bật Developer mode: Settings > Activate the developer mode.
4. Apps > Update Apps List > bỏ bộ lọc "Apps" > tìm "Jollibee" > Install.
   Module tự cài thêm `base_automation` (app Automation Rules) nếu chưa có.

## 2. Có gì trong module (B7 + B8)
- Model `jb.order.request`: loại yêu cầu, khách (Many2one Liên hệ), đơn bán, cơ hội, team, người phụ trách, nội dung, kết quả xử lý, các mốc thời gian, trạng thái Mới > Đang xử lý > Đã giải quyết > Đã thông báo khách.
- Nút "Yêu cầu / phản ánh" trên form Đơn bán và form Cơ hội.
- Mẫu in PDF: chọn nhiều yêu cầu trong list > Action (Hành động) > "Danh sách yêu cầu / phản ánh (PDF)". Có logo công ty, bảng dữ liệu, dòng tổng.
- **Dashboard tổng hợp (B8):** CRM > Yêu cầu đơn hàng > Dashboard tổng hợp. Một trang gồm 5 thẻ KPI và 4 biểu đồ, có bộ lọc **Thời gian tiếp nhận** (Tất cả / Tháng này / 30 ngày / Quý này / Năm nay / Tùy chọn từ-đến) và bộ lọc **Sales team**. Mọi con số đổi theo bộ lọc.
- Chi tiết từng KPI (graph/pivot, bấm sâu xuống từng bản ghi): CRM > Yêu cầu đơn hàng > Chi tiết từng KPI.

## 3. Rule Execute Code (B7 mục b) - tự tạo trên giao diện
Settings > Technical > Automation > Automation Rules > New:
- Name: `Ghi note khi yêu cầu đã giải quyết` (rule của nhóm, không thêm MSSV)
- Model: `Yêu cầu / phản ánh gắn đơn hàng`
- Trigger: On Update (On Save), Trigger Fields: `Trạng thái`
- Before Update Domain: `[("state", "!=", "resolved")]`
- Apply on (domain): `[("state", "=", "resolved")]`
- Actions > Add an action > Type: Execute Python Code, dán:

```python
for rec in records:
    if rec.lead_id:
        rec.lead_id.message_post(
            body='Yêu cầu %s đã giải quyết: %s' % (rec.name, rec.resolution or ''),
            message_type='comment', subtype_xmlid='mail.mt_note')
```
Kết quả: khi bấm "Đã giải quyết", cơ hội gắn kèm có log note. Test không thỏa điều kiện: bấm "Hủy" một yêu cầu khác, cơ hội không có note mới.

## 4. Chạy thử nhanh (dùng làm minh chứng B7/B8)
1. Mở một Đơn bán có cơ hội > bấm nút "Yêu cầu / phản ánh" > New. Khách, cơ hội, team tự điền.
2. Chọn loại "Đổi giờ nhận món", nhập nội dung > Bắt đầu xử lý.
3. Nhập Kết quả xử lý > Đã giải quyết (rule ghi note lên cơ hội) > Đã thông báo khách.
4. Tạo thêm vài yêu cầu (nhiều loại, nhiều tháng, nhiều team) cho KPI có số liệu.
5. List > chọn các dòng > Action > in PDF.

## 5. Tài liệu cho báo cáo B8

### 5.1 Bảng KPI (Bảng 15 của báo cáo)
Mục tiêu B1 lấy từ mục "4. Mục tiêu triển khai CRM" trong phần mô tả case study của nhóm (3 mục tiêu cụ thể). Bảng 3 (pain point và KPI) trong báo cáo nhóm đang trống, khi nhóm điền xong hãy đối chiếu lại cột này cho khớp.

| KPI / biểu đồ | Công thức | Đo mục tiêu nào ở B1 |
|---|---|---|
| Tổng yêu cầu / phản ánh | Số bản ghi `jb.order.request` có Thời điểm tiếp nhận trong khoảng lọc (và đúng Sales team nếu có chọn) | Mục tiêu 1: tiếp nhận đúng nhu cầu của khách |
| Yêu cầu thay đổi đã có kết quả xác minh (%) | Số yêu cầu loại "Đổi giờ" + "Đổi món" ở trạng thái Đã giải quyết hoặc Đã thông báo / số yêu cầu loại đó không bị hủy x 100 | Mục tiêu 2: bàn giao đủ thông tin trước khi xác nhận đơn |
| Giờ xử lý trung bình | Trung bình (Thời điểm giải quyết - Thời điểm tiếp nhận) tính bằng giờ, chỉ các yêu cầu Đã giải quyết / Đã thông báo | Mục tiêu 3: theo dõi phản hồi đến khi có kết quả |
| Tỷ lệ đã thông báo khách (%) | Số yêu cầu Đã thông báo / số yêu cầu không bị hủy x 100 | Mục tiêu 3 |
| Đang tồn đọng | Số yêu cầu ở trạng thái Mới tiếp nhận hoặc Đang xử lý | Mục tiêu 3 |
| Biểu đồ tròn: số yêu cầu theo loại | Đếm theo trường Loại yêu cầu | Mục tiêu 1 |
| Biểu đồ cột: số yêu cầu theo tháng | Đếm theo tháng của Thời điểm tiếp nhận | Mục tiêu 1 |
| Biểu đồ cột chồng: Sales team theo trạng thái | Đếm theo Sales team và Trạng thái | Mục tiêu 3 |
| Biểu đồ cột: giờ xử lý TB theo người phụ trách | Như "Giờ xử lý trung bình", nhóm theo Người phụ trách | Mục tiêu 3 |

### 5.2 Hướng dẫn sử dụng dashboard (1 trang, cho người dùng cuối)
1. **Mở dashboard:** CRM > Yêu cầu đơn hàng > Dashboard tổng hợp.
2. **Chọn khoảng thời gian:** ô "Thời gian tiếp nhận" lọc theo ngày khách gửi yêu cầu. Chọn "Tùy chọn" rồi nhập ngày bắt đầu và ngày kết thúc nếu cần khoảng riêng.
3. **Chọn Sales team:** ô "Sales team" chỉ giữ yêu cầu của team đó (ví dụ Bán hàng online hoặc CSKH). Chọn "Tất cả team" để xem toàn bộ.
4. **Đọc 5 thẻ số ở trên cùng:** tổng yêu cầu, tỷ lệ yêu cầu thay đổi đã có kết quả xác minh, giờ xử lý trung bình, tỷ lệ đã thông báo khách và số yêu cầu đang tồn đọng. Dòng chữ xanh nhỏ dưới mỗi thẻ cho biết thẻ đó đo mục tiêu nào.
5. **Đọc 4 biểu đồ:** theo loại yêu cầu, theo tháng, theo Sales team và trạng thái, và giờ xử lý theo người phụ trách. Rê chuột lên biểu đồ để xem số chính xác; bấm vào chú thích để ẩn/hiện một nhóm.
6. **Khi con số nhìn lạ:** thử chọn "Tất cả" thời gian và "Tất cả team". Muốn xem từng bản ghi tạo nên con số, vào CRM > Yêu cầu đơn hàng > Danh sách yêu cầu và lọc cùng điều kiện.
7. **Việc cần theo dõi hằng ngày:** thẻ "Đang tồn đọng" khác 0 nghĩa là còn yêu cầu chưa giải quyết; thẻ "Tỷ lệ đã thông báo khách" thấp nghĩa là khách chưa được báo kết quả.
