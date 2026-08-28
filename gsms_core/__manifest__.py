{
    'name': 'Galilee GSMS Core',
    'version': '19.0.4.0.0',
    'category': 'Education',
    'summary': 'Catechism School Management System for parishes',
    'description': """
Galilee GSMS
============
Multi-tenant catechism school management for parishes, built on Odoo 19 Community.
Initial scaffold of the GSMS core addon.
""",
    'author': 'Galilee',
    'depends': ['base', 'base_import', 'mail', 'bus', 'board', 'web'],
    'data': [
        'security/gsms_groups.xml',
        'security/ir.model.access.csv',
        'security/ir_rule.xml',
        'data/gsms_level_data.xml',
        'data/gsms_sequence_data.xml',
        'data/gsms_website_config_data.xml',
        'views/res_company_views.xml',
        'views/res_config_settings_views.xml',
        'views/gsms_level_views.xml',
        'views/gsms_academic_year_views.xml',
        'views/gsms_subject_views.xml',
        'views/gsms_teacher_views.xml',
        'views/gsms_class_views.xml',
        'views/gsms_student_views.xml',
        'views/gsms_enrollment_views.xml',
        'views/gsms_session_views.xml',
        'views/gsms_session_instance_views.xml',
        'views/gsms_attendance_views.xml',
        'views/gsms_grade_views.xml',
        'views/gsms_conduct_views.xml',
        'views/gsms_report_card_views.xml',
        'views/gsms_notification_views.xml',
        'views/gsms_feedback_views.xml',
        'views/gsms_menu_views.xml',
        'views/gsms_website_config_views.xml',
        'views/gsms_dashboard_views.xml',
        'views/gsms_res_partner_views.xml',
        'report/gsms_report_card_report.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
    'post_init_hook': 'post_init_fix_translations',
    'assets': {
        'web.assets_backend': [
            'gsms_core/static/src/components/admin_dashboard/**',
        ],
    },
}
