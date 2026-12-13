from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models


class JollibeeOrderComplaint(models.Model):
    _inherit = "jollibee.order.complaint"

    # Các trường bổ sung chỉ phục vụ báo cáo, không đổi hành vi của module chức năng.
    team_id = fields.Many2one(
        "crm.team", string="Sales team", related="order_id.team_id", store=True, readonly=True,
    )
    resolved_at = fields.Datetime(string="Resolved at", readonly=True, copy=False)
    resolve_hours = fields.Float(
        string="Resolve hours", compute="_compute_resolve_hours", store=True, aggregator="avg",
    )

    @api.depends("resolved_at", "submitted_at")
    def _compute_resolve_hours(self):
        for rec in self:
            if rec.resolved_at and rec.submitted_at:
                rec.resolve_hours = (rec.resolved_at - rec.submitted_at).total_seconds() / 3600.0
            else:
                rec.resolve_hours = 0.0

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._sync_resolved_at()
        return records

    def write(self, vals):
        res = super().write(vals)
        if "state" in vals:
            self._sync_resolved_at()
        return res

    def _sync_resolved_at(self):
        now = fields.Datetime.now()
        self.filtered(lambda r: r.state == "resolved" and not r.resolved_at).resolved_at = now
        self.filtered(lambda r: r.state != "resolved" and r.resolved_at).resolved_at = False

    # ------------------------------------------------------------------
    # Dashboard: một hàm trả toàn bộ số liệu cho màn Dashboard
    # ------------------------------------------------------------------
    @api.model
    def _jc_local_day_to_utc(self, day, end=False):
        """'2026-12-01' (ngày theo múi giờ của user) -> chuỗi datetime UTC."""
        tz = pytz.timezone(self.env.user.tz or "UTC")
        d = fields.Date.to_date(day)
        local = tz.localize(datetime.combine(d + timedelta(days=1 if end else 0), time.min))
        return fields.Datetime.to_string(local.astimezone(pytz.utc).replace(tzinfo=None))

    @api.model
    def get_dashboard_data(self, date_from=False, date_to=False, team_id=False):
        domain = []
        if date_from:
            domain.append(("submitted_at", ">=", self._jc_local_day_to_utc(date_from)))
        if date_to:
            domain.append(("submitted_at", "<", self._jc_local_day_to_utc(date_to, end=True)))
        if team_id:
            domain.append(("team_id", "=", int(team_id)))

        issue_label = dict(self._fields["issue_type"]._description_selection(self.env))
        state_label = dict(self._fields["state"]._description_selection(self.env))
        state_order = ["new", "progress", "resolved"]

        total = self.search_count(domain)
        by_state = dict(self._read_group(domain, ["state"], ["__count"]))
        resolved = by_state.get("resolved", 0)
        open_count = by_state.get("new", 0) + by_state.get("progress", 0)
        with_item = self.search_count(domain + [("order_line_id", "!=", False)])

        done_dom = domain + [("state", "=", "resolved"), ("resolved_at", "!=", False)]
        avg_hours = (self._read_group(done_dom, [], ["resolve_hours:avg"]) or [(0.0,)])[0][0] or 0.0

        by_issue = [
            {"label": issue_label[k], "value": c}
            for k, c in self._read_group(domain, ["issue_type"], ["__count"])
        ]
        by_month = [
            {"label": m.strftime("%m/%Y") if m else "N/A", "value": c}
            for m, c in self._read_group(
                domain, ["submitted_at:month"], ["__count"], order="submitted_at:month")
        ]
        team_state = {}
        for team, state, c in self._read_group(domain, ["team_id", "state"], ["__count"]):
            team_state.setdefault(team.display_name if team else "Chưa có team", {})[state] = c
        hours_by_user = [
            {"label": user.display_name if user else "Chưa phân công", "value": round(h or 0.0, 2)}
            for user, h in self._read_group(done_dom, ["user_id"], ["resolve_hours:avg"])
        ]

        def pct(a, b):
            return round(100.0 * a / b, 1) if b else 0.0

        return {
            "kpis": {
                "total": total,
                "item_pct": pct(with_item, total),
                "resolved_pct": pct(resolved, total),
                "avg_hours": round(avg_hours, 1),
                "open_count": open_count,
            },
            "by_issue": by_issue,
            "by_month": by_month,
            "team_state": {
                "states": [{"key": s, "label": state_label[s]} for s in state_order],
                "teams": [
                    {"label": t, "counts": [v.get(s, 0) for s in state_order]}
                    for t, v in sorted(team_state.items())
                ],
            },
            "hours_by_user": hours_by_user,
            "teams": self.env["crm.team"].search_read([], ["name"]),
        }
