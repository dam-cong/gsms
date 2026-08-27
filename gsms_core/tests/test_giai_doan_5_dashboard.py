# -*- coding: utf-8 -*-
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase

from .common import GsmsTestMixin


class TestGiaiDoan5IsPresent(TransactionCase, GsmsTestMixin):
    """is_present field on gsms.attendance — docs/giai-doan-5-bao-cao-dashboard.md
    mục 3.1."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 G5 IP', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.term = cls.year.term_ids[0]
        cls.klass = cls.env['gsms.class'].create({
            'name': 'Khai Tâm G5 IP', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.student = cls.env['gsms.student'].create({
            'name': 'HS G5 IP', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student.id, 'class_id': cls.klass.id,
        })
        cls.session = cls.env['gsms.session'].create({
            'class_id': cls.klass.id, 'term_id': cls.term.id,
            'weekday': 'sun', 'date_start': '2026-09-01',
            'time_start': 9.0, 'time_end': 10.0,
        })
        cls.instance = cls.env['gsms.session.instance'].create({
            'session_id': cls.session.id, 'date': '2026-09-06',
        })

    def _create_attendance(self, state):
        return self.env['gsms.attendance'].create({
            'session_instance_id': self.instance.id,
            'student_id': self.student.id,
            'state': state,
        })

    def test_is_present_present(self):
        att = self._create_attendance('present')
        self.assertEqual(att.is_present, 1)

    def test_is_present_absent(self):
        att = self._create_attendance('absent')
        self.assertEqual(att.is_present, 0)

    def test_is_present_late(self):
        att = self._create_attendance('late')
        self.assertEqual(att.is_present, 0)

    def test_is_present_excused(self):
        att = self._create_attendance('excused')
        self.assertEqual(att.is_present, 0)

    def test_is_present_early_leave(self):
        att = self._create_attendance('early_leave')
        self.assertEqual(att.is_present, 0)


class TestGiaiDoan5AcademicRank(TransactionCase, GsmsTestMixin):
    """academic_rank on gsms.report.card — docs/giai-doan-5-bao-cao-dashboard.md
    mục 3.2."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 G5 AR', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.term = cls.year.term_ids[0]
        cls.klass = cls.env['gsms.class'].create({
            'name': 'Khai Tâm G5 AR', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.subject = cls.env['gsms.subject'].create({
            'name': 'Kinh Thánh G5 AR', 'level_id': cls.level.id,
        })
        cls.student = cls.env['gsms.student'].create({
            'name': 'HS G5 AR', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student.id, 'class_id': cls.klass.id,
        })

    def _make_card_with_score(self, score):
        self.env['gsms.grade'].create({
            'student_id': self.student.id, 'class_id': self.klass.id,
            'subject_id': self.subject.id, 'term_id': self.term.id,
            'score': score,
        })
        return self.env['gsms.report.card'].create({
            'student_id': self.student.id, 'class_id': self.klass.id,
            'academic_year_id': self.year.id,
        })

    def test_rank_excellent_at_default_threshold(self):
        card = self._make_card_with_score(8.0)
        self.assertEqual(card.academic_rank, 'excellent')

    def test_rank_good_at_default_threshold(self):
        card = self._make_card_with_score(6.5)
        self.assertEqual(card.academic_rank, 'good')

    def test_rank_average_at_default_threshold(self):
        card = self._make_card_with_score(5.0)
        self.assertEqual(card.academic_rank, 'average')

    def test_rank_weak_below_average_threshold(self):
        card = self._make_card_with_score(4.0)
        self.assertEqual(card.academic_rank, 'weak')

    def test_rank_changes_when_company_thresholds_change(self):
        card = self._make_card_with_score(7.5)
        self.assertEqual(card.academic_rank, 'good')
        self.company.write({'gsms_rank_excellent_min': 7.0})
        card._recompute_academic_rank()
        card.invalidate_recordset(['academic_rank'])
        self.assertEqual(card.academic_rank, 'excellent')

    def test_constraint_blocks_wrong_threshold_order(self):
        with self.assertRaises(ValidationError):
            self.company.write({
                'gsms_rank_excellent_min': 5.0,
                'gsms_rank_good_min': 8.0,
            })

    def test_recompute_at_submit(self):
        card = self._make_card_with_score(8.0)
        self.assertEqual(card.academic_rank, 'excellent')
        self.company.write({'gsms_rank_excellent_min': 9.0})
        card.invalidate_recordset(['academic_rank'])
        card.action_submit()
        card.invalidate_recordset(['academic_rank'])
        self.assertEqual(card.academic_rank, 'good')

    def test_action_recompute_rank_manual(self):
        card = self._make_card_with_score(8.0)
        self.assertEqual(card.academic_rank, 'excellent')
        self.company.write({'gsms_rank_excellent_min': 9.0})
        card.action_recompute_rank()
        card.invalidate_recordset(['academic_rank'])
        self.assertEqual(card.academic_rank, 'good')

    def test_no_rank_without_grades(self):
        card = self.env['gsms.report.card'].create({
            'student_id': self.student.id, 'class_id': self.klass.id,
            'academic_year_id': self.year.id,
        })
        self.assertFalse(card.academic_rank)
