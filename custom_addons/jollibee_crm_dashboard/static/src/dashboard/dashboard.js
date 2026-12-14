/** @odoo-module **/
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { loadBundle } from "@web/core/assets";
import { Component, onMounted, onWillStart, onWillUnmount, useRef, useState } from "@odoo/owl";

const PERIODS = [
    ["all", "Tất cả"],
    ["month", "Tháng này"],
    ["30d", "30 ngày gần đây"],
    ["quarter", "Quý này"],
    ["year", "Năm nay"],
    ["custom", "Tùy chọn"],
];
const COLORS = ["#714b67", "#017e84", "#e0a100", "#d9534f", "#5b8def", "#8a8a8a"];
const STATE_COLORS = ["#5b8def", "#2e9e5b", "#d9534f"];
const money = (v) => `${Number(v || 0).toLocaleString("vi-VN")} ₫`;

function fmt(d) {
    const p = (n) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function periodRange(period) {
    const now = new Date();
    const y = now.getFullYear();
    const m = now.getMonth();
    if (period === "month") {
        return [fmt(new Date(y, m, 1)), fmt(now)];
    }
    if (period === "30d") {
        return [fmt(new Date(y, m, now.getDate() - 29)), fmt(now)];
    }
    if (period === "quarter") {
        return [fmt(new Date(y, m - (m % 3), 1)), fmt(now)];
    }
    if (period === "year") {
        return [fmt(new Date(y, 0, 1)), fmt(now)];
    }
    return [false, false];
}

export class JdCrmDashboard extends Component {
    static template = "jollibee_crm_dashboard.Dashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.periods = PERIODS;
        this.state = useState({
            period: "all",
            dateFrom: "",
            dateTo: "",
            teamId: "",
            data: null,
            loading: true,
        });
        this.refs = {
            funnel: useRef("chartFunnel"),
            month: useRef("chartMonth"),
            team: useRef("chartTeam"),
            lost: useRef("chartLost"),
            source: useRef("chartSource"),
        };
        this.charts = {};
        onWillStart(async () => {
            await loadBundle("web.chartjs_lib");
            await this.load();
        });
        onMounted(() => this.drawCharts());
        onWillUnmount(() => this.destroyCharts());
    }

    isTeamSelected(id) {
        return String(id) === String(this.state.teamId);
    }

    get kpiCards() {
        const k = this.state.data.kpis;
        return [
            { key: "total", ids: k.total_ids, label: "Lead / cơ hội mới", value: k.total, sub: k.total_sub, goal: "Mục tiêu 1 – Tiếp nhận đúng nhu cầu" },
            { key: "conv", ids: k.closed_ids, label: "Tỷ lệ chốt thành công", value: `${k.conv_pct}%`, sub: k.conv_sub, goal: "Mục tiêu 1 – Tiếp nhận đúng nhu cầu" },
            { key: "complete", ids: k.complete_ids, label: "Cơ hội đủ thông tin", value: `${k.complete_pct}%`, sub: k.complete_sub, goal: "Mục tiêu 2 – Bàn giao đủ thông tin" },
            { key: "revenue", ids: k.won_ids, label: "Doanh thu đã chốt", value: money(k.won_revenue), sub: `Pipeline đang mở: ${money(k.pipeline_revenue)}`, goal: "Mục tiêu 3 – Theo dõi đến khi có kết quả" },
            { key: "follow", ids: k.follow_ids, label: "Cơ hội đang mở có hoạt động theo dõi", value: `${k.follow_pct}%`, sub: k.follow_sub, goal: "Mục tiêu 3 – Theo dõi đến khi có kết quả" },
        ];
    }

    openList(title, ids) {
        if (!ids || !ids.length) {
            this.notification.add("Không có bản ghi nào để hiển thị.", { type: "warning" });
            return;
        }
        this.action.doAction({
            type: "ir.actions.act_window",
            name: title,
            res_model: "crm.lead",
            views: [[false, "list"], [false, "form"]],
            domain: [["id", "in", ids]],
            context: { active_test: false },
        });
    }

    printPdf() {
        const ids = this.state.data.kpis.total_ids;
        if (!ids.length) {
            this.notification.add("Không có bản ghi nào để in.", { type: "warning" });
            return;
        }
        this.action.doAction({
            type: "ir.actions.report",
            report_type: "qweb-pdf",
            report_name: "jollibee_crm_dashboard.report_jd_lead",
            report_file: "jollibee_crm_dashboard.report_jd_lead",
            model: "crm.lead",
            context: { active_ids: ids, active_model: "crm.lead" },
        });
    }

    // click on a chart element -> resolver(datasetIndex, index) returns [title, ids]
    chartEvents(resolver) {
        return {
            onClick: (evt, elements) => {
                if (elements.length) {
                    const [title, ids] = resolver(elements[0].datasetIndex, elements[0].index);
                    this.openList(title, ids);
                }
            },
            onHover: (evt, elements) => {
                if (evt.native && evt.native.target) {
                    evt.native.target.style.cursor = elements.length ? "pointer" : "default";
                }
            },
        };
    }

    get filterArgs() {
        let [from, to] = periodRange(this.state.period);
        if (this.state.period === "custom") {
            from = this.state.dateFrom || false;
            to = this.state.dateTo || false;
        }
        return [from, to, this.state.teamId ? parseInt(this.state.teamId) : false];
    }

    async load() {
        this.state.loading = true;
        this.state.data = await this.orm.call("crm.lead", "get_dashboard_data", this.filterArgs);
        this.state.loading = false;
    }

    async onFilterChange() {
        await this.load();
        this.drawCharts();
    }

    onPeriodChange(ev) {
        this.state.period = ev.target.value;
        this.onFilterChange();
    }

    onTeamChange(ev) {
        this.state.teamId = ev.target.value;
        this.onFilterChange();
    }

    onDateChange(field, ev) {
        this.state[field] = ev.target.value;
        this.onFilterChange();
    }

    destroyCharts() {
        for (const c of Object.values(this.charts)) {
            c.destroy();
        }
        this.charts = {};
    }

    _make(key, config) {
        const canvas = this.refs[key].el;
        if (canvas) {
            this.charts[key] = new window.Chart(canvas, config);
        }
    }

    drawCharts() {
        const d = this.state.data;
        if (!d || !this.refs.funnel.el) {
            return;
        }
        this.destroyCharts();
        const common = { responsive: true, maintainAspectRatio: false };
        this._make("funnel", {
            type: "bar",
            data: {
                labels: d.funnel.map((r) => r.label),
                datasets: [{ label: "Số lượng", data: d.funnel.map((r) => r.value), backgroundColor: COLORS[0] }],
            },
            options: {
                ...common,
                ...this.chartEvents((di, i) => [`Giai đoạn: ${d.funnel[i].label}`, d.funnel[i].ids]),
                indexAxis: "y",
                plugins: { legend: { display: false } },
                scales: { x: { beginAtZero: true, ticks: { precision: 0 } } },
            },
        });
        this._make("month", {
            type: "bar",
            data: {
                labels: d.by_month.map((r) => r.label),
                datasets: [{ label: "Số lead", data: d.by_month.map((r) => r.value), backgroundColor: COLORS[1] }],
            },
            options: {
                ...common,
                ...this.chartEvents((di, i) => [`Tạo trong tháng ${d.by_month[i].label}`, d.by_month[i].ids]),
                plugins: { legend: { display: false } },
                scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
            },
        });
        this._make("team", {
            type: "bar",
            data: {
                labels: d.team_status.teams.map((t) => t.label),
                datasets: d.team_status.states.map((s, i) => ({
                    label: s.label,
                    data: d.team_status.teams.map((t) => t.counts[i]),
                    backgroundColor: STATE_COLORS[i],
                })),
            },
            options: {
                ...common,
                ...this.chartEvents((di, i) => [
                    `${d.team_status.teams[i].label} – ${d.team_status.states[di].label}`,
                    d.team_status.teams[i].ids[di],
                ]),
                plugins: { legend: { position: "bottom" } },
                scales: { x: { stacked: true }, y: { stacked: true, beginAtZero: true, ticks: { precision: 0 } } },
            },
        });
        this._make("lost", {
            type: "doughnut",
            data: {
                labels: d.lost_reasons.map((r) => r.label),
                datasets: [{ data: d.lost_reasons.map((r) => r.value), backgroundColor: COLORS }],
            },
            options: { ...common, ...this.chartEvents((di, i) => [`Lý do thất bại: ${d.lost_reasons[i].label}`, d.lost_reasons[i].ids]), plugins: { legend: { position: "bottom" } } },
        });
        this._make("source", {
            type: "doughnut",
            data: {
                labels: d.sources.map((r) => r.label),
                datasets: [{ data: d.sources.map((r) => r.value), backgroundColor: COLORS }],
            },
            options: { ...common, ...this.chartEvents((di, i) => [`Nguồn: ${d.sources[i].label}`, d.sources[i].ids]), plugins: { legend: { position: "bottom" } } },
        });
    }
}

registry.category("actions").add("jd_crm_dashboard", JdCrmDashboard);
