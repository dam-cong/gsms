# -*- coding: utf-8 -*-
import base64
import re

from odoo.tests import HttpCase, tagged

from odoo.addons.gsms_core.tests.common import GsmsTestMixin

# PNG 1x1 trong suốt — ảnh hợp lệ nhỏ nhất cho test upload.
_PNG_1PX = base64.b64decode(
    b'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII='
)


@tagged('-at_install', 'post_install')
class TestGiaiDoan7FeedbackPortal(HttpCase, GsmsTestMixin):
    """docs/giai-doan-7-gop-y-phan-anh.md mục 6/8 — Portal Feedback: gửi
    (cả 3 vai trò Portal), danh sách/chi tiết chỉ thấy của chính mình."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 G7 P', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.klass = cls.env['gsms.class'].create({
            'name': 'Khai Tâm G7 P', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.student = cls.env['gsms.student'].create({
            'name': 'Học sinh G7 P', 'company_id': cls.company.id,
        })
        cls.parent_partner = cls.env['res.partner'].create({'name': 'Phụ huynh G7 P'})
        cls.student.guardian_ids = [(4, cls.parent_partner.id)]
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student.id, 'class_id': cls.klass.id,
        })

        group_teacher = cls.env.ref('gsms_core.group_teacher')
        group_student = cls.env.ref('gsms_core.group_student')
        group_parent = cls.env.ref('gsms_core.group_parent')

        cls.teacher_profile = cls.env['gsms.teacher'].create({
            'name': 'Cô Lan G7 P', 'company_id': cls.company.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_g7_p', 'login': 'teacher_g7_p',
            'password': 'teacher_g7_p',
            'group_ids': [(6, 0, [group_teacher.id])],
            'teacher_id': cls.teacher_profile.id,
        })
        cls.teacher_profile.user_id = cls.teacher_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.klass.id, 'teacher_id': cls.teacher_profile.id,
            'role': 'homeroom',
        })
        cls.student_user = cls.env['res.users'].create({
            'name': 'student_g7_p', 'login': 'student_g7_p',
            'password': 'student_g7_p',
            'group_ids': [(6, 0, [group_student.id])],
            'student_id': cls.student.id,
        })
        cls.parent_user = cls.env['res.users'].create({
            'name': 'parent_g7_p', 'login': 'parent_g7_p',
            'password': 'parent_g7_p',
            'group_ids': [(6, 0, [group_parent.id])],
            'partner_id': cls.parent_partner.id,
        })

    def _post_form(self, path, data, files=None):
        # POST form chuẩn (csrf=True): lấy token từ chính trang GET (cùng
        # session requests), rồi submit — pattern thật của form Portal.
        page = self.url_open(path)
        match = re.search(r'name="csrf_token" value="([^"]+)"', page.text)
        data = dict(data)
        data['csrf_token'] = match.group(1) if match else ''
        return self.url_open(path, data=data, files=files)

    def test_list_empty_shows_placeholder(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/feedback')
        self.assertEqual(response.status_code, 200)
        self.assertIn('No feedback yet.', response.text)

    def test_new_page_has_form_fields(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/feedback/new')
        self.assertEqual(response.status_code, 200)
        self.assertIn('name="category"', response.text)
        self.assertIn('name="subject"', response.text)
        self.assertIn('name="description"', response.text)

    def test_teacher_submits_feedback_via_form(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_form('/gsms/feedback/new', {
            'category': 'academic', 'subject': 'Xin thêm tài liệu',
            'description': 'Cần thêm tài liệu học vụ.',
        })
        self.assertEqual(response.status_code, 200)
        feedback = self.env['gsms.feedback'].search([
            ('subject', '=', 'Xin thêm tài liệu'),
        ])
        self.assertTrue(feedback)
        self.assertEqual(feedback.category, 'academic')
        self.assertEqual(feedback.user_id, self.teacher_user)
        list_response = self.url_open('/gsms/feedback')
        self.assertIn('Xin thêm tài liệu', list_response.text)

    def test_student_and_parent_can_submit_feedback(self):
        for user, category in ((self.student_user, 'pastoral'), (self.parent_user, 'other')):
            self.authenticate(user.login, user.login)
            subject = 'Góp ý từ %s' % user.login
            response = self._post_form('/gsms/feedback/new', {
                'category': category, 'subject': subject,
                'description': 'Nội dung góp ý.',
            })
            self.assertEqual(response.status_code, 200)
            feedback = self.env['gsms.feedback'].search([('subject', '=', subject)])
            self.assertTrue(feedback)
            self.assertEqual(feedback.user_id, user)

    def test_student_account_menu_has_feedback_link(self):
        # G10: trang tài khoản của Student/Parent cũng cần có mục "Phản ánh
        # và góp ý" (dẫn tới /gsms/feedback), không chỉ riêng Teacher.
        for user in (self.student_user, self.parent_user):
            self.authenticate(user.login, user.login)
            response = self.url_open('/student/account')
            self.assertEqual(response.status_code, 200)
            self.assertIn('href="/gsms/feedback"', response.text)
            self.assertIn('Feedback', response.text)


    def test_submit_without_subject_shows_error(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_form('/gsms/feedback/new', {
            'category': 'academic', 'subject': '', 'description': 'Nội dung riêng.',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('o_gsms_form_error', response.text)
        self.assertFalse(self.env['gsms.feedback'].search([
            ('description', '=', 'Nội dung riêng.'),
        ]))

    def test_submitter_sees_only_own_feedback_in_list_and_detail(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        self._post_form('/gsms/feedback/new', {
            'category': 'academic', 'subject': 'Riêng của giáo lý viên',
            'description': 'Chỉ giáo lý viên thấy.',
        })
        feedback = self.env['gsms.feedback'].search([
            ('subject', '=', 'Riêng của giáo lý viên'),
        ])
        detail = self.url_open('/gsms/feedback/%s' % feedback.id)
        self.assertEqual(detail.status_code, 200)
        self.assertIn(feedback.subject, detail.text)

        self.authenticate(self.student_user.login, self.student_user.login)
        list_response = self.url_open('/gsms/feedback')
        self.assertNotIn(feedback.subject, list_response.text)
        other_detail = self.url_open('/gsms/feedback/%s' % feedback.id)
        self.assertEqual(other_detail.status_code, 404)

    def test_submit_with_valid_image_creates_attachment_shown_in_detail(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_form('/gsms/feedback/new', {
            'category': 'academic', 'subject': 'Có ảnh đính kèm',
            'description': 'Nội dung kèm ảnh.',
        }, files={'images': ('photo.png', _PNG_1PX, 'image/png')})
        self.assertEqual(response.status_code, 200)
        feedback = self.env['gsms.feedback'].search([
            ('subject', '=', 'Có ảnh đính kèm'),
        ])
        self.assertTrue(feedback)
        attachment = self.env['ir.attachment'].search([
            ('res_model', '=', 'gsms.feedback'), ('res_id', '=', feedback.id),
        ])
        self.assertTrue(attachment)
        self.assertEqual(attachment.mimetype, 'image/png')
        detail = self.url_open('/gsms/feedback/%s' % feedback.id)
        self.assertIn('/web/image/%s' % attachment.id, detail.text)

    def test_submit_with_non_image_file_is_skipped(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_form('/gsms/feedback/new', {
            'category': 'academic', 'subject': 'File không phải ảnh',
            'description': 'Nội dung.',
        }, files={'images': ('malware.html', b'<script>alert(1)</script>', 'text/html')})
        self.assertEqual(response.status_code, 200)
        feedback = self.env['gsms.feedback'].search([
            ('subject', '=', 'File không phải ảnh'),
        ])
        self.assertTrue(feedback)
        self.assertFalse(self.env['ir.attachment'].search([
            ('res_model', '=', 'gsms.feedback'), ('res_id', '=', feedback.id),
        ]))

    def test_account_hub_has_feedback_link(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/account')
        self.assertEqual(response.status_code, 200)
        self.assertIn('href="/gsms/feedback"', response.text)
