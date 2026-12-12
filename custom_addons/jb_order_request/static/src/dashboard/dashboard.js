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
const STATE_COLORS = ["#8a8a8a", "#5b8def", "#e0a100", "#2e9e5b", "#d9534f"];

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

export class JbRequestDashboard extends Component {
    static template = "jb_order_request.Dashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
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
            type: useRef("chartType"),
            month: useRef("chartMonth"),
            team: useRef("chartTeam"),
            hours: useRef("chartHours"),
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
            { key: "total", label: "Tổng yêu cầu / phản ánh", value: k.total, goal: "Mục tiêu 1 – Tiếp nhận đúng nhu cầu" },
            { key: "change", label: "Yêu cầu thay đổi đã có kết quả xác minh", value: `${k.change_result_pct}%`, sub: `trên ${k.change_total} yêu cầu thay đổi`, goal: "Mục tiêu 2 – Bàn giao đủ thông tin trước khi xác nhận" },
            { key: "hours", label: "Giờ xử lý trung bình", value: `${k.avg_hours} giờ`, goal: "Mục tiêu 3 – Theo dõi đến khi có kết quả" },
            { key: "notified", label: "Tỷ lệ đã thông báo khách", value: `${k.notified_pct}%`, goal: "Mục tiêu 3 – Theo dõi đến khi có kết quả" },
            { key: "open", label: "Đang tồn đọng (mới + đang xử lý)", value: k.open_count, goal: "Mục tiêu 3 – Theo dõi đến khi có kết quả" },
        ];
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
        this.state.data = await this.orm.call("jb.order.request", "get_dashboard_data", this.filterArgs);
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
        if (!d || !this.refs.type.el) {
            return;
        }
        this.destroyCharts();
        const common = { responsive: true, maintainAspectRatio: false };
        this._make("type", {
            type: "doughnut",
            data: {
                labels: d.by_type.map((r) => r.label),
                datasets: [{ data: d.by_type.map((r) => r.value), backgroundColor: COLORS }],
            },
            options: { ...common, plugins: { legend: { position: "bottom" } } },
        });
        this._make("month", {
            type: "bar",
            data: {
                labels: d.by_month.map((r) => r.label),
                datasets: [{ label: "Số yêu cầu", data: d.by_month.map((r) => r.value), backgroundColor: COLORS[0] }],
            },
            options: { ...common, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
        });
        this._make("team", {
            type: "bar",
            data: {
                labels: d.team_state.teams.map((t) => t.label),
                datasets: d.team_state.states.map((s, i) => ({
                    label: s.label,
                    data: d.team_state.teams.map((t) => t.counts[i]),
                    backgroundColor: STATE_COLORS[i],
                })),
            },
            options: {
                ...common,
                plugins: { legend: { position: "bottom" } },
                scales: { x: { stacked: true }, y: { stacked: true, beginAtZero: true, ticks: { precision: 0 } } },
            },
        });
        this._make("hours", {
            type: "bar",
            data: {
                labels: d.hours_by_user.map((r) => r.label),
                datasets: [{ label: "Giờ", data: d.hours_by_user.map((r) => r.value), backgroundColor: COLORS[1] }],
            },
            options: { ...common, indexAxis: "y", plugins: { legend: { display: false } }, scales: { x: { beginAtZero: true } } },
        });
    }
}

registry.category("actions").add("jb_request_dashboard", JbRequestDashboard);
