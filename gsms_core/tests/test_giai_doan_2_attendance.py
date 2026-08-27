# -*- coding: utf-8 -*-
from datetime import date

from psycopg2 import IntegrityError

from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase

from .common import GsmsTestMixin


class TestGiaiDoan2SessionGeneration(TransactionCase, GsmsTestMixin):
    """gsms.session/session.instance/attendance — docs/giai-doan-2-
    auth-portal-diem-danh.md mục 3."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 ATT', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.term = cls.year.term_ids[0]
        cls.term.write({'date_start': '2026-09-01', 'date_end': '2026-09-30'})
        cls.klass = cls.env['gsms.class'].create({
            'name': 'Khai Tâm G2', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.student_enrolled = cls.env['gsms.student'].create({
            'name': 'Học sinh đã ghi danh', 'company_id': cls.company.id,
        })
        cls.student_not_enrolled = cls.env['gsms.student'].create({
            'name': 'Học sinh chưa ghi danh', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_enrolled.id, 'class_id': cls.klass.id,
        })

    def _create_session(self, weekday, date_start):
        return self.env['gsms.session'].create({
            'class_id': self.klass.id, 'term_id': self.term.id,
            'weekday': weekday, 'date_start': date_start,
            'time_start': 8.0, 'time_end': 9.5,
        })

    def test_generate_instances_matches_weekday_within_term_range(self):
        # 2026-09: term chạy 01/09 (Thứ 3) -> 30/09 (Thứ 4); các Thứ 2
        # trong khoảng: 07, 14, 21, 28 -> đúng 4 buổi.
        session = self._create_session('mon', '2026-09-01')
        session.action_generate_instances()
        self.assertEqual(len(session.session_instance_ids), 4)
        self.assertEqual(
            sorted(session.session_instance_ids.mapped('date')),
            [date(2026, 9, 7), date(2026, 9, 14), date(2026, 9, 21), date(2026, 9, 28)],
        )

    def test_generate_instances_starts_from_max_of_session_and_term_date_start(self):
        # date_start (15/09) muộn hơn term.date_start (01/09) -> chỉ tính
        # từ 15/09, còn 2 Thứ 2 (21, 28).
        session = self._create_session('mon', '2026-09-15')
        session.action_generate_instances()
        self.assertEqual(
            sorted(session.session_instance_ids.mapped('date')),
            [date(2026, 9, 21), date(2026, 9, 28)],
        )

    def test_generate_instances_is_idempotent(self):
        session = self._create_session('mon', '2026-09-01')
        session.action_generate_instances()
        session.action_generate_instances()
        self.assertEqual(len(session.session_instance_ids), 4)

    def test_generate_instances_requires_date_start(self):
        session = self._create_session('mon', False)
        with self.assertRaises(UserError):
            session.action_generate_instances()

    def test_generate_instances_requires_term_dates(self):
        self.term.write({'date_start': False, 'date_end': False})
        session = self._create_session('mon', '2026-09-01')
        with self.assertRaises(UserError):
            session.action_generate_instances()

    def test_generate_instances_creates_attendance_for_enrolled_students_only(self):
        session = self._create_session('mon', '2026-09-01')
        session.action_generate_instances()
        for instance in session.session_instance_ids:
            self.assertEqual(instance.attendance_ids.student_id, self.student_enrolled)
            self.assertTrue(all(a.state == 'present' for a in instance.attendance_ids))

    def test_cancel_instance_unlinks_its_attendance(self):
        session = self._create_session('mon', '2026-09-01')
        session.action_generate_instances()
        instance = session.session_instance_ids[0]
        self.assertTrue(instance.attendance_ids)
        instance.state = 'cancelled'
        self.assertFalse(instance.attendance_ids)

    def test_instance_unique_per_session_and_date(self):
        session = self._create_session('mon', '2026-09-01')
        with self.assertRaises(IntegrityError):
            with self.cr.savepoint():
                self.env['gsms.session.instance'].create([
                    {'session_id': session.id, 'date': '2026-09-07'},
                    {'session_id': session.id, 'date': '2026-09-07'},
                ])

    def test_attendance_unique_per_instance_and_student(self):
        session = self._create_session('mon', '2026-09-01')
        instance = self.env['gsms.session.instance'].create({
            'session_id': session.id, 'date': '2026-09-07',
        })
        self.env['gsms.attendance'].create({
            'session_instance_id': instance.id, 'student_id': self.student_enrolled.id,
        })
        with self.assertRaises(IntegrityError):
            with self.cr.savepoint():
                self.env['gsms.attendance'].create({
                    'session_instance_id': instance.id,
                    'student_id': self.student_enrolled.id,
                })

    def test_class_and_student_smart_buttons(self):
        session = self._create_session('mon', '2026-09-01')
        session.action_generate_instances()
        self.assertEqual(self.klass.session_count, 1)
        action = self.klass.action_view_sessions()
        self.assertEqual(action['res_model'], 'gsms.session')
        self.assertEqual(action['domain'], [('class_id', '=', self.klass.id)])
        self.assertEqual(self.student_enrolled.attendance_count, 4)
        action = self.student_enrolled.action_view_attendance()
        self.assertEqual(action['res_model'], 'gsms.attendance')
        self.assertEqual(action['domain'], [('student_id', '=', self.student_enrolled.id)])


class TestGiaiDoan2Rbac(TransactionCase, GsmsTestMixin):
    """ir.rule cho gsms.session/session.instance/attendance — teacher chỉ
    thấy lớp được giao, student/parent chỉ thấy dữ liệu của mình/con em."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 ATT RB', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.term = cls.year.term_ids[0]
        cls.term.write({'date_start': '2026-09-01', 'date_end': '2026-09-30'})
        cls.class_a = cls.env['gsms.class'].create({
            'name': 'Khai Tâm RBAC A', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.class_b = cls.env['gsms.class'].create({
            'name': 'Khai Tâm RBAC B', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })

        group_teacher = cls.env.ref('gsms_core.group_teacher')
        group_student = cls.env.ref('gsms_core.group_student')
        group_parent = cls.env.ref('gsms_core.group_parent')

        cls.teacher_profile = cls.env['gsms.teacher'].create({
            'name': 'Cô Trang', 'company_id': cls.company.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_g2', 'login': 'teacher_g2',
            'group_ids': [(6, 0, [group_teacher.id])],
            'teacher_id': cls.teacher_profile.id,
        })
        cls.teacher_profile.user_id = cls.teacher_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.class_a.id, 'teacher_id': cls.teacher_profile.id,
            'role': 'homeroom',
        })

        cls.student_a = cls.env['gsms.student'].create({
            'name': 'Học sinh RBAC A', 'company_id': cls.company.id,
        })
        cls.student_b = cls.env['gsms.student'].create({
            'name': 'Học sinh RBAC B', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_a.id, 'class_id': cls.class_a.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_b.id, 'class_id': cls.class_b.id,
        })
        cls.student_user = cls.env['res.users'].create({
            'name': 'student_g2_user', 'login': 'student_g2_user',
            'group_ids': [(6, 0, [group_student.id])],
            'student_id': cls.student_a.id,
        })
        cls.parent_partner = cls.env['res.partner'].create({
            'name': 'Bố của RBAC A', 'type': 'parent',
            'relationship': 'father', 'is_emergency_contact': True,
        })
        cls.student_a.guardian_ids = [(4, cls.parent_partner.id)]
        cls.parent_user = cls.env['res.users'].create({
            'name': 'parent_g2_user', 'login': 'parent_g2_user',
            'group_ids': [(6, 0, [group_parent.id])],
            'partner_id': cls.parent_partner.id,
        })

        cls.session_a = cls.env['gsms.session'].create({
            'class_id': cls.class_a.id, 'term_id': cls.term.id,
            'weekday': 'mon', 'date_start': '2026-09-01',
        })
        cls.session_b = cls.env['gsms.session'].create({
            'class_id': cls.class_b.id, 'term_id': cls.term.id,
            'weekday': 'mon', 'date_start': '2026-09-01',
        })
        (cls.session_a | cls.session_b).action_generate_instances()
        cls.instance_a = cls.session_a.session_instance_ids[0]
        cls.instance_b = cls.session_b.session_instance_ids[0]
        cls.attendance_a = cls.instance_a.attendance_ids
        cls.attendance_b = cls.instance_b.attendance_ids

    def test_teacher_sees_only_assigned_class_session(self):
        found = self.env['gsms.session'].with_user(self.teacher_user).search([
            ('id', 'in', (self.session_a | self.session_b).ids),
        ])
        self.assertEqual(found, self.session_a)

    def test_teacher_sees_and_writes_only_assigned_class_instance(self):
        found = self.env['gsms.session.instance'].with_user(self.teacher_user).search([
            ('id', 'in', (self.instance_a | self.instance_b).ids),
        ])
        self.assertEqual(found, self.instance_a)
        with self.assertRaises(AccessError):
            self.instance_b.with_user(self.teacher_user).write({'state': 'done'})

    def test_teacher_sees_and_writes_only_assigned_class_attendance(self):
        found = self.env['gsms.attendance'].with_user(self.teacher_user).search([
            ('id', 'in', (self.attendance_a | self.attendance_b).ids),
        ])
        self.assertEqual(found, self.attendance_a)
        with self.assertRaises(AccessError):
            self.attendance_b.with_user(self.teacher_user).write({'state': 'absent'})

    def test_student_sees_only_own_class_session_and_own_attendance(self):
        found_sessions = self.env['gsms.session'].with_user(self.student_user).search([
            ('id', 'in', (self.session_a | self.session_b).ids),
        ])
        self.assertEqual(found_sessions, self.session_a)
        found_attendance = self.env['gsms.attendance'].with_user(self.student_user).search([
            ('id', 'in', (self.attendance_a | self.attendance_b).ids),
        ])
        self.assertEqual(found_attendance, self.attendance_a)

    def test_parent_sees_only_child_class_session_and_attendance(self):
        found_sessions = self.env['gsms.session'].with_user(self.parent_user).search([
            ('id', 'in', (self.session_a | self.session_b).ids),
        ])
        self.assertEqual(found_sessions, self.session_a)
        found_attendance = self.env['gsms.attendance'].with_user(self.parent_user).search([
            ('id', 'in', (self.attendance_a | self.attendance_b).ids),
        ])
        self.assertEqual(found_attendance, self.attendance_a)


