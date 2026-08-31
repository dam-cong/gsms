# -*- coding: utf-8 -*-
import re

from odoo import http, fields
from odoo.tests import HttpCase, tagged
from odoo.tests.common import JsonRpcException

from odoo.addons.gsms_core.tests.common import GsmsTestMixin


@tagged('-at_install', 'post_install')
class TestGsmsWebsite(HttpCase, GsmsTestMixin):
    """docs/giai-doan-2-auth-portal-diem-danh.md mục 5 — Auth/Website +
    tap-to-save điểm danh."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['res.lang']._activate_lang('vi_VN')
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 WEB', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.term = cls.year.term_ids[0]
        cls.term.write({'date_start': '2026-09-01', 'date_end': '2026-09-30'})

        cls.class_a = cls.env['gsms.class'].create({
            'name': 'Khai Tâm Website A', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.class_b = cls.env['gsms.class'].create({
            'name': 'Khai Tâm Website B', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })

        group_teacher = cls.env.ref('gsms_core.group_teacher')
        cls.teacher_profile = cls.env['gsms.teacher'].create({
            'name': 'Cô Yến', 'company_id': cls.company.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_website', 'login': 'teacher_website',
            'password': 'teacher_website',
            'group_ids': [(6, 0, [group_teacher.id])],
            'teacher_id': cls.teacher_profile.id,
        })
        cls.teacher_profile.user_id = cls.teacher_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.class_a.id, 'teacher_id': cls.teacher_profile.id,
            'role': 'homeroom',
        })

        cls.student_a = cls.env['gsms.student'].create({
            'name': 'Học sinh Website A', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_a.id, 'class_id': cls.class_a.id,
        })
        cls.student_b = cls.env['gsms.student'].create({
            'name': 'Học sinh Website B', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_b.id, 'class_id': cls.class_b.id,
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
        cls.attendance_a = cls.instance_a.attendance_ids[0]

    def test_unauthenticated_gsms_redirects_to_login(self):
        response = self.url_open('/gsms')
        self.assertIn('/web/login', response.url)

    def test_login_page_uses_gsms_layout(self):
        # docs/giai-doan-6-ve-chung-toi-ban-quyen.md mục 7 — /web/login
        # phải dùng layout riêng GSMS (o_gsms_login_page), không rơi về
        # website.layout mặc định (chrome menu/footer công khai).
        response = self.url_open('/web/login')
        self.assertEqual(response.status_code, 200)
        self.assertIn('o_gsms_login_page', response.text)

    def test_teacher_role_login_still_redirects_to_gsms_portal(self):
        # Từ 2026-08-29 (docs/giai-doan-12-teacher-backend-access.md):
        # Teacher là Internal User nhưng đăng nhập chọn role=mobile vẫn
        # vào Portal /gsms như cũ (không đổi hành vi mặc định sau login).
        page = self.url_open('/web/login?role=mobile')
        match = re.search(r'name="csrf_token" value="([^"]+)"', page.text)
        response = self.url_open('/web/login', data={
            'csrf_token': match.group(1) if match else '',
            'login': self.teacher_user.login,
            'password': self.teacher_user.login,
            'redirect': '/web', 'role': 'mobile',
        })
        self.assertIn('/gsms', response.url)

    def test_teacher_role_website_redirects_to_backend(self):
        # Chọn role=website (Web Client) -> Teacher vào thẳng backend
        # (redirect '/web' như base), không bị đẩy ra Portal /gsms.
        page = self.url_open('/web/login?role=website')
        match = re.search(r'name="csrf_token" value="([^"]+)"', page.text)
        response = self.url_open('/web/login', data={
            'csrf_token': match.group(1) if match else '',
            'login': self.teacher_user.login,
            'password': self.teacher_user.login,
            'redirect': '/web', 'role': 'website',
        })
        self.assertIn('/web', response.url)
        self.assertNotIn('/gsms', response.url)

    def test_teacher_can_access_backend_directly(self):
        # Teacher nay là Internal User (base.group_user) nên vào thẳng
        # /web được, không còn bị redirect ra /my như trước.
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/web')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('/my', response.url)

    def test_teacher_home_dashboard_loads(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(self.class_b.name, response.text)

    def test_teacher_classes_page_sees_only_assigned_class(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/classes')
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.class_a.name, response.text)
        self.assertNotIn(self.class_b.name, response.text)

    def test_teacher_cannot_open_class_detail_of_other_class(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/classes/%s' % self.class_b.id)
        self.assertEqual(response.status_code, 404)

    def test_teacher_can_open_own_class_detail(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/classes/%s' % self.class_a.id)
        self.assertEqual(response.status_code, 200)
        self.assertIn('/gsms/classes/%s/students' % self.class_a.id, response.text)

    def test_sessions_page_has_quick_attendance_modal(self):
        # Nút "+" trên trang sessions mở popup (không còn sang trang mới) —
        # modal #gsms_qa_modal render trong layout, nút trigger pre-select
        # lớp đang xem qua data-default-class-id (bổ sung 2026-08-14).
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/classes/%s/sessions' % self.class_a.id)
        self.assertEqual(response.status_code, 200)
        self.assertIn('id="gsms_qa_modal"', response.text)
        self.assertIn('data-bs-target="#gsms_qa_modal"', response.text)
        self.assertIn('data-default-class-id="%s"' % self.class_a.id, response.text)
        self.assertNotIn(self.class_b.name, response.text)

    def test_layout_renders_quick_attendance_modal_everywhere(self):
        # Modal "+" nằm trong gsms_portal.layout nên có trên mọi trang;
        # danh sách lớp trong modal vẫn bị ir.rule giới hạn theo teacher.
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms')
        self.assertEqual(response.status_code, 200)
        self.assertIn('id="gsms_qa_modal"', response.text)
        self.assertIn(self.class_a.name, response.text)
        self.assertNotIn(self.class_b.name, response.text)

    def test_attendance_save_updates_state(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        result = self.make_jsonrpc_request(
            '/gsms/attendance/%s/save' % self.instance_a.id,
            {'states': {str(self.attendance_a.id): 'absent'}},
        )
        self.assertTrue(result['ok'])
        self.attendance_a.invalidate_recordset()
        self.assertEqual(self.attendance_a.state, 'absent')

    def test_attendance_save_blocked_for_other_class_instance(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        attendance_b = self.instance_b.attendance_ids[0]
        result = self.make_jsonrpc_request(
            '/gsms/attendance/%s/save' % self.instance_b.id,
            {'states': {str(attendance_b.id): 'absent'}},
        )
        self.assertFalse(result['ok'])
        attendance_b.invalidate_recordset()
        self.assertEqual(attendance_b.state, 'present')

    def test_unauthenticated_attendance_save_raises(self):
        with self.assertRaises(JsonRpcException):
            self.make_jsonrpc_request(
                '/gsms/attendance/%s/save' % self.instance_a.id,
                {'states': {str(self.attendance_a.id): 'absent'}},
            )

    def test_quick_attendance_form_shows_only_assigned_class(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/quick-attendance')
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.class_a.name, response.text)
        self.assertNotIn(self.class_b.name, response.text)

    def test_quick_attendance_form_title_defaults_to_class_user_date(self):
        # Tiêu đề mặc định = Tên lớp + Tên user + YYMMDD (yêu cầu 2026-08-15).
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        expected = ' - '.join([
            self.class_a.name,
            self.teacher_user.name,
            fields.Date.context_today(self.env.user).strftime('%y%m%d'),
        ])
        response = self.url_open(
            '/gsms/quick-attendance?class_id=%s' % self.class_a.id
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('name="name"', response.text)
        self.assertIn('value="%s"' % expected, response.text)

    def test_quick_attendance_submit_creates_instance_and_redirects(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/quick-attendance', data={
            'class_id': str(self.class_a.id),
            'name': 'Chấm công nhanh',
            'csrf_token': http.Request.csrf_token(self),
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.student_a.name, response.text)
        instance = self.env['gsms.session.instance'].search([
            ('session_id.class_id', '=', self.class_a.id), ('name', '=', 'Chấm công nhanh'),
        ])
        self.assertEqual(len(instance), 1)

    def test_quick_attendance_submit_rejects_other_class(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/quick-attendance', data={
            'class_id': str(self.class_b.id),
            'name': 'Không được phép',
            'csrf_token': http.Request.csrf_token(self),
        })
        self.assertEqual(response.status_code, 404)

    def test_account_page_shows_teacher_name(self):
        # Hub "Cá nhân" (mục 9): tab bottom bar trỏ tới đây, hiện 2 lựa
        # chọn rõ ràng Info (sửa hồ sơ) và Đăng xuất trực tiếp.
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/account')
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.teacher_user.name, response.text)
        self.assertIn('/gsms/account/info', response.text)
        self.assertIn('/web/session/logout?redirect=/web/login', response.text)

    def test_account_info_page_shows_form(self):
        # Màn hình sửa hồ sơ (truy cập từ mục Info trên hub) — còn form,
        # không còn hub menu (Info/Đăng xuất). Navbar dropdown vẫn có
        # "Log out" chung cho toàn site nên không assert trên link đó.
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/account/info')
        self.assertEqual(response.status_code, 200)
        self.assertIn('gsms_account_form', response.text)
        self.assertIn('Full Name', response.text)
        self.assertNotIn('o_gsms_account_menu', response.text)

    def test_account_update_writes_teacher_profile_and_lang(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/account/info', data={
            'name': 'Cô Yến Mới',
            'phone': '0900000000',
            'email': 'yen@example.com',
            'lang': 'vi_VN',
            'csrf_token': http.Request.csrf_token(self),
        }, files={'avatar': ('', b'', 'application/octet-stream')})
        self.assertEqual(response.status_code, 200)
        self.teacher_profile.invalidate_recordset()
        self.assertEqual(self.teacher_profile.name, 'Cô Yến Mới')
        self.assertEqual(self.teacher_profile.phone, '0900000000')
        self.assertEqual(self.teacher_profile.email, 'yen@example.com')
        self.teacher_user.invalidate_recordset()
        self.assertEqual(self.teacher_user.lang, 'vi_VN')

    def test_messages_tab_in_navbar_after_home(self):
        # Giai đoạn 8' — tab "Messages" chèn giữa Home và Classes trong cả
        # subnav desktop lẫn bottom tab bar mobile (vị trí đã chốt
        # 2026-08-16, xem docs/giai-doan-8-nhan-tin.md mục 2).
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms')
        self.assertEqual(response.status_code, 200)
        home_pos = response.text.index('href="/gsms"')
        messages_pos = response.text.index('href="/gsms/messages"')
        classes_pos = response.text.index('href="/gsms/classes"')
        self.assertTrue(home_pos < messages_pos < classes_pos)

    def test_messages_list_empty_for_new_user(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/messages')
        self.assertEqual(response.status_code, 200)
        self.assertIn('No conversations yet.', response.text)
