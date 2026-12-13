{
    "name": "Jollibee Complaint Report",
    "version": "17.0.1.0.0",
    "summary": "Mẫu in PDF và dashboard cho phản ánh đơn hàng (Module báo cáo)",
    "category": "Sales/After-Sales",
    "license": "LGPL-3",
    "depends": ["jollibee_order_complaint", "sale_management"],
    "data": [
        "views/dashboard_views.xml",
        "report/complaint_report.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "jollibee_complaint_report/static/src/dashboard/dashboard.js",
            "jollibee_complaint_report/static/src/dashboard/dashboard.xml",
            "jollibee_complaint_report/static/src/dashboard/dashboard.scss",
        ],
    },
    "post_init_hook": "post_init_hook",
    "installable": True,
}
