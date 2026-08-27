# -*- coding: utf-8 -*-
from psycopg2 import IntegrityError

from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase

from .common import GsmsTestMixin


class TestGiaiDoan3GradeConduct(TransactionCase, GsmsTestMixin):
    """gsms.grade/gsms.conduct/gsms.report.card — docs/giai-doan-3-diem-
    hoc-ba.md mục 1."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 G3', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.term1, cls.term2 = cls.year.term_ids
        cls.klass = cls.env['gsms.class'].create({
            'name': 'Khai Tâm G3', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.subject = cls.env['gsms.subject'].create({
            'name': 'Kinh Thánh G3', 'level_id': cls.level.id,
        })
        cls.student = cls.env['gsms.student'].create({
            'name': 'Học sinh G3', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student.id, 'class_id': cls.klass.id,
        })

    def test_grade_unique_per_student_class_subject_term(self):
        self.env['gsms.grade'].create({
            'student_id': self.student.id, 'class_id': self.klass.id,
            'subject_id': self.subject.id, 'term_id': self.term1.id,
            'score': 8.0,
        })
        with self.assertRaises(IntegrityError):
            with self.cr.savepoint():
                self.env['gsms.grade'].create({
                    'student_id': self.student.id, 'class_id': self.klass.id,
                    'subject_id': self.subject.id, 'term_id': self.term1.id,
                    'score': 9.0,
                })

    def test_conduct_unique_per_student_class_term(self):
        self.env['gsms.conduct'].create({
            'student_id': self.student.id, 'class_id': self.klass.id,
            'term_id': self.term1.id, 'state': 'good',
        })
        with self.assertRaises(IntegrityError):
            with self.cr.savepoint():
                self.env['gsms.conduct'].create({
                    'student_id': self.student.id, 'class_id': self.klass.id,
                    'term_id': self.term1.id, 'state': 'weak',
                })

    def test_report_card_aggregates_grades_and_conduct_across_terms(self):
        self.env['gsms.grade'].create({
            'student_id': self.student.id, 'class_id': self.klass.id,
            'subject_id': self.subject.id, 'term_id': self.term1.id,
            'score': 8.0,
        })
        self.env['gsms.grade'].create({
            'student_id': self.student.id, 'class_id': self.klass.id,
            'subject_id': self.subject.id, 'term_id': self.term2.id,
            'score': 6.0,
        })
        self.env['gsms.conduct'].create({
            'student_id': self.student.id, 'class_id': self.klass.id,
            'term_id': self.term1.id, 'state': 'good',
        })
        card = self.env['gsms.report.card'].create({
            'student_id': self.student.id, 'class_id': self.klass.id,
            'academic_year_id': self.year.id,
        })
        self.assertEqual(len(card.grade_ids), 2)
        self.assertEqual(len(card.conduct_ids), 1)
        self.assertEqual(card.average_score, 7.0)

    def test_report_card_unique_per_student_academic_year(self):
        self.env['gsms.report.card'].create({
            'student_id': self.student.id, 'class_id': self.klass.id,
            'academic_year_id': self.year.id,
        })
        with self.assertRaises(IntegrityError):
            with self.cr.savepoint():
                self.env['gsms.report.card'].create({
                    'student_id': self.student.id, 'class_id': self.klass.id,
                    'academic_year_id': self.year.id,
                })

    def test_get_or_create_is_idempotent(self):
        ReportCard = self.env['gsms.report.card']
        card1 = ReportCard.get_or_create(self.student.id, self.klass.id, self.year.id)
        card2 = ReportCard.get_or_create(self.student.id, self.klass.id, self.year.id)
        self.assertEqual(card1, card2)
        self.assertEqual(ReportCard.search_count([
            ('student_id', '=', self.student.id), ('academic_year_id', '=', self.year.id),
        ]), 1)


class TestGiaiDoan3ReportCardStateMachine(TransactionCase, GsmsTestMixin):
    """State machine draft -> submitted -> approved/rejected + permission
    report_card.approve — docs/giai-doan-3-diem-hoc-ba.md mục 2/4."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 G3 SM', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.klass = cls.env['gsms.class'].create({
            'name': 'Khai Tâm G3 SM', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.student = cls.env['gsms.student'].create({
            'name': 'Học sinh G3 SM', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student.id, 'class_id': cls.klass.id,
        })
        cls.card = cls.env['gsms.report.card'].create({
            'student_id': cls.student.id, 'class_id': cls.klass.id,
            'academic_year_id': cls.year.id,
        })

        group_teacher = cls.env.ref('gsms_core.group_teacher')
        group_cha_xu = cls.env.ref('gsms_core.group_cha_xu')
        cls.teacher_profile = cls.env['gsms.teacher'].create({
            'name': 'Cô Trang G3 SM', 'company_id': cls.company.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_g3', 'login': 'teacher_g3',
            'group_ids': [(6, 0, [group_teacher.id])],
            'teacher_id': cls.teacher_profile.id,
        })
        cls.teacher_profile.user_id = cls.teacher_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.klass.id, 'teacher_id': cls.teacher_profile.id,
            'role': 'homeroom',
        })
        cls.cha_xu_user = cls.env['res.users'].create({
            'name': 'cha_xu_g3', 'login': 'cha_xu_g3',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id, group_cha_xu.id])],
            'company_id': cls.company.id,
            'company_ids': [(6, 0, [cls.company.id])],
        })

    def test_submit_schedules_activity_for_approvers(self):
        self.card.action_submit()
        self.assertEqual(self.card.state, 'submitted')
        activity = self.card.activity_ids.filtered(lambda a: a.user_id == self.cha_xu_user)
        self.assertTrue(activity)

    def test_submit_from_submitted_raises(self):
        self.card.action_submit()
        with self.assertRaises(UserError):
            self.card.action_submit()

    def test_approve_requires_approver_group(self):
        self.card.action_submit()
        with self.assertRaises(AccessError):
            self.card.with_user(self.teacher_user).action_approve()

    def test_approve_by_cha_xu_succeeds(self):
        self.card.action_submit()
        self.card.with_user(self.cha_xu_user).action_approve()
        self.assertEqual(self.card.state, 'approved')

    def test_reject_requires_approver_group(self):
        self.card.action_submit()
        with self.assertRaises(AccessError):
            self.card.with_user(self.teacher_user).action_reject()

    def test_reject_by_cha_xu_returns_to_rejected_and_allows_resubmit(self):
        self.card.action_submit()
        self.card.with_user(self.cha_xu_user).action_reject()
        self.assertEqual(self.card.state, 'rejected')
        self.card.action_submit()
        self.assertEqual(self.card.state, 'submitted')

    def test_approved_report_card_locks_protected_fields(self):
        self.card.action_submit()
        self.card.with_user(self.cha_xu_user).action_approve()
        with self.assertRaises(UserError):
            self.card.write({'conclusion': 'promoted'})

    def test_direct_state_write_bypassing_action_is_blocked(self):
        # cha_xu có đủ quyền ir.model.access.csv/ir.rule để write() thẳng
        # (không như teacher bị chặn bởi ir.rule/ACL trước) — vẫn phải bị
        # chặn ở đây vì _check_is_approver() chỉ nằm trong action_approve,
        # không phải trong write(); nếu thiếu guard này thì bất kỳ ai có
        # quyền write model (kể cả teacher, do ACL cho phép 1,1,1,0) đều
        # có thể tự duyệt học bạ bằng cách ghi thẳng field state.
        self.card.action_submit()
        with self.assertRaises(UserError):
            self.card.with_user(self.cha_xu_user).write({'state': 'approved'})
        self.assertEqual(self.card.state, 'submitted')
        with self.assertRaises(UserError):
            self.card.with_user(self.teacher_user).write({'state': 'approved'})
        self.assertEqual(self.card.state, 'submitted')


