from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class JollibeeOrderComplaint(models.Model):
    _name = "jollibee.order.complaint"
    _description = "Order complaint"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc, id desc"

    name = fields.Char(required=True, default=lambda self: _("New complaint"))
    order_id = fields.Many2one("sale.order", required=True, ondelete="restrict", tracking=True)
    partner_id = fields.Many2one("res.partner", related="order_id.partner_id", store=True, readonly=True)
    order_line_id = fields.Many2one("sale.order.line", string="Affected item", ondelete="restrict")
    issue_type = fields.Selection([
        ("missing", "Missing item"),
        ("wrong", "Wrong item"),
        ("quality", "Food quality"),
        ("delivery", "Delivery"),
        ("other", "Other"),
    ], required=True, default="other", tracking=True)
    description = fields.Text(required=True)
    state = fields.Selection([
        ("new", "New"),
        ("progress", "In progress"),
        ("resolved", "Resolved"),
    ], required=True, default="new", tracking=True, group_expand=True)
    resolution = fields.Text(string="Resolution")
    user_id = fields.Many2one("res.users", string="Assigned to", default=lambda self: self.env.user)
    origin = fields.Selection([("manual", "Entered by staff"), ("website", "Customer website")], default="manual", required=True)
    external_request_id = fields.Char(index=True, copy=False)
    submitted_at = fields.Datetime(default=fields.Datetime.now, readonly=True)

    _sql_constraints = [
        ("external_request_unique", "unique(external_request_id)", "This website complaint has already been received."),
    ]

    @api.constrains("order_id", "order_line_id")
    def _check_order_line(self):
        for complaint in self:
            if complaint.order_line_id and complaint.order_line_id.order_id != complaint.order_id:
                raise ValidationError(_("The affected item must belong to the selected order."))

    @api.constrains("state", "resolution")
    def _check_resolution(self):
        for complaint in self:
            if complaint.state == "resolved" and not (complaint.resolution or "").strip():
                raise ValidationError(_("Enter the resolution before closing the complaint."))

    def action_start(self):
        self.write({"state": "progress"})

    def action_resolve(self):
        self.write({"state": "resolved"})
