from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models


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

        opps = leads.filtered(lambda r: r.type == "opportunity")
        complete = opps.filtered(
            lambda r: r.partner_id and (r.phone or r.email_from) and r.expected_revenue > 0)
        with_activity = open_.filtered(lambda r: r.activity_state)
        overdue = open_.filtered(lambda r: r.activity_state == "overdue")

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
