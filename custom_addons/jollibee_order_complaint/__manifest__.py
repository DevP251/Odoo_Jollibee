{
    "name": "Jollibee Order Complaints",
    "version": "17.0.1.3.0",
    "summary": "Track customer complaints against exact sales orders and items",
    "category": "Sales/After-Sales",
    "license": "LGPL-3",
    "depends": ["sale_management", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "views/order_complaint_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "jollibee_order_complaint/static/src/css/order_complaint_kanban.css",
        ],
    },
    "application": True,
    "installable": True,
}
