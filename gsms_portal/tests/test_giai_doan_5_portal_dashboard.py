# -*- coding: utf-8 -*-
import json

from odoo import fields
from odoo.tests import HttpCase, tagged

from odoo.addons.gsms_core.tests.common import GsmsTestMixin


@tagged('-at_install', 'post_install')
class TestGiaiDoan5PortalDashboard(HttpCase, GsmsTestMixin):
    """G5 Phase 2 — Portal Dashboard: Chart.js charts, students-of-concern,
    modal FAB with Grades option."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['res.lang']._activate_lang('vi_VN')
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 DASH', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.term = cls.year.term_ids[0]
        cls.term.write({'date_start': '2026-09-01', 'date_end': '2026-12-31'})

        cls.class_a = cls.env['gsms.class'].create({
            'name': 'Khai Tâm Dash A', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.class_b = cls.env['gsms.class'].create({
            'name': 'Khai Tâm Dash B', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })

        group_teacher = cls.env.ref('gsms_core.group_teacher')
        cls.teacher_profile = cls.env['gsms.teacher'].create({
            'name': 'Cô Mai', 'company_id': cls.company.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_dash', 'login': 'teacher_dash',
            'password': 'teacher_dash',
            'group_ids': [(6, 0, [group_teacher.id])],
            'teacher_id': cls.teacher_profile.id,
        })
        cls.teacher_profile.user_id = cls.teacher_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.class_a.id, 'teacher_id': cls.teacher_profile.id,
            'role': 'homeroom',
        })

        cls.student_a = cls.env['gsms.student'].create({
            'name': 'HS Dashboard A', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_a.id, 'class_id': cls.class_a.id,
        })
        cls.student_b = cls.env['gsms.student'].create({
            'name': 'HS Dashboard B', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_b.id, 'class_id': cls.class_a.id,
        })

        # Create session + instance + attendance records directly
        cls.session_a = cls.env['gsms.session'].create({
            'class_id': cls.class_a.id, 'term_id': cls.term.id,
            'weekday': 'mon', 'date_start': '2026-09-01',
        })
        cls.instance_a = cls.env['gsms.session.instance'].create({
            'session_id': cls.session_a.id,
            'date': '2026-09-07',  # Monday within term
            'state': 'done',
        })
        cls.attendance_a = cls.env['gsms.attendance'].create({
            'session_instance_id': cls.instance_a.id,
            'student_id': cls.student_a.id,
            'state': 'present',
        })
        cls.env['gsms.attendance'].create({
            'session_instance_id': cls.instance_a.id,
            'student_id': cls.student_b.id,
            'state': 'present',
        })

    def test_home_page_loads_and_has_dashboard_data(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms')
        self.assertEqual(response.status_code, 200)
        self.assertIn('gsms-dashboard-data', response.text)
        self.assertIn('gsms-dashboard-charts', response.text)

    def test_home_dashboard_json_valid(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms')
        self.assertEqual(response.status_code, 200)
        start = response.text.find('id="gsms-dashboard-data"')
        self.assertGreater(start, -1)
        tag_end = response.text.find('>', start) + 1
        script_end = response.text.find('</script>', tag_end)
        json_str = response.text[tag_end:script_end].strip()
        data = json.loads(json_str)
        self.assertIn('attendance_today_pct', data)
        self.assertIn('conduct_distribution', data)
        self.assertIn('students_of_concern', data)

    def test_students_of_concern_route_loads(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/students-of-concern')
        self.assertEqual(response.status_code, 200)
        self.assertIn('Students of Concern', response.text)

    def test_students_of_concern_includes_absent_student(self):
        # Create 3 done instances with absent attendance for student_a
        for i in range(3):
            date_str = '2026-09-%02d' % (8 + i * 7)  # Sep 8, 15, 22
            inst = cls_inst = self.env['gsms.session.instance'].create({
                'session_id': self.session_a.id,
                'date': date_str,
                'state': 'done',
            })
            self.env['gsms.attendance'].create({
                'session_instance_id': inst.id,
                'student_id': self.student_a.id,
                'state': 'absent',
            })

        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/students-of-concern')
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.student_a.name, response.text)

    def test_students_of_concern_includes_weak_conduct_student(self):
        self.env['gsms.conduct'].create({
            'student_id': self.student_b.id,
            'class_id': self.class_a.id,
            'term_id': self.term.id,
            'state': 'weak',
        })
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/students-of-concern')
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.student_b.name, response.text)

    def test_students_of_concern_no_duplicate_for_both_criteria(self):
        # student_a: 3 absences + weak conduct → should appear exactly once
        for i in range(3):
            date_str = '2026-10-%02d' % (1 + i * 7)  # Oct 1, 8, 15
            inst = self.env['gsms.session.instance'].create({
                'session_id': self.session_a.id,
                'date': date_str,
                'state': 'done',
            })
            self.env['gsms.attendance'].create({
                'session_instance_id': inst.id,
                'student_id': self.student_a.id,
                'state': 'absent',
            })
        self.env['gsms.conduct'].create({
            'student_id': self.student_a.id,
            'class_id': self.class_a.id,
            'term_id': self.term.id,
            'state': 'weak',
        })
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/students-of-concern')
        self.assertEqual(response.status_code, 200)
        count = response.text.count(self.student_a.name)
        self.assertEqual(count, 1)

    def test_home_has_chart_canvases(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms')
        self.assertIn('gsms-conduct-chart', response.text)
        self.assertIn('gsms-attendance-chart', response.text)

    def test_modal_has_grades_tab(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms')
        self.assertIn('data-mode="attendance"', response.text)
        self.assertIn('data-mode="grades"', response.text)
        self.assertIn('o_gsms_qa_tab', response.text)

    def test_students_of_concern_scoped_by_ir_rule(self):
        # Teacher for class_a should NOT see students from class_b in concern
        student_c = self.env['gsms.student'].create({
            'name': 'HS Other Class', 'company_id': self.company.id,
        })
        self.env['gsms.enrollment'].create({
            'student_id': student_c.id, 'class_id': self.class_b.id,
        })
        self.env['gsms.conduct'].create({
            'student_id': student_c.id,
            'class_id': self.class_b.id,
            'term_id': self.term.id,
            'state': 'weak',
        })
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/students-of-concern')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(student_c.name, response.text)
