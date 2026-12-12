# Chức năng khiếu nại đơn hàng Jollibee

Tài liệu này mô tả mã nguồn phần khiếu nại đã làm: plugin WordPress, workflow n8n, rule Odoo và custom addon. Luồng đã chạy thử trên Docker local; chưa cài phần khiếu nại lên EC2.

## 1. Khách gửi khiếu nại trên WordPress

Plugin: `wp_plugins/jollibee-complaints/` (gói cài đặt: `dist/jollibee-complaints-0.1.1.zip`).

- Form xuất hiện trong trang **My Account → Orders → View** của WooCommerce khi khách đã đăng nhập, chính là chủ đơn, và đơn ở trạng thái `processing` hoặc `completed`.
- Khách chọn **một món trong đơn**, loại vấn đề (`missing`, `wrong`, `quality`, `delivery`, `other`) và nhập nội dung khiếu nại. Form có CSS riêng, hai ô chọn thẳng hàng trên màn hình rộng và xếp một cột trên màn hình hẹp.
- Khi gửi, plugin kiểm tra lại chủ đơn, nonce, trạng thái đơn, dòng sản phẩm, loại vấn đề và nội dung ở phía server. Khách không thể gửi form cho đơn của người khác chỉ bằng cách sửa URL hoặc dữ liệu POST.
- Plugin gửi JSON từ server WordPress đến URL n8n được cấu hình tại **Settings → Jollibee Complaints**. Plugin không lưu tài khoản hay mật khẩu Odoo.
- Sau khi n8n trả HTTP thành công, trang đơn hiển thị thông báo đã gửi; nếu gửi lỗi, hiển thị thông báo thử lại.

Payload gồm: `request_id` (UUID chống trùng), `order_id` (ID đơn WooCommerce), `order_number`, `billing_email`, `order_item_id`, `sku`, `issue_type`, `description`.

## 2. n8n chuyển yêu cầu sang Odoo

Mẫu workflow: `automation/n8n_complaint_workflow.template.json`.

```text
WordPress plugin → POST /webhook/complaint trên n8n
                 → HTTP Request gửi JSON body tới Odoo On webhook
```

Template chứa `REPLACE_WITH_ODOO_WEBHOOK_URL` để thay bằng URL của rule Odoo khi cấu hình. Workflow này xử lý **khiếu nại**; luồng đồng bộ **đơn hàng WooCommerce → Odoo** là luồng khác và cần tạo đơn Odoo trước khi khiếu nại được xử lý.

## 3. Odoo xác định đúng đơn, khách và món

Mã Execute Code: `automation/odoo_complaint_webhook.py`. Rule dùng model `sale.order`, trigger **On webhook** và Target Record:

```python
model.search([('client_order_ref', '=', 'WC-' + str(payload.get('order_id')))], limit=1)
```

Luồng đồng bộ đơn WooCommerce → Odoo trên EC2 đã tạo đơn với `client_order_ref = 'WC-' + str(payload['id'])`. Vì vậy đơn Woo `#37` có thể được ghép với đơn Odoo mang mã `S…` thông qua tham chiếu `WC-37`; mã đơn `S` không bị đổi.

Sau khi tìm đơn, rule kiểm tra email thanh toán khớp email khách của đơn Odoo và SKU nằm trong một dòng của chính đơn đó. Rule kiểm tra `request_id` trước khi tạo để lần gửi lại cùng ID không tạo ticket trùng. Nếu không khớp dữ liệu, rule từ chối thay vì ghép sang đơn khác.

## 4. Custom addon Odoo lưu và xử lý ticket

Addon: `custom_addons/jollibee_order_complaint/`; model mới: `jollibee.order.complaint`. Addon tạo bảng dữ liệu riêng cho ticket, không tạo thêm `sale.order` và không đổi mã đơn Odoo.

Mỗi ticket lưu: tên, đơn bán Odoo (`order_id`), khách (`partner_id` lấy từ đơn), dòng sản phẩm bị phản ánh (`order_line_id`), loại vấn đề, nội dung, người phụ trách, nguồn tiếp nhận (`website` hoặc nhập tay), thời điểm tiếp nhận, trạng thái, kết quả xử lý và `external_request_id`. `external_request_id` có ràng buộc duy nhất để chống tạo trùng.

- Nhân viên có thể nhập ticket trực tiếp trong app **Customer Care → Order Complaints**.
- Kanban hiển thị ba cột **New**, **In progress**, **Resolved**, kể cả cột trống. Có thể chuyển sang bảng và mở form chi tiết. Thẻ Resolved làm nổi bật kết quả xử lý.
- Nút **Start processing** chuyển ticket từ New sang In progress. Nút **Resolve** chuyển sang Resolved; phải nhập kết quả xử lý trước khi đóng ticket.
- Ticket có chatter và hoạt động Odoo. Với khiếu nại thiếu món hoặc sai món từ WordPress, rule lên lịch hoạt động **Call** cho người phụ trách vào ngày hôm sau.
- Dòng sản phẩm trên ticket phải thuộc đúng đơn bán đã chọn. Khóa ngoại tới đơn và dòng sản phẩm dùng `ON DELETE RESTRICT`: không tự xóa ticket nếu ai đó xóa đơn đã liên kết.

## 5. Luồng đầy đủ

```text
Khách đặt đơn Woo #37
  → luồng đồng bộ đơn tạo Odoo sale.order S… với Customer Reference = WC-37
Khách mở đúng đơn #37 trên WP và gửi khiếu nại về một món
  → plugin WP kiểm tra quyền sở hữu đơn và gửi JSON tới n8n
  → n8n chuyển JSON tới Odoo On webhook
  → rule tìm đơn qua WC-37, kiểm tra email và SKU
  → addon tạo ticket gắn đúng đơn S… và dòng sản phẩm
  → nhân viên xử lý ticket trong Customer Care
```

Điều kiện để khiếu nại được tạo: đơn Woo đã đồng bộ thành đơn Odoo, `client_order_ref` đúng dạng `WC-<ID>`, email khách và SKU trùng giữa hai hệ thống. Plugin WordPress chỉ hiện form cho đơn `processing` hoặc `completed`.

## 6. Kiểm thử và phạm vi hiện tại

- Đã chạy đầu cuối WordPress → n8n → Odoo trên Docker local tách biệt EC2; ticket tạo được và liên kết đơn/dòng sản phẩm.
- Gửi lại cùng `request_id` không tạo ticket thứ hai. Email không khớp bị từ chối. Khách khác không thấy form của đơn không thuộc mình.
- Đã kiểm tra cú pháp PHP, manifest/XML Odoo, JSON workflow và nội dung ZIP plugin.
- Chưa cài hoặc kiểm thử phần khiếu nại này trên EC2. Code trên GitHub chỉ là mã nguồn; cần cài addon, plugin và cấu hình webhook ở môi trường EC2 trước khi dùng.
