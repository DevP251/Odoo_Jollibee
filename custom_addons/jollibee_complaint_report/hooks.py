def post_init_hook(env):
    """Phản ánh đã giải quyết từ trước khi cài module chưa có resolved_at:
    lấy tạm thời điểm sửa gần nhất (write_date) để các KPI có số liệu."""
    env.cr.execute(
        "UPDATE jollibee_order_complaint SET resolved_at = write_date "
        "WHERE state = 'resolved' AND resolved_at IS NULL"
    )
    env['jollibee.order.complaint'].invalidate_model(['resolved_at'])
    env['jollibee.order.complaint'].search([('state', '=', 'resolved')])._compute_resolve_hours()
