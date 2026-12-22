from odoo import api, fields, models


class JollibeeOrderComplaint(models.Model):
    _inherit = "jollibee.order.complaint"

    # Các trường bổ sung chỉ phục vụ báo cáo, không đổi hành vi của module chức năng.
    team_id = fields.Many2one(
        "crm.team", string="Sales team", related="order_id.team_id", store=True, readonly=True)
    resolved_at = fields.Datetime(string="Resolved at", readonly=True, copy=False)
    resolve_hours = fields.Float(
        string="Resolve hours", compute="_compute_resolve_hours", store=True, group_operator="avg")

    def init(self):
        # Phản ánh đã giải quyết trước khi cài module chưa có resolved_at:
        # tạm lấy lần sửa gần nhất, nên giờ xử lý của dữ liệu cũ chỉ là ước tính.
        self.env.cr.execute("""
            UPDATE jollibee_order_complaint
               SET resolved_at = write_date,
                   resolve_hours = GREATEST(EXTRACT(EPOCH FROM write_date - submitted_at) / 3600.0, 0)
             WHERE state = 'resolved' AND resolved_at IS NULL AND submitted_at IS NOT NULL
        """)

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
        records._jd_sync_resolved_at()
        return records

    def write(self, vals):
        res = super().write(vals)
        if "state" in vals:
            self._jd_sync_resolved_at()
        return res

    def _jd_sync_resolved_at(self):
        now = fields.Datetime.now()
        self.filtered(lambda r: r.state == "resolved" and not r.resolved_at).resolved_at = now
        self.filtered(lambda r: r.state != "resolved" and r.resolved_at).resolved_at = False

    @api.model
    def get_dashboard_data(self, date_from=False, date_to=False, team_id=False):
        to_utc = self.env["crm.lead"]._jd_local_day_to_utc
        domain = []
        if date_from:
            domain.append(("submitted_at", ">=", to_utc(date_from)))
        if date_to:
            domain.append(("submitted_at", "<", to_utc(date_to, end=True)))
        if team_id:
            domain.append(("team_id", "=", int(team_id)))
        records = self.search(domain)

        with_item = records.filtered("order_line_id")
        resolved = records.filtered(lambda r: r.state == "resolved")
        open_ = records - resolved
        timed = resolved.filtered("resolved_at")
        # P2: hồ sơ đã giải quyết có đủ mã đơn, nội dung phản ánh và kết quả xử lý
        complete = resolved.filtered(
            lambda r: r.order_id and (r.description or "").strip() and (r.resolution or "").strip())

        def pct(a, b):
            return round(100.0 * a / b, 1) if b else 0.0

        def avg_hours(recs):
            return round(sum(recs.mapped("resolve_hours")) / len(recs), 1) if recs else 0.0

        issue_labels = dict(self._fields["issue_type"]._description_selection(self.env))
        state_labels = dict(self._fields["state"]._description_selection(self.env))

        by_issue = [
            {"label": label, "value": len(recs), "ids": recs.ids}
            for key, label in issue_labels.items()
            for recs in [records.filtered(lambda r: r.issue_type == key)]
            if recs
        ]

        month = {}
        for rec in records.filtered("submitted_at"):
            key = fields.Datetime.context_timestamp(self, rec.submitted_at).strftime("%Y-%m")
            month.setdefault(key, []).append(rec.id)
        by_month = [
            {"label": "%s/%s" % (k[5:], k[:4]), "value": len(month[k]), "ids": month[k]}
            for k in sorted(month)
        ]

        team_rows = {}
        for rec in records:
            name = rec.team_id.name or "Chưa có team"
            row = team_rows.setdefault(name, {key: [] for key in state_labels})
            row[rec.state].append(rec.id)

        by_user = {}
        for rec in timed:
            name = rec.user_id.name or "Chưa phân công"
            by_user[name] = by_user.get(name, self.browse()) | rec

        return {
            "kpis": {
                "total": len(records),
                "total_ids": records.ids,
                "item_pct": pct(len(with_item), len(records)),
                "item_sub": "%d / %d phản ánh" % (len(with_item), len(records)),
                "item_ids": with_item.ids,
                "resolved_pct": pct(len(resolved), len(records)),
                "resolved_sub": "%d / %d phản ánh" % (len(resolved), len(records)),
                "resolved_ids": resolved.ids,
                "avg_hours": avg_hours(timed),
                "hours_sub": "Tính trên %d phản ánh đã giải quyết" % len(timed),
                "hours_ids": timed.ids,
                "p2_pct": pct(len(complete), len(resolved)) if resolved else None,
                "p2_sub": "%d / %d hồ sơ Resolved" % (len(complete), len(resolved)),
                "p2_ids": resolved.ids,
                "open_count": len(open_),
                "open_ids": open_.ids,
            },
            "by_issue": by_issue,
            "by_month": by_month,
            "team_state": {
                "states": [{"key": k, "label": lbl} for k, lbl in state_labels.items()],
                "teams": [
                    {
                        "label": team,
                        "counts": [len(row[k]) for k in state_labels],
                        "ids": [row[k] for k in state_labels],
                    }
                    for team, row in sorted(team_rows.items())
                ],
            },
            "hours_by_user": [
                {"label": name, "value": avg_hours(recs), "ids": recs.ids}
                for name, recs in sorted(by_user.items())
            ],
            "teams": self.env["crm.team"].search_read([], ["name"]),
        }
