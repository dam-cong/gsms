# -*- coding: utf-8 -*-
from odoo.tests import HttpCase, tagged

from odoo.addons.gsms_core.tests.common import GsmsTestMixin


@tagged('-at_install', 'post_install')
class TestGiaiDoan3GradesPortal(HttpCase, GsmsTestMixin):
    """docs/giai-doan-3-diem-hoc-ba.md mục 5 — Portal Teacher nhập điểm/
    hạnh kiểm/nộp học bạ + chặn Student/Parent (phạm vi đã chốt)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 G3 Portal', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.term = cls.year.term_ids[0]
        cls.term.write({'date_start': '2026-09-01', 'date_end': '2026-09-30'})
        cls.subject = cls.env['gsms.subject'].create({
            'name': 'Kinh Thánh G3 Portal', 'level_id': cls.level.id,
        })
        cls.subject2 = cls.env['gsms.subject'].create({
            'name': 'Tiếng Việt G3 Portal', 'level_id': cls.level.id,
        })
        cls.klass = cls.env['gsms.class'].create({
            'name': 'Khai Tâm G3 Portal', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })

        group_teacher = cls.env.ref('gsms_core.group_teacher')
        cls.teacher_profile = cls.env['gsms.teacher'].create({
            'name': 'Cô Hạnh G3 Portal', 'company_id': cls.company.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_g3_portal', 'login': 'teacher_g3_portal',
            'password': 'teacher_g3_portal',
            'group_ids': [(6, 0, [group_teacher.id])],
            'teacher_id': cls.teacher_profile.id,
        })
        cls.teacher_profile.user_id = cls.teacher_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.klass.id, 'teacher_id': cls.teacher_profile.id,
            'role': 'homeroom',
        })

        cls.student = cls.env['gsms.student'].create({
            'name': 'Học sinh G3 Portal', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student.id, 'class_id': cls.klass.id,
        })
        # Học sinh KHÔNG thuộc lớp của giáo viên này — dùng để test chặn
        # IDOR khi giáo viên cố ghi điểm/hạnh kiểm cho học sinh ngoài lớp.
        cls.outside_student = cls.env['gsms.student'].create({
            'name': 'Học sinh Ngoài Lớp G3 Portal', 'company_id': cls.company.id,
        })

        group_student = cls.env.ref('gsms_core.group_student')
        cls.student_user = cls.env['res.users'].create({
            'name': 'student_g3_portal', 'login': 'student_g3_portal',
            'password': 'student_g3_portal',
            'group_ids': [(6, 0, [group_student.id])],
            'student_id': cls.student.id,
        })

    def test_teacher_can_open_grades_conduct_report_cards_pages(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        for path in ('grades', 'conduct', 'report-cards'):
            response = self.url_open('/gsms/classes/%s/%s' % (self.klass.id, path))
            self.assertEqual(response.status_code, 200)
        # Grades cần chọn môn trước khi hiển thị bảng (mục 10)
        grades_response = self.url_open('/gsms/classes/%s/grades?subject_ids=%s' % (self.klass.id, self.subject.id))
        self.assertEqual(grades_response.status_code, 200)
        self.assertIn(self.student.name, grades_response.text)

    def test_teacher_grades_save_creates_grade(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        key = '%s_%s' % (self.student.id, self.subject.id)
        result = self.make_jsonrpc_request(
            '/gsms/classes/%s/grades/save' % self.klass.id,
            {'term_id': self.term.id, 'scores': {key: '8.5'}},
        )
        self.assertTrue(result['ok'])
        grade = self.env['gsms.grade'].search([
            ('student_id', '=', self.student.id), ('subject_id', '=', self.subject.id),
            ('term_id', '=', self.term.id),
        ])
        self.assertEqual(grade.score, 8.5)

    def test_teacher_grades_save_rejects_student_outside_class(self):
        # Chặn IDOR: student_id trong payload phải thuộc enrollment đang
        # active của đúng lớp class_id đang thao tác, không chỉ dựa vào
        # ir.rule của class_id (rule không lọc theo student_id).
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        key = '%s_%s' % (self.outside_student.id, self.subject.id)
        result = self.make_jsonrpc_request(
            '/gsms/classes/%s/grades/save' % self.klass.id,
            {'term_id': self.term.id, 'scores': {key: '10'}},
        )
        self.assertFalse(result['ok'])
        self.assertEqual(result['error'], 'forbidden')
        self.assertFalse(self.env['gsms.grade'].search([
            ('student_id', '=', self.outside_student.id), ('subject_id', '=', self.subject.id),
        ]))

    def test_teacher_conduct_save_rejects_student_outside_class(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        result = self.make_jsonrpc_request(
            '/gsms/classes/%s/conduct/save' % self.klass.id,
            {'term_id': self.term.id, 'states': {str(self.outside_student.id): 'good'}},
        )
        self.assertFalse(result['ok'])
        self.assertEqual(result['error'], 'forbidden')
        self.assertFalse(self.env['gsms.conduct'].search([
            ('student_id', '=', self.outside_student.id), ('term_id', '=', self.term.id),
        ]))

    def test_grades_page_has_subject_selector_modal(self):
        # Nút "+" trên trang Grades mở popup chọn môn (#gsms_subject_modal,
        # thay dropdown cũ — bổ sung 2026-08-15): trigger Bootstrap modal +
        # checkbox list môn học của khối.
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/classes/%s/grades' % self.klass.id)
        self.assertEqual(response.status_code, 200)
        self.assertIn('id="gsms_subject_modal"', response.text)
        self.assertIn('data-bs-target="#gsms_subject_modal"', response.text)
        self.assertIn('subject_ids_comma', response.text)
        self.assertIn(self.subject.name, response.text)

    def test_teacher_conduct_save_creates_conduct(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        result = self.make_jsonrpc_request(
            '/gsms/classes/%s/conduct/save' % self.klass.id,
            {'term_id': self.term.id, 'states': {str(self.student.id): 'good'}},
        )
        self.assertTrue(result['ok'])
        conduct = self.env['gsms.conduct'].search([
            ('student_id', '=', self.student.id), ('term_id', '=', self.term.id),
        ])
        self.assertEqual(conduct.state, 'good')

    def test_teacher_report_card_submit_succeeds(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        self.url_open('/gsms/classes/%s/report-cards' % self.klass.id)
        card = self.env['gsms.report.card'].search([
            ('student_id', '=', self.student.id), ('academic_year_id', '=', self.year.id),
        ])
        self.assertTrue(card)
        result = self.make_jsonrpc_request('/gsms/report-cards/%s/submit' % card.id, {})
        self.assertTrue(result['ok'])
        self.assertEqual(result['state'], 'submitted')

    def test_student_cannot_open_grades_conduct_report_cards_pages(self):
        self.authenticate(self.student_user.login, self.student_user.login)
        for path in ('grades', 'conduct', 'report-cards'):
            response = self.url_open('/gsms/classes/%s/%s' % (self.klass.id, path))
            self.assertEqual(response.status_code, 404)

    def test_student_grades_save_is_forbidden(self):
        self.authenticate(self.student_user.login, self.student_user.login)
        key = '%s_%s' % (self.student.id, self.subject.id)
        result = self.make_jsonrpc_request(
            '/gsms/classes/%s/grades/save' % self.klass.id,
            {'term_id': self.term.id, 'scores': {key: '10'}},
        )
        self.assertFalse(result['ok'])
        self.assertFalse(self.env['gsms.grade'].search([
            ('student_id', '=', self.student.id), ('subject_id', '=', self.subject.id),
        ]))

    def test_student_does_not_see_manage_links_on_class_detail(self):
        self.authenticate(self.student_user.login, self.student_user.login)
        response = self.url_open('/gsms/classes/%s' % self.klass.id)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('/gsms/classes/%s/grades' % self.klass.id, response.text)
        self.assertNotIn('/gsms/classes/%s/conduct' % self.klass.id, response.text)
        self.assertNotIn('/gsms/classes/%s/report-cards' % self.klass.id, response.text)

    def test_teacher_class_detail_header_shows_code_and_homeroom(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/classes/%s' % self.klass.id)
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.klass.ms_lop, response.text)
        self.assertIn(self.klass.name, response.text)
        self.assertIn(self.teacher_profile.name, response.text)

    def test_teacher_class_detail_has_action_grid(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/classes/%s' % self.klass.id)
        self.assertEqual(response.status_code, 200)
        self.assertIn('/gsms/classes/%s/sessions' % self.klass.id, response.text)
        self.assertIn('/gsms/classes/%s/grades' % self.klass.id, response.text)
        self.assertIn('/gsms/classes/%s/conduct' % self.klass.id, response.text)
        self.assertIn('/gsms/classes/%s/report-cards' % self.klass.id, response.text)
        self.assertIn('/gsms/classes/%s/students' % self.klass.id, response.text)
        self.assertIn('fa-calendar', response.text)
        self.assertIn('fa-list-ol', response.text)
        self.assertIn('fa-heart-o', response.text)
        self.assertIn('fa-file-text-o', response.text)
        self.assertIn('fa-users', response.text)

    def test_teacher_can_open_student_list_page(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/classes/%s/students' % self.klass.id)
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.student.mshs, response.text)
        self.assertIn(self.student.name, response.text)
        self.assertIn('Student List', response.text)

    def test_student_can_open_student_list_page(self):
        self.authenticate(self.student_user.login, self.student_user.login)
        response = self.url_open('/gsms/classes/%s/students' % self.klass.id)
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.student.name, response.text)

    def test_teacher_grades_empty_without_subject_selection(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/classes/%s/grades' % self.klass.id)
        self.assertEqual(response.status_code, 200)
        self.assertIn('No subject selected yet.', response.text)
        self.assertNotIn(self.student.name, response.text)

    def test_teacher_grades_shows_only_selected_subjects(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/classes/%s/grades?subject_ids=%s' % (self.klass.id, self.subject.id))
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.subject.name, response.text)
        self.assertIn(self.student.name, response.text)

    def test_teacher_grades_multiple_subjects(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/classes/%s/grades?subject_ids=%s,%s' % (
            self.klass.id, self.subject.id, self.subject2.id,
        ))
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.subject.name, response.text)
        self.assertIn(self.subject2.name, response.text)
        self.assertIn(self.student.name, response.text)

    def test_teacher_grades_save_works_with_subject_filter(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/classes/%s/grades?subject_ids=%s' % (self.klass.id, self.subject.id))
        self.assertEqual(response.status_code, 200)
        key = '%s_%s' % (self.student.id, self.subject.id)
        result = self.make_jsonrpc_request(
            '/gsms/classes/%s/grades/save' % self.klass.id,
            {'term_id': self.term.id, 'scores': {key: '9.0'}},
        )
        self.assertTrue(result['ok'])
        grade = self.env['gsms.grade'].search([
            ('student_id', '=', self.student.id), ('subject_id', '=', self.subject.id),
            ('term_id', '=', self.term.id),
        ])
        self.assertEqual(grade.score, 9.0)
