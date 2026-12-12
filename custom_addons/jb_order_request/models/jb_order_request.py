from odoo import api, fields, models
from odoo.exceptions import UserError


class JbOrderRequest(models.Model):
    _name = 'jb.order.request'
    _description = 'Yêu cầu / phản ánh gắn đơn hàng'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char('Mã yêu cầu', required=True, copy=False, readonly=True, default='New')
    request_type = fields.Selection(
        [
            ('consult', 'Tư vấn trước khi đặt'),
            ('change_time', 'Đổi giờ nhận món'),
            ('change_item', 'Đổi món / số lượng'),
            ('complaint', 'Phản ánh sau giao hàng'),
        ],
        string='Loại yêu cầu', required=True, default='change_time', tracking=True)
    state = fields.Selection(
        [
            ('new', 'Mới tiếp nhận'),
            ('processing', 'Đang xử lý'),
            ('resolved', 'Đã giải quyết'),
            ('notified', 'Đã thông báo khách'),
            ('cancel', 'Đã hủy'),
        ],
        string='Trạng thái', required=True, default='new', copy=False, tracking=True)
    priority = fields.Selection(
        [('0', 'Thường'), ('1', 'Cao'), ('2', 'Khẩn')], string='Mức ưu tiên', default='0')

    partner_id = fields.Many2one('res.partner', string='Khách hàng', required=True, tracking=True)
    sale_order_id = fields.Many2one('sale.order', string='Đơn hàng', tracking=True)
    lead_id = fields.Many2one('crm.lead', string='Cơ hội', tracking=True)
    team_id = fields.Many2one('crm.team', string='Sales team')
    user_id = fields.Many2one(
        'res.users', string='Người phụ trách', default=lambda self: self.env.user, tracking=True)
    company_id = fields.Many2one(
        'res.company', string='Công ty', required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id')

    description = fields.Text('Nội dung khách đề nghị / phản ánh', required=True)
    resolution = fields.Text('Kết quả xử lý', tracking=True)

    date_received = fields.Datetime('Thời điểm tiếp nhận', default=fields.Datetime.now, required=True)
    date_resolved = fields.Datetime('Thời điểm giải quyết', readonly=True, copy=False)
    date_notified = fields.Datetime('Thời điểm thông báo khách', readonly=True, copy=False)

    order_amount = fields.Monetary(
        'Giá trị đơn', related='sale_order_id.amount_total', store=True,
        currency_field='currency_id')
    resolve_hours = fields.Float(
        'Giờ xử lý', compute='_compute_resolve_hours', store=True, group_operator='avg')
    notified_pct = fields.Float(
        'Đã thông báo khách (%)', compute='_compute_notified_pct', store=True,
        group_operator='avg')

    @api.depends('date_received', 'date_resolved')
    def _compute_resolve_hours(self):
        for rec in self:
            if rec.date_received and rec.date_resolved:
                delta = rec.date_resolved - rec.date_received
                rec.resolve_hours = delta.total_seconds() / 3600.0
            else:
                rec.resolve_hours = 0.0

    @api.depends('state')
    def _compute_notified_pct(self):
        for rec in self:
            rec.notified_pct = 100.0 if rec.state == 'notified' else 0.0

    @api.onchange('sale_order_id')
    def _onchange_sale_order_id(self):
        order = self.sale_order_id
        if order:
            self.partner_id = order.partner_id
            self.lead_id = order.opportunity_id
            self.team_id = order.team_id

    @api.onchange('lead_id')
    def _onchange_lead_id(self):
        lead = self.lead_id
        if lead:
            if not self.partner_id and lead.partner_id:
                self.partner_id = lead.partner_id
            if lead.team_id:
                self.team_id = lead.team_id

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals['name'] == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('jb.order.request') or 'New'
        return super().create(vals_list)

    def _check_state(self, allowed, message):
        for rec in self:
            if rec.state not in allowed:
                raise UserError(message)

    def action_start(self):
        self._check_state(('new',), 'Chỉ yêu cầu ở trạng thái "Mới tiếp nhận" mới bắt đầu xử lý được.')
        for rec in self:
            if not rec.user_id:
                raise UserError('Hãy chọn người phụ trách trước khi bắt đầu xử lý.')
        self.write({'state': 'processing'})

    def action_resolve(self):
        self._check_state(('new', 'processing'), 'Yêu cầu này đã được giải quyết hoặc đã hủy.')
        for rec in self:
            if not rec.resolution:
                raise UserError('Hãy nhập "Kết quả xử lý" trước khi đánh dấu đã giải quyết.')
        self.write({'state': 'resolved', 'date_resolved': fields.Datetime.now()})

    def action_notify(self):
        self._check_state(('resolved',), 'Chỉ yêu cầu "Đã giải quyết" mới thông báo cho khách được.')
        self.write({'state': 'notified', 'date_notified': fields.Datetime.now()})
        for rec in self:
            rec.message_post(
                body='Đã thông báo kết quả cho khách hàng %s.' % rec.partner_id.display_name,
                subtype_xmlid='mail.mt_note')

    def action_cancel(self):
        self._check_state(('new', 'processing'), 'Chỉ hủy được yêu cầu chưa giải quyết.')
        self.write({'state': 'cancel'})

    def action_reset(self):
        self.write({
            'state': 'new', 'date_resolved': False, 'date_notified': False,
        })

    # ------------------------------------------------------------------
    # Dashboard (B8): một hàm trả toàn bộ số liệu cho màn Dashboard tổng hợp
    # ------------------------------------------------------------------
    @api.model
    def _jb_local_day_to_utc(self, day, end=False):
        """'2026-12-01' (ngày theo múi giờ user) -> chuỗi datetime UTC."""
        import pytz
        from datetime import datetime, time, timedelta
        tz = pytz.timezone(self.env.user.tz or 'UTC')
        d = fields.Date.to_date(day)
        local = tz.localize(datetime.combine(d + timedelta(days=1 if end else 0), time.min))
        return fields.Datetime.to_string(local.astimezone(pytz.utc).replace(tzinfo=None))

    @api.model
    def get_dashboard_data(self, date_from=False, date_to=False, team_id=False):
        domain = []
        if date_from:
            domain.append(('date_received', '>=', self._jb_local_day_to_utc(date_from)))
        if date_to:
            domain.append(('date_received', '<', self._jb_local_day_to_utc(date_to, end=True)))
        if team_id:
            domain.append(('team_id', '=', int(team_id)))

        type_label = dict(self._fields['request_type']._description_selection(self.env))
        state_label = dict(self._fields['state']._description_selection(self.env))
        state_order = ['new', 'processing', 'resolved', 'notified', 'cancel']

        total = self.search_count(domain)
        by_state = {s: c for s, c in self._read_group(domain, ['state'], ['__count'])}
        active = total - by_state.get('cancel', 0)
        open_count = by_state.get('new', 0) + by_state.get('processing', 0)
        notified = by_state.get('notified', 0)

        # K2: yêu cầu thay đổi (đổi giờ / đổi món) đã có kết quả xác minh
        change_dom = domain + [('request_type', 'in', ('change_time', 'change_item')),
                               ('state', '!=', 'cancel')]
        change_total = self.search_count(change_dom)
        change_done = self.search_count(change_dom + [('state', 'in', ('resolved', 'notified'))])

        done_dom = domain + [('state', 'in', ('resolved', 'notified'))]
        avg_hours = (self._read_group(done_dom, [], ['resolve_hours:avg']) or [(0.0,)])[0][0] or 0.0

        by_type = [
            {'label': type_label[t], 'value': c}
            for t, c in self._read_group(domain, ['request_type'], ['__count'])
        ]
        by_month = [
            {'label': m.strftime('%m/%Y') if m else 'N/A', 'value': c}
            for m, c in self._read_group(domain, ['date_received:month'], ['__count'],
                                         order='date_received:month')
        ]
        team_state = {}
        for team, state, c in self._read_group(domain, ['team_id', 'state'], ['__count']):
            team_state.setdefault(team.display_name if team else 'Chưa có team', {})[state] = c
        hours_by_user = [
            {'label': user.display_name if user else 'Chưa phân công', 'value': round(h or 0.0, 2)}
            for user, h in self._read_group(done_dom, ['user_id'], ['resolve_hours:avg'])
        ]

        def pct(a, b):
            return round(100.0 * a / b, 1) if b else 0.0

        return {
            'kpis': {
                'total': total,
                'change_result_pct': pct(change_done, change_total),
                'change_total': change_total,
                'avg_hours': round(avg_hours, 1),
                'notified_pct': pct(notified, active),
                'open_count': open_count,
            },
            'by_type': by_type,
            'by_month': by_month,
            'team_state': {
                'states': [{'key': s, 'label': state_label[s]} for s in state_order],
                'teams': [{'label': t, 'counts': [v.get(s, 0) for s in state_order]}
                          for t, v in sorted(team_state.items())],
            },
            'hours_by_user': hours_by_user,
            'teams': self.env['crm.team'].search_read([], ['name']),
        }
