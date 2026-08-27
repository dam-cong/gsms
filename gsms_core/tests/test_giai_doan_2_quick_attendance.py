# -*- coding: utf-8 -*-
from datetime import date, timedelta

from odoo.exceptions import UserError
from odoo.tests import TransactionCase

from odoo.addons.gsms_core.models.gsms_session import WEEKDAY_CODE_BY_INDEX

from odoo.addons.gsms_core.tests.common import GsmsTestMixin


class TestGiaiDoan2QuickAttendance(TransactionCase, GsmsTestMixin):
    """gsms.session.instance.get_or_create_for_class_today() — luồng
    "+" Quick attendance, docs/giai-doan-2-auth-portal-diem-danh.md
    mục 9."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = date.today()
        cls.today_weekday = WEEKDAY_CODE_BY_INDEX[cls.today.weekday()]
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': 'Quick Attendance Year', 'company_id': cls.company.id,
            'date_start': '2020-01-01', 'date_end': '2030-12-31',
        })
        cls.term = cls.year.term_ids[0]
        cls.term.write({'date_start': '2020-01-01', 'date_end': '2030-12-31'})
        cls.klass = cls.env['gsms.class'].create({
            'name': 'Khai Tâm Quick', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.student_enrolled = cls.env['gsms.student'].create({
            'name': 'Học sinh Quick A', 'company_id': cls.company.id,
        })
        cls.student_not_enrolled = cls.env['gsms.student'].create({
            'name': 'Học sinh Quick B', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_enrolled.id, 'class_id': cls.klass.id,
        })

    def test_creates_adhoc_session_when_none_matches(self):
        self.assertFalse(
            self.env['gsms.session'].search([('class_id', '=', self.klass.id)]),
        )
        instance = self.env['gsms.session.instance'].get_or_create_for_class_today(
            self.klass.id, name='Điểm danh nhanh',
        )
        self.assertEqual(instance.date, self.today)
        self.assertEqual(instance.name, 'Điểm danh nhanh')
        self.assertEqual(instance.session_id.class_id, self.klass)
        self.assertEqual(instance.session_id.weekday, self.today_weekday)
        self.assertEqual(instance.attendance_ids.student_id, self.student_enrolled)

    def test_reuses_existing_session_if_weekday_matches(self):
        session = self.env['gsms.session'].create({
            'class_id': self.klass.id, 'term_id': self.term.id,
            'weekday': self.today_weekday,
            'date_start': self.today - timedelta(days=7),
            'time_start': 8.0, 'time_end': 9.5,
        })
        instance = self.env['gsms.session.instance'].get_or_create_for_class_today(
            self.klass.id,
        )
        self.assertEqual(instance.session_id, session)
        self.assertEqual(
            self.env['gsms.session'].search_count([('class_id', '=', self.klass.id)]), 1,
        )

    def test_reopens_existing_instance_instead_of_duplicating(self):
        Instance = self.env['gsms.session.instance']
        first = Instance.get_or_create_for_class_today(self.klass.id, name='Lần 1')
        second = Instance.get_or_create_for_class_today(self.klass.id, name='Lần 2')
        self.assertEqual(first.id, second.id)
        self.assertEqual(second.name, 'Lần 1')
        self.assertEqual(
            Instance.search_count([('session_id', '=', first.session_id.id)]), 1,
        )

    def test_raises_when_class_has_no_term(self):
        year_no_term = self.env['gsms.academic.year'].create({
            'name': 'No Term Year', 'company_id': self.company.id,
            'date_start': '2040-01-01', 'date_end': '2040-12-31',
        })
        year_no_term.term_ids.unlink()
        klass_no_term = self.env['gsms.class'].create({
            'name': 'Khai Tâm No Term', 'company_id': self.company.id,
            'level_id': self.level.id, 'academic_year_id': year_no_term.id,
        })
        with self.assertRaises(UserError):
            self.env['gsms.session.instance'].get_or_create_for_class_today(klass_no_term.id)
