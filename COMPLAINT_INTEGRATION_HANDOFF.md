# Bàn giao phần khiếu nại đơn hàng WordPress → Odoo

Tài liệu này mô tả phần đã làm để nhóm tích hợp với `jb_order_request` (module yêu cầu/phản ánh và dashboard). Mã nguồn được đưa lên GitHub để cùng sửa; **chưa cài `jollibee_order_complaint` lên EC2**. Hiện hai module lưu dữ liệu ở hai model khác nhau, nên dashboard `jb_order_request` không tự đếm khiếu nại từ module này.

## 1. Thành phần và trách nhiệm

| Thành phần | Mã nguồn | Việc làm |
| --- | --- | --- |
| Plugin WordPress | `wp_plugins/jollibee-complaints/` | Hiện form khiếu nại trong trang chi tiết đơn WooCommerce. Chỉ khách đã đăng nhập và là chủ đơn đang `processing` hoặc `completed` mới thấy/gửi được form. Khách chọn đúng dòng sản phẩm, loại vấn đề và nhập mô tả. Plugin kiểm tra lại quyền, nonce, trạng thái đơn và dòng hàng ở server trước khi gửi JSON tới n8n. |
| Workflow n8n | `automation/n8n_complaint_workflow.template.json` | Nhận POST từ plugin tại `/webhook/complaint`, chuyển JSON body sang webhook Odoo. URL Odoo trong template là placeholder, không chứa secret thật. Đây là workflow khiếu nại mới, độc lập với workflow đồng bộ đơn hiện có. |
| Automation Odoo | `automation/odoo_complaint_webhook.py` | Execute Code trên model `sale.order`, trigger `On webhook`. Tìm đúng đơn bằng `client_order_ref = WC-<Woo order id>`, kiểm tra email/SKU, bỏ qua `request_id` đã xử lý, tạo khiếu nại và đặt hoạt động gọi khách cho lỗi thiếu/sai món. |
| Addon Odoo khiếu nại | `custom_addons/jollibee_order_complaint/` | Model `jollibee.order.complaint`, liên kết tới `sale.order` và `sale.order.line`; có người phụ trách, nguồn tiếp nhận, trạng thái, kết quả xử lý, Kanban theo trạng thái và form nhập tay cho nhân viên. |
| Module nhóm đã merge | `custom_addons/jb_order_request/` | Model `jb.order.request` cho nhiều loại yêu cầu/phản ánh, nút trên đơn bán/cơ hội, PDF và dashboard KPI. Hiện chưa nhận dữ liệu từ luồng khiếu nại WordPress ở trên. |

## 2. Mã đơn và luồng dữ liệu

Workflow WooCommerce → Odoo **đang chạy trên EC2** đã tạo đơn Odoo với `client_order_ref = 'WC-' + str(payload['id'])`. Odoo vẫn cấp mã đơn bán bình thường, ví dụ `S00014`; `WC-37` chỉ là tham chiếu tới đơn WooCommerce `#37`. Phần khiếu nại dựa vào tham chiếu này, không tạo thêm đơn bán hay thay đổi mã `S`.

```text
Khách đăng nhập WP → mở đơn Woo #37 → chọn món và gửi khiếu nại
  → plugin kiểm tra quyền sở hữu đơn và POST JSON tới n8n
  → n8n chuyển JSON tới Odoo On webhook
  → Odoo tìm sale.order có client_order_ref = WC-37 (ví dụ S00014)
  → đối chiếu email khách và SKU với chính đơn S00014
  → tạo ticket gắn sale.order + sale.order.line; chống trùng bằng request_id
  → nếu thiếu/sai món, lên lịch hoạt động Call cho người phụ trách
```

Payload do plugin gửi: `request_id` (UUID), `order_id` (ID đơn Woo), `order_number`, `billing_email`, `order_item_id`, `sku`, `issue_type` (`missing`, `wrong`, `quality`, `delivery`, `other`) và `description`. Plugin không giữ tài khoản hay mật khẩu Odoo. SKU phải giống nhau giữa WooCommerce và Odoo. Đơn Odoo cần đồng bộ xong trước khi gửi khiếu nại.

## 3. Chỗ trùng với module báo cáo và cách tích hợp

`jollibee.order.complaint` và `jb.order.request` đều là bản ghi tiếp nhận/phản ánh, nhưng **không dùng chung bảng**. Nếu cài và vận hành cả hai như hiện tại, ticket WordPress chỉ xuất hiện trong app Customer Care, còn KPI/PDF của `jb_order_request` không tính ticket đó. Hai addon không trùng tên model hoặc file, nhưng trùng nghiệp vụ.

Hướng nhóm nên thống nhất trước khi cài production: dùng **một model chính `jb.order.request`** cho cả phản ánh nhân viên nhập và khiếu nại từ WordPress. Có thể giữ plugin WordPress và n8n như hiện tại; đổi phần nhận ở Odoo để tạo `jb.order.request` với `request_type='complaint'`, `sale_order_id` là đơn tìm qua `client_order_ref`, `partner_id` từ đơn, `description` từ khách. Để không mất chức năng đã thử local, cần bổ sung hoặc xử lý tương đương các dữ liệu: dòng sản phẩm bị phản ánh (`sale.order.line`), loại lỗi chi tiết, nguồn `website`, `external_request_id` duy nhất để chống gửi trùng; đồng thời giữ kiểm tra email/SKU và lịch Call cho lỗi thiếu/sai món. Khi đó dashboard/PDF của nhóm đọc chung một nguồn dữ liệu.

**Chưa thay đổi module `jb_order_request` trong commit bàn giao này.** Không cài riêng `jollibee_order_complaint` lên EC2 trước khi nhóm chốt cách hợp nhất dữ liệu, để tránh hai nơi xử lý khiếu nại song song.

## 4. Kiểm thử đã làm và giới hạn

- Luồng WordPress → n8n → Odoo đã chạy đầu cuối trên Docker local tách biệt EC2: ticket được gắn đơn/dòng hàng; thử gửi lại cùng `request_id` không tạo bản ghi trùng; email không khớp bị từ chối.
- Form WordPress và Kanban Odoo đã chỉnh giao diện trên local. Addon hiện có ba trạng thái `New`, `In progress`, `Resolved`; kết quả xử lý là bắt buộc khi chuyển sang `Resolved`.
- Chưa kiểm thử phần khiếu nại trên EC2, chưa xác nhận `jb_order_request` đã được cài trên database EC2. Commit GitHub không đồng nghĩa với cài addon vào Odoo.

## 5. File triển khai

- Mã nguồn plugin: `wp_plugins/jollibee-complaints/`; ZIP cài qua WordPress Admin: `dist/jollibee-complaints-0.1.1.zip`.
- Addon Odoo: `custom_addons/jollibee_order_complaint/`.
- Rule Odoo: `automation/odoo_complaint_webhook.py` (mã tham khảo để chuyển sang model thống nhất).
- Workflow n8n: `automation/n8n_complaint_workflow.template.json`; thay `REPLACE_WITH_ODOO_WEBHOOK_URL` bằng URL thật khi triển khai và giữ URL đó kín.