class TestGiaiDoan3Rbac(TransactionCase, GsmsTestMixin):
    """ir.rule cho gsms.grade/gsms.conduct/gsms.report.card — teacher chỉ
    thấy lớp được giao, student/parent chỉ thấy dữ liệu của mình/con em."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 G3 RBAC', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.term = cls.year.term_ids[0]
        cls.subject = cls.env['gsms.subject'].create({
            'name': 'Kinh Thánh G3 RBAC', 'level_id': cls.level.id,
        })
        cls.class_a = cls.env['gsms.class'].create({
            'name': 'Khai Tâm RBAC G3 A', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.class_b = cls.env['gsms.class'].create({
            'name': 'Khai Tâm RBAC G3 B', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })

        group_teacher = cls.env.ref('gsms_core.group_teacher')
        group_student = cls.env.ref('gsms_core.group_student')
        group_parent = cls.env.ref('gsms_core.group_parent')

        cls.teacher_profile = cls.env['gsms.teacher'].create({
            'name': 'Cô Trang G3', 'company_id': cls.company.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_g3_rbac', 'login': 'teacher_g3_rbac',
            'group_ids': [(6, 0, [group_teacher.id])],
            'teacher_id': cls.teacher_profile.id,
        })
        cls.teacher_profile.user_id = cls.teacher_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.class_a.id, 'teacher_id': cls.teacher_profile.id,
            'role': 'homeroom',
        })

        cls.student_a = cls.env['gsms.student'].create({
            'name': 'Học sinh RBAC G3 A', 'company_id': cls.company.id,
        })
        cls.student_b = cls.env['gsms.student'].create({
            'name': 'Học sinh RBAC G3 B', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_a.id, 'class_id': cls.class_a.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_b.id, 'class_id': cls.class_b.id,
        })
        cls.student_user = cls.env['res.users'].create({
            'name': 'student_g3_rbac', 'login': 'student_g3_rbac',
            'group_ids': [(6, 0, [group_student.id])],
            'student_id': cls.student_a.id,
        })
        cls.parent_partner = cls.env['res.partner'].create({
            'name': 'Bố của RBAC G3 A', 'type': 'parent',
            'relationship': 'father', 'is_emergency_contact': True,
        })
        cls.student_a.guardian_ids = [(4, cls.parent_partner.id)]
        cls.parent_user = cls.env['res.users'].create({
            'name': 'parent_g3_rbac', 'login': 'parent_g3_rbac',
            'group_ids': [(6, 0, [group_parent.id])],
            'partner_id': cls.parent_partner.id,
        })

        cls.grade_a = cls.env['gsms.grade'].create({
            'student_id': cls.student_a.id, 'class_id': cls.class_a.id,
            'subject_id': cls.subject.id, 'term_id': cls.term.id, 'score': 8.0,
        })
        cls.grade_b = cls.env['gsms.grade'].create({
            'student_id': cls.student_b.id, 'class_id': cls.class_b.id,
            'subject_id': cls.subject.id, 'term_id': cls.term.id, 'score': 7.0,
        })
        cls.conduct_a = cls.env['gsms.conduct'].create({
            'student_id': cls.student_a.id, 'class_id': cls.class_a.id,
            'term_id': cls.term.id, 'state': 'good',
        })
        cls.conduct_b = cls.env['gsms.conduct'].create({
            'student_id': cls.student_b.id, 'class_id': cls.class_b.id,
            'term_id': cls.term.id, 'state': 'good',
        })
        cls.card_a = cls.env['gsms.report.card'].create({
            'student_id': cls.student_a.id, 'class_id': cls.class_a.id,
            'academic_year_id': cls.year.id,
        })
        cls.card_b = cls.env['gsms.report.card'].create({
            'student_id': cls.student_b.id, 'class_id': cls.class_b.id,
            'academic_year_id': cls.year.id,
        })

    def test_teacher_sees_and_writes_only_assigned_class_grade(self):
        found = self.env['gsms.grade'].with_user(self.teacher_user).search([
            ('id', 'in', (self.grade_a | self.grade_b).ids),
        ])
        self.assertEqual(found, self.grade_a)
        with self.assertRaises(AccessError):
            self.grade_b.with_user(self.teacher_user).write({'score': 5.0})

    def test_teacher_sees_and_writes_only_assigned_class_conduct(self):
        found = self.env['gsms.conduct'].with_user(self.teacher_user).search([
            ('id', 'in', (self.conduct_a | self.conduct_b).ids),
        ])
        self.assertEqual(found, self.conduct_a)
        with self.assertRaises(AccessError):
            self.conduct_b.with_user(self.teacher_user).write({'state': 'weak'})

    def test_teacher_sees_only_assigned_class_report_card(self):
        found = self.env['gsms.report.card'].with_user(self.teacher_user).search([
            ('id', 'in', (self.card_a | self.card_b).ids),
        ])
        self.assertEqual(found, self.card_a)

    def test_student_sees_only_own_grade_conduct_report_card(self):
        found_grade = self.env['gsms.grade'].with_user(self.student_user).search([
            ('id', 'in', (self.grade_a | self.grade_b).ids),
        ])
        self.assertEqual(found_grade, self.grade_a)
        found_conduct = self.env['gsms.conduct'].with_user(self.student_user).search([
            ('id', 'in', (self.conduct_a | self.conduct_b).ids),
        ])
        self.assertEqual(found_conduct, self.conduct_a)
        found_card = self.env['gsms.report.card'].with_user(self.student_user).search([
            ('id', 'in', (self.card_a | self.card_b).ids),
        ])
        self.assertEqual(found_card, self.card_a)

    def test_parent_sees_only_child_grade_conduct_report_card(self):
        found_grade = self.env['gsms.grade'].with_user(self.parent_user).search([
            ('id', 'in', (self.grade_a | self.grade_b).ids),
        ])
        self.assertEqual(found_grade, self.grade_a)
        found_card = self.env['gsms.report.card'].with_user(self.parent_user).search([
            ('id', 'in', (self.card_a | self.card_b).ids),
        ])
        self.assertEqual(found_card, self.card_a)
