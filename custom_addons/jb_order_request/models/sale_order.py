from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    jb_request_ids = fields.One2many('jb.order.request', 'sale_order_id', string='Yêu cầu / phản ánh')
    jb_request_count = fields.Integer('Số yêu cầu', compute='_compute_jb_request_count')

    def _compute_jb_request_count(self):
        data = self.env['jb.order.request']._read_group(
            [('sale_order_id', 'in', self.ids)], ['sale_order_id'], ['__count'])
        counts = {order.id: count for order, count in data}
        for order in self:
            order.jb_request_count = counts.get(order.id, 0)

    def action_view_jb_requests(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Yêu cầu / phản ánh',
            'res_model': 'jb.order.request',
            'view_mode': 'tree,form',
            'domain': [('sale_order_id', '=', self.id)],
            'context': {
                'default_sale_order_id': self.id,
                'default_partner_id': self.partner_id.id,
                'default_lead_id': self.opportunity_id.id,
                'default_team_id': self.team_id.id,
            },
        }
