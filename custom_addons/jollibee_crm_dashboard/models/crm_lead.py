from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models

# P4: cơ hội Lost đủ số ngày này kể từ ngày đóng thì phải có lịch liên hệ lại
LOST_FOLLOWUP_DAYS = 7


class CrmLead(models.Model):
    _inherit = "crm.lead"

    @api.model
    def _jd_local_day_to_utc(self, day, end=False):
        """Start of a local day (or start of the next one when end=True) as naive UTC."""
        tz = pytz.timezone(self.env.user.tz or "UTC")
        d = fields.Date.to_date(day)
        if end:
            d += timedelta(days=1)
        return tz.localize(datetime.combine(d, time.min)).astimezone(pytz.utc).replace(tzinfo=None)

    def _jd_status(self):
        """won / lost / open. Won also covers stages not flagged is_won but at 100%."""
        self.ensure_one()
        if self.stage_id.is_won or self.probability == 100:
            return "won"
        if not self.active:
            return "lost"
        return "open"

    def _jd_with_followup(self):
        """Bản ghi có activity đang chờ, hoặc đã hoàn thành một activity sau ngày đóng."""
        done = {}
        msgs = self.env["mail.message"].sudo().search_read(
            [("model", "=", "crm.lead"), ("res_id", "in", self.ids), ("mail_activity_type_id", "!=", False)],
            ["res_id", "date"])
        for m in msgs:
            done[m["res_id"]] = max(done.get(m["res_id"], m["date"]), m["date"])
        return self.filtered(
            lambda r: r.activity_ids or (r.id in done and done[r.id] >= (r.date_closed or r.write_date)))

    @api.model
    def _jd_order_link_kpi(self, date_from, date_to, team_id):
        """P1: đơn bán đã xác nhận có khách hàng và cơ hội, khách trên đơn khớp khách của cơ hội."""
        domain = [("state", "in", ("sale", "done"))]
        if date_from:
            domain.append(("date_order", ">=", self._jd_local_day_to_utc(date_from)))
        if date_to:
            domain.append(("date_order", "<", self._jd_local_day_to_utc(date_to, end=True)))
        if team_id:
            domain.append(("team_id", "=", int(team_id)))
        orders = self.env["sale.order"].search(domain)
        linked = orders.filtered(
            lambda o: o.partner_id and o.opportunity_id.partner_id
            and o.opportunity_id.partner_id.commercial_partner_id == o.partner_id.commercial_partner_id)
        return orders, linked

    @api.model
    def get_dashboard_data(self, date_from=False, date_to=False, team_id=False):
        domain = []
        if date_from:
            domain.append(("create_date", ">=", self._jd_local_day_to_utc(date_from)))
        if date_to:
            domain.append(("create_date", "<", self._jd_local_day_to_utc(date_to, end=True)))
        if team_id:
            domain.append(("team_id", "=", int(team_id)))
        # archived leads are the lost ones, so they must be included
        leads = self.with_context(active_test=False).search(domain)

        won = lost = open_ = self.browse()
        for lead in leads:
            st = lead._jd_status()
            if st == "won":
                won |= lead
            elif st == "lost":
                lost |= lead
            else:
                open_ |= lead

        def pct(a, b):
            return round(100.0 * a / b, 1) if b else 0.0

        def pct_or_none(a, b):
            # chưa có bản ghi nào trong phạm vi thì không có tỷ lệ (dashboard hiện "–")
            return pct(a, b) if b else None

        opps = leads.filtered(lambda r: r.type == "opportunity")
        complete = opps.filtered(
            lambda r: r.partner_id and (r.phone or r.email_from) and r.expected_revenue > 0)
        with_activity = open_.filtered(lambda r: r.activity_state)
        overdue = open_.filtered(lambda r: r.activity_state == "overdue")

        # P4: Lost đủ LOST_FOLLOWUP_DAYS ngày kể từ ngày đóng có lịch liên hệ lại
        cutoff = fields.Datetime.now() - timedelta(days=LOST_FOLLOWUP_DAYS)
        lost_due = lost.filtered(lambda r: (r.date_closed or r.write_date) <= cutoff)
        lost_followed = lost_due._jd_with_followup()
        # P5 (2): Lost có quản lý (nhóm Sales Administrator) trong danh sách theo dõi
        managers = self.env.ref("sales_team.group_sale_manager").users.partner_id
        lost_watched = lost.filtered(lambda r: r.message_partner_ids & managers)
        # P1: đơn bán đã xác nhận liên kết đúng khách hàng và cơ hội
        orders, orders_linked = self._jd_order_link_kpi(date_from, date_to, team_id)

        # funnel: every non-lost lead counted by stage name (teams share stage names)
        funnel = {}
        for lead in leads - lost:
            name = lead.stage_id.name or "Chưa có giai đoạn"
            seq, ids = funnel.get(name, (lead.stage_id.sequence, []))
            funnel[name] = (min(seq, lead.stage_id.sequence), ids + [lead.id])
        funnel_rows = [
            {"label": k, "value": len(v[1]), "ids": v[1]}
            for k, v in sorted(funnel.items(), key=lambda i: (i[1][0], i[0]))
        ]

        month = {}
        for lead in leads:
            key = fields.Datetime.context_timestamp(self, lead.create_date).strftime("%Y-%m")
            month.setdefault(key, []).append(lead.id)
        by_month = [
            {"label": "%s/%s" % (k[5:], k[:4]), "value": len(month[k]), "ids": month[k]}
            for k in sorted(month)
        ]

        team_rows = {}
        for lead in leads:
            name = lead.team_id.name or "Chưa có team"
            row = team_rows.setdefault(name, {"open": [], "won": [], "lost": []})
            row[lead._jd_status()].append(lead.id)
        states = [("open", "Đang xử lý"), ("won", "Thành công"), ("lost", "Thất bại")]

        def group_count(recs, field, empty):
            out = {}
            for r in recs:
                label = (r[field].name or empty) if r[field] else empty
                out.setdefault(label, []).append(r.id)
            return [
                {"label": k, "value": len(v), "ids": v}
                for k, v in sorted(out.items(), key=lambda i: -len(i[1]))
            ]

        return {
            "kpis": {
                "total": len(leads),
                "total_sub": "%d lead, %d cơ hội" % (len(leads) - len(opps), len(opps)),
                "total_ids": leads.ids,
                "conv_pct": pct(len(won), len(won) + len(lost)),
                "conv_sub": "%d thành công / %d thất bại" % (len(won), len(lost)),
                "closed_ids": (won | lost).ids,
                "complete_pct": pct(len(complete), len(opps)),
                "complete_sub": "%d / %d cơ hội" % (len(complete), len(opps)),
                "complete_ids": complete.ids,
                "won_revenue": round(sum(won.mapped("expected_revenue"))),
                "pipeline_revenue": round(sum(open_.mapped("expected_revenue"))),
                "won_ids": won.ids,
                "follow_pct": pct(len(with_activity), len(open_)),
                "follow_sub": "%d / %d đang mở, %d quá hạn" % (len(with_activity), len(open_), len(overdue)),
                "follow_ids": with_activity.ids,
                "p4_pct": pct_or_none(len(lost_followed), len(lost_due)),
                "p4_sub": "%d / %d Lost đủ %d ngày" % (len(lost_followed), len(lost_due), LOST_FOLLOWUP_DAYS),
                "p4_ids": lost_due.ids,
                "p5b_pct": pct_or_none(len(lost_watched), len(lost)),
                "p5b_sub": "%d / %d cơ hội Lost" % (len(lost_watched), len(lost)),
                "p5b_ids": lost.ids,
                "p1_pct": pct_or_none(len(orders_linked), len(orders)),
                "p1_sub": "%d / %d đơn đã xác nhận" % (len(orders_linked), len(orders)),
                "p1_ids": orders.ids,
            },
            "funnel": funnel_rows,
            "by_month": by_month,
            "team_status": {
                "states": [{"key": k, "label": lbl} for k, lbl in states],
                "teams": [
                    {
                        "label": t,
                        "counts": [len(v[k]) for k, _ in states],
                        "ids": [v[k] for k, _ in states],
                    }
                    for t, v in sorted(team_rows.items())
                ],
            },
            "lost_reasons": group_count(lost, "lost_reason_id", "Chưa ghi lý do"),
            "sources": group_count(leads, "source_id", "Không rõ nguồn"),
            "teams": self.env["crm.team"].search_read([], ["name"]),
        }
