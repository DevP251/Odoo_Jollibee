{
    'name': 'Jollibee - Yêu cầu & phản ánh gắn đơn hàng',
    'version': '17.0.1.0.0',
    'category': 'Sales/CRM',
    'summary': 'Theo dõi yêu cầu thay đổi và phản ánh của khách gắn với đơn hàng online',
    'description': """
Nhóm 11 - Đồ án CRM (Jollibee, đơn hàng online).
Mỗi yêu cầu/phản ánh gắn với khách hàng, đơn bán và cơ hội, có người phụ trách,
kết quả xử lý và trạng thái đã thông báo cho khách hay chưa.
Kèm mẫu in PDF và các báo cáo KPI.
    """,
    'author': 'Nhóm 11',
    'depends': ['crm', 'sale_crm', 'mail', 'base_automation'],
    'data': [
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'views/jb_order_request_views.xml',
        'views/jb_report_views.xml',
        'views/jb_dashboard_views.xml',
        'views/sale_crm_views.xml',
        'views/menus.xml',
        'report/jb_order_request_report.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'jb_order_request/static/src/dashboard/dashboard.js',
            'jb_order_request/static/src/dashboard/dashboard.xml',
            'jb_order_request/static/src/dashboard/dashboard.scss',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
