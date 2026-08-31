# -*- coding: utf-8 -*-
{
    'name': 'Galilee GSMS eLearning',
    'version': '19.0.1.0.0',
    'category': 'Education',
    'summary': 'Online courses per subject with quiz scoring and class/parish leaderboard',
    'description': """
Galilee GSMS eLearning
=======================
Reuses Odoo's website_slides (courses/lessons/quiz) and gamification
(karma ledger) engines for catechism subjects. Teacher authors courses
in the Portal; School Admin/Parish Priest approve before Students see
them. See docs/giai-doan-11-elearning-gamification.md.

Child-safety hardening: website_profile's public routes are all
disabled (this module never uses public profile pages), and users can
no longer self-publish their profile.
""",
    'author': 'Galilee',
    'depends': ['gsms_core', 'gsms_portal', 'website_slides'],
    'data': [
        'security/ir.model.access.csv',
        'security/ir_rule.xml',
        'views/slide_channel_views.xml',
        'views/gsms_elearning_templates.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
