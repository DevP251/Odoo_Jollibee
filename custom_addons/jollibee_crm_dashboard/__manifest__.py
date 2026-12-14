{
    "name": "Jollibee CRM Dashboard",
    "version": "17.0.1.0.0",
    "summary": "Dashboard báo cáo Lead / Cơ hội và mẫu in PDF (Module báo cáo)",
    "category": "Sales/CRM",
    "license": "LGPL-3",
    "depends": ["crm"],
    "data": [
        "views/dashboard_views.xml",
        "report/crm_lead_report.xml",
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
