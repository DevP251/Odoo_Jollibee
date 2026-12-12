from odoo import fields, models


class CrmLead(models.Model):
    _inherit = 'crm.lead'

    jb_request_ids = fields.One2many('jb.order.request', 'lead_id', string='Yêu cầu / phản ánh')
    jb_request_count = fields.Integer('Số yêu cầu', compute='_compute_jb_request_count')

    def _compute_jb_request_count(self):
        data = self.env['jb.order.request']._read_group(
            [('lead_id', 'in', self.ids)], ['lead_id'], ['__count'])
        counts = {lead.id: count for lead, count in data}
        for lead in self:
            lead.jb_request_count = counts.get(lead.id, 0)

    def action_view_jb_requests(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Yêu cầu / phản ánh',
            'res_model': 'jb.order.request',
            'view_mode': 'tree,form',
            'domain': [('lead_id', '=', self.id)],
            'context': {
                'default_lead_id': self.id,
                'default_partner_id': self.partner_id.id,
                'default_team_id': self.team_id.id,
            },
        }