class TestGiaiDoan2ManagementCompanyScope(TransactionCase, GsmsTestMixin):
    """Management role đọc + sửa attendance trong company mình, không sửa
    được company khác (mục 3.4 ma trận quyền)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env['res.company'].create({'name': 'Company G2 A', 'code': 'G2A'})
        cls.company_b = cls.env['res.company'].create({'name': 'Company G2 B', 'code': 'G2B'})
        cls._gsms_setup_company(cls.company_a, year_name='2024-2025 G2 A')
        cls._gsms_setup_company(cls.company_b, year_name='2024-2025 G2 B')
        cls.level = cls.env.ref('gsms_core.level_khai_tam')

        group_school_admin = cls.env.ref('gsms_core.group_school_admin')
        cls.school_admin_a = cls.env['res.users'].create({
            'name': 'school_admin_g2_a', 'login': 'school_admin_g2_a',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id, group_school_admin.id])],
            'company_id': cls.company_a.id,
            'company_ids': [(6, 0, [cls.company_a.id])],
        })

        cls.attendance_a = cls._create_attendance(cls.company_a, 'A')
        cls.attendance_b = cls._create_attendance(cls.company_b, 'B')

    @classmethod
    def _create_attendance(cls, company, tag):
        year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 %s' % tag, 'company_id': company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        term = year.term_ids[0]
        term.write({'date_start': '2026-09-01', 'date_end': '2026-09-30'})
        klass = cls.env['gsms.class'].create({
            'name': 'Khai Tâm Company %s' % tag, 'company_id': company.id,
            'level_id': cls.level.id, 'academic_year_id': year.id,
        })
        student = cls.env['gsms.student'].create({
            'name': 'Học sinh Company %s' % tag, 'company_id': company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': student.id, 'class_id': klass.id,
        })
        session = cls.env['gsms.session'].create({
            'class_id': klass.id, 'term_id': term.id,
            'weekday': 'mon', 'date_start': '2026-09-01',
        })
        session.action_generate_instances()
        return session.session_instance_ids[0].attendance_ids

    def test_school_admin_reads_and_writes_own_company_attendance(self):
        attendance = self.attendance_a.with_user(self.school_admin_a)
        attendance.write({'state': 'absent'})
        self.assertEqual(attendance.state, 'absent')

    def test_school_admin_cannot_access_other_company_attendance(self):
        with self.assertRaises(AccessError):
            self.attendance_b.with_user(self.school_admin_a).read(['state'])
