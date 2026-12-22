{
    "name": "Jollibee CRM Dashboard",
    "version": "17.0.1.2.0",
    "summary": "Dashboard báo cáo Lead / Cơ hội, Phản ánh đơn hàng và mẫu in PDF (Module báo cáo)",
    "category": "Sales/CRM",
    "license": "LGPL-3",
    "depends": ["crm", "sale_crm", "sale_management", "jollibee_order_complaint"],
    "data": [
        "views/dashboard_views.xml",
        "report/crm_lead_report.xml",
        "report/complaint_report.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "jollibee_crm_dashboard/static/src/dashboard/dashboard.js",
            "jollibee_crm_dashboard/static/src/dashboard/dashboard.xml",
            "jollibee_crm_dashboard/static/src/dashboard/dashboard.scss",
        ],
    },
    "installable": True,
}
