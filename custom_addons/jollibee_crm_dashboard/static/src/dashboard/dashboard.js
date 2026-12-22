/** @odoo-module **/
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { useSetupAction } from "@web/webclient/actions/action_hook";
import { loadBundle } from "@web/core/assets";
import { Component, onWillStart, onWillUnmount, useEffect, useRef, useState } from "@odoo/owl";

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
// Phản ánh: New, In progress, Resolved
const COMPLAINT_STATE_COLORS = ["#8a8a8a", "#5b8def", "#2e9e5b"];
const TABS = {
    crm: { label: "Lead / Cơ hội", model: "crm.lead", dateLabel: "Ngày tạo", report: "report_jd_lead" },
    complaint: { label: "Phản ánh đơn hàng", model: "jollibee.order.complaint", dateLabel: "Ngày tiếp nhận", report: "report_jd_complaint" },
};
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
        this.tabs = TABS;
        this.loadSeq = 0;
        this.state = useState({
            tab: "crm",
            period: "all",
            dateFrom: "",
            dateTo: "",
            teamId: "",
            data: null,
            loading: true,
            ...this.props.state, // tab và bộ lọc đã chọn trước khi drill-down
        });
        useSetupAction({
            getLocalState: () => {
                const { tab, period, dateFrom, dateTo, teamId } = this.state;
                return { tab, period, dateFrom, dateTo, teamId };
            },
        });
        this.refs = {
            funnel: useRef("chartFunnel"),
            month: useRef("chartMonth"),
            team: useRef("chartTeam"),
            lost: useRef("chartLost"),
            source: useRef("chartSource"),
            issue: useRef("chartIssue"),
            complaintMonth: useRef("chartComplaintMonth"),
            complaintTeam: useRef("chartComplaintTeam"),
            hours: useRef("chartHours"),
        };
        this.charts = {};
        onWillStart(async () => {
            await loadBundle("web.chartjs_lib");
            await this.load();
        });
        // vẽ lại sau khi DOM của tab đang chọn đã có canvas
        useEffect(() => this.drawCharts(), () => [this.state.data]);
        onWillUnmount(() => this.destroyCharts());
    }

    isTeamSelected(id) {
        return String(id) === String(this.state.teamId);
    }

    get kpiCards() {
        const k = this.state.data.kpis;
        const pctText = (v) => (v === null || v === undefined ? "–" : `${v}%`);
        const extra = "Bổ trợ – không thuộc P1–P6";
        if (this.state.tab === "complaint") {
            return [
                { key: "p2", ids: k.p2_ids, label: "Hồ sơ giải quyết đầy đủ thông tin", value: pctText(k.p2_pct), sub: k.p2_sub, goal: "P2 · mục tiêu 100%" },
                { key: "total", ids: k.total_ids, label: "Tổng phản ánh", value: k.total, goal: "Bổ trợ P2 – quy mô hồ sơ" },
                { key: "item", ids: k.item_ids, label: "Phản ánh xác định rõ món bị lỗi", value: `${k.item_pct}%`, sub: k.item_sub, goal: "Bổ trợ P2 – gắn phản ánh với đơn và món" },
                { key: "resolved", ids: k.resolved_ids, label: "Tỷ lệ đã giải quyết", value: `${k.resolved_pct}%`, sub: k.resolved_sub, goal: "Bổ trợ P2 – tiến độ xử lý" },
                { key: "hours", ids: k.hours_ids, label: "Giờ xử lý trung bình", value: `${k.avg_hours} giờ`, sub: k.hours_sub, goal: "Bổ trợ P2 – tốc độ xử lý" },
                { key: "open", ids: k.open_ids, label: "Đang tồn đọng (mới + đang xử lý)", value: k.open_count, goal: "Bổ trợ P2 – hồ sơ chưa xử lý xong" },
            ];
        }
        return [
            { key: "p6", ids: k.complete_ids, label: "Cơ hội đủ thông tin", value: `${k.complete_pct}%`, sub: k.complete_sub, goal: "P6 · mục tiêu 100%" },
            { key: "p5a", ids: k.follow_ids, label: "Cơ hội đang mở có hoạt động theo dõi", value: `${k.follow_pct}%`, sub: k.follow_sub, goal: "P5 (1) · mục tiêu ≥ 80%" },
            { key: "p5b", ids: k.p5b_ids, label: "Cơ hội Lost có quản lý theo dõi", value: pctText(k.p5b_pct), sub: k.p5b_sub, goal: "P5 (2) · mục tiêu 100%" },
            { key: "p4", ids: k.p4_ids, label: "Lost đủ 7 ngày có lịch liên hệ lại", value: pctText(k.p4_pct), sub: k.p4_sub, goal: "P4 · mục tiêu 100%" },
            { key: "p1", ids: k.p1_ids, model: "sale.order", label: "Đơn bán liên kết đúng khách và cơ hội", value: pctText(k.p1_pct), sub: k.p1_sub, goal: "P1 · mục tiêu 100%" },
            { key: "total", ids: k.total_ids, label: "Lead / cơ hội mới", value: k.total, sub: k.total_sub, goal: extra },
            { key: "conv", ids: k.closed_ids, label: "Tỷ lệ chốt thành công", value: `${k.conv_pct}%`, sub: k.conv_sub, goal: extra },
            { key: "revenue", ids: k.won_ids, label: "Doanh thu đã chốt", value: money(k.won_revenue), sub: `Pipeline đang mở: ${money(k.pipeline_revenue)}`, goal: extra },
        ];
    }

    openList(title, ids, model) {
        if (!ids || !ids.length) {
            this.notification.add("Không có bản ghi nào để hiển thị.", { type: "warning" });
            return;
        }
        this.action.doAction({
            type: "ir.actions.act_window",
            name: title,
            res_model: model || TABS[this.state.tab].model,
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
        const { model, report } = TABS[this.state.tab];
        const name = `jollibee_crm_dashboard.${report}`;
        this.action.doAction({
            type: "ir.actions.report",
            report_type: "qweb-pdf",
            report_name: name,
            report_file: name,
            model,
            context: { active_ids: ids, active_model: model },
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

    async load(tab = this.state.tab) {
        const seq = ++this.loadSeq;
        this.state.loading = true;
        const data = await this.orm.call(TABS[tab].model, "get_dashboard_data", this.filterArgs);
        if (seq !== this.loadSeq) {
            return; // đã có yêu cầu mới hơn
        }
        // đổi tab và số liệu cùng lúc để giao diện không đọc nhầm số liệu tab cũ
        this.destroyCharts();
        Object.assign(this.state, { tab, data, loading: false });
    }

    onTabChange(tab) {
        this.load(tab);
    }

    onPeriodChange(ev) {
        this.state.period = ev.target.value;
        this.load();
    }

    onTeamChange(ev) {
        this.state.teamId = ev.target.value;
        this.load();
    }

    onDateChange(field, ev) {
        this.state[field] = ev.target.value;
        this.load();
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
        if (!d) {
            return;
        }
        this.destroyCharts();
        const common = { responsive: true, maintainAspectRatio: false };
        if (this.state.tab === "complaint") {
            this.drawComplaintCharts(d, common);
        } else {
            this.drawCrmCharts(d, common);
        }
    }

    drawCrmCharts(d, common) {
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

    drawComplaintCharts(d, common) {
        const count = { beginAtZero: true, ticks: { precision: 0 } };
        this._make("issue", {
            type: "doughnut",
            data: {
                labels: d.by_issue.map((r) => r.label),
                datasets: [{ data: d.by_issue.map((r) => r.value), backgroundColor: COLORS }],
            },
            options: { ...common, ...this.chartEvents((di, i) => [`Loại lỗi: ${d.by_issue[i].label}`, d.by_issue[i].ids]), plugins: { legend: { position: "bottom" } } },
        });
        this._make("complaintMonth", {
            type: "bar",
            data: {
                labels: d.by_month.map((r) => r.label),
                datasets: [{ label: "Số phản ánh", data: d.by_month.map((r) => r.value), backgroundColor: COLORS[0] }],
            },
            options: {
                ...common,
                ...this.chartEvents((di, i) => [`Tiếp nhận trong tháng ${d.by_month[i].label}`, d.by_month[i].ids]),
                plugins: { legend: { display: false } },
                scales: { y: count },
            },
        });
        this._make("complaintTeam", {
            type: "bar",
            data: {
                labels: d.team_state.teams.map((t) => t.label),
                datasets: d.team_state.states.map((s, i) => ({
                    label: s.label,
                    data: d.team_state.teams.map((t) => t.counts[i]),
                    backgroundColor: COMPLAINT_STATE_COLORS[i],
                })),
            },
            options: {
                ...common,
                ...this.chartEvents((di, i) => [
                    `${d.team_state.teams[i].label} – ${d.team_state.states[di].label}`,
                    d.team_state.teams[i].ids[di],
                ]),
                plugins: { legend: { position: "bottom" } },
                scales: { x: { stacked: true }, y: { stacked: true, ...count } },
            },
        });
        this._make("hours", {
            type: "bar",
            data: {
                labels: d.hours_by_user.map((r) => r.label),
                datasets: [{ label: "Giờ", data: d.hours_by_user.map((r) => r.value), backgroundColor: COLORS[1] }],
            },
            options: {
                ...common,
                ...this.chartEvents((di, i) => [`Đã giải quyết bởi ${d.hours_by_user[i].label}`, d.hours_by_user[i].ids]),
                indexAxis: "y",
                plugins: { legend: { display: false } },
                scales: { x: { beginAtZero: true } },
            },
        });
    }
}

registry.category("actions").add("jd_crm_dashboard", JdCrmDashboard);
