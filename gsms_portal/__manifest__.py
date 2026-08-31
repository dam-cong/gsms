{
    'name': 'Galilee GSMS Portal API',
    'version': '19.0.1.1.0',
    'category': 'Education',
    'summary': 'Website UI for the GSMS Teacher Portal (attendance, grades, report cards)',
    'description': """
Galilee GSMS Portal
====================
Website controller (session web chuẩn Odoo 19, auth='user') + QWeb
template cho Giáo lý viên: danh sách lớp, lịch buổi, điểm danh
tap-to-save, nhập điểm/hạnh kiểm và nộp học bạ. Phụ thuộc gsms_core cho
data model/security.
""",
    'author': 'Galilee',
    'depends': ['gsms_core', 'website', 'bus', 'mail'],
    'data': [
        'views/gsms_website_templates.xml',
        'views/gsms_login_templates.xml',
        'views/gsms_student_portal_templates.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js',
            'gsms_portal/static/src/scss/gsms_theme.scss',
            'gsms_portal/static/src/js/gsms_dashboard.js',
            'gsms_portal/static/src/js/gsms_attendance.js',
            'gsms_portal/static/src/js/gsms_grade.js',
            'gsms_portal/static/src/js/gsms_conduct.js',
            'gsms_portal/static/src/js/gsms_report_card.js',
            'gsms_portal/static/src/js/gsms_quick_attendance.js',
            'gsms_portal/static/src/js/gsms_notification.js',
            'gsms_portal/static/src/js/gsms_chat.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
    'post_init_hook': 'post_init_fix_translations',
}
