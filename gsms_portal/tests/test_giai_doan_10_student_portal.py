# -*- coding: utf-8 -*-
import re

from odoo import http
from odoo.tests import HttpCase, tagged

from odoo.addons.gsms_core.tests.common import GsmsTestMixin


@tagged('-at_install', 'post_install')
class TestGiaiDoan10StudentPortal(HttpCase, GsmsTestMixin):
    """docs/giai-doan-10-portal-hoc-sinh-phu-huynh.md — Portal Học sinh &
    Phụ huynh (/student/*): bước chọn vai trò + redirect sau đăng nhập
    (/web/login), child switcher nhiều con, scope ir.rule, học bạ chỉ hiện
    đã duyệt, chặn route ghi Teacher, không regression /gsms/notifications."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company, year_name='2026-2027 G10 P')
        cls.year = cls.env['gsms.academic.year'].search([
            ('company_id', '=', cls.company.id), ('is_current', '=', True),
        ], limit=1)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year2 = cls.env['gsms.academic.year'].create({
            'name': '2027-2028 G10 P', 'company_id': cls.company.id,
            'date_start': '2027-09-01', 'date_end': '2028-06-30',
        })
        cls.term = cls.env['gsms.term'].create({
            'name': 'Học kỳ 1 G10', 'academic_year_id': cls.year.id,
            'date_start': '2026-09-01', 'date_end': '2027-01-31',
        })

        # Lớp A (có học sinh student_a) và lớp B (có student_b).
        cls.klass_a = cls.env['gsms.class'].create({
            'name': 'Lớp A G10', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.klass_b = cls.env['gsms.class'].create({
            'name': 'Lớp B G10', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })

        cls.student_a = cls.env['gsms.student'].create({
            'name': 'Em Học Sinh A', 'company_id': cls.company.id,
        })
        cls.student_b = cls.env['gsms.student'].create({
            'name': 'Em Học Sinh B', 'company_id': cls.company.id,
        })
        # student_c KHÔNG phải con của parent — để kiểm tra scope ir.rule.
        cls.student_c = cls.env['gsms.student'].create({
            'name': 'Em Ngoài Phạm Vi', 'company_id': cls.company.id,
        })
        for stud, klass in (
            (cls.student_a, cls.klass_a),
            (cls.student_b, cls.klass_b),
            (cls.student_c, cls.klass_b),
        ):
            cls.env['gsms.enrollment'].create({
                'student_id': stud.id, 'class_id': klass.id,
            })

        # Subject + session riêng từng lớp (để test scope schedule).
        cls.subject_a = cls.env['gsms.subject'].create({
            'name': 'Kinh Thánh A', 'level_id': cls.level.id,
        })
        cls.subject_b = cls.env['gsms.subject'].create({
            'name': 'Kinh Thánh B', 'level_id': cls.level.id,
        })
        cls.env['gsms.session'].create({
            'class_id': cls.klass_a.id, 'subject_id': cls.subject_a.id,
            'weekday': 'mon', 'time_start': 8.0, 'term_id': cls.term.id,
        })
        cls.env['gsms.session'].create({
            'class_id': cls.klass_b.id, 'subject_id': cls.subject_b.id,
            'weekday': 'tue', 'time_start': 9.0, 'term_id': cls.term.id,
        })

        # Score riêng từng học sinh (để test scope điểm).
        cls.env['gsms.grade'].create({
            'student_id': cls.student_a.id, 'class_id': cls.klass_a.id,
            'subject_id': cls.subject_a.id, 'term_id': cls.term.id,
            'score': 8.5,
        })
        cls.env['gsms.grade'].create({
            'student_id': cls.student_b.id, 'class_id': cls.klass_b.id,
            'subject_id': cls.subject_b.id, 'term_id': cls.term.id,
            'score': 6.0,
        })

        # Học bạ: student_a có 1 card ĐÃ duyệt ở year + 1 card NHÁP ở year2.
        cls.card_approved = cls.env['gsms.report.card'].create({
            'student_id': cls.student_a.id, 'class_id': cls.klass_a.id,
            'academic_year_id': cls.year.id,
        })
        cls.card_approved.with_context(
            gsms_report_card_allow_state_write=True,
        ).state = 'approved'
        cls.card_draft = cls.env['gsms.report.card'].create({
            'student_id': cls.student_a.id, 'class_id': cls.klass_a.id,
            'academic_year_id': cls.year2.id,
        })

        # Student user (chỉ thấy chính mình).
        cls.student_user = cls.env['res.users'].create({
            'name': 'student_g10_p', 'login': 'student_g10_p',
            'password': 'student_g10_p',
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_student').id])],
            'student_id': cls.student_a.id,
        })

        # Parent (phụ huynh) là partner guardian của student_a và student_b
        # (nhiều con) — dùng chung partner với res.users (ir.rule parent lọc
        # theo user.partner_id.id nằm trong guardian_ids).
        cls.parent_partner = cls.env['res.partner'].create({'name': 'Chị Phụ Huynh'})
        cls.student_a.guardian_ids = [(4, cls.parent_partner.id)]
        cls.student_b.guardian_ids = [(4, cls.parent_partner.id)]
        cls.parent_user = cls.env['res.users'].create({
            'name': 'parent_g10_p', 'login': 'parent_g10_p',
            'password': 'parent_g10_p',
            'partner_id': cls.parent_partner.id,
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_parent').id])],
        })

        # Teacher (dùng để test chặn route /student).
        cls.teacher_profile = cls.env['gsms.teacher'].create({
            'name': 'Cô Thầy G10', 'company_id': cls.company.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_g10_p', 'login': 'teacher_g10_p',
            'password': 'teacher_g10_p',
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_teacher').id])],
            'teacher_id': cls.teacher_profile.id,
        })
        cls.teacher_profile.user_id = cls.teacher_user.id

    def _login_form(self, role, login, password):
        # GET trang login (đã chọn role -> form hiện) để lấy csrf, rồi POST
        # kèm role trong hidden input — test nhánh redirect của web_login.
        page = self.url_open('/web/login?role=%s' % role)
        match = re.search(r'name="csrf_token" value="([^"]+)"', page.text)
        return self.url_open('/web/login', data={
            'csrf_token': match.group(1) if match else '',
            'login': login, 'password': password,
            'redirect': '/web', 'role': role,
        })

    # ---------- Bước chọn vai trò + redirect sau đăng nhập ----------

    def test_login_student_role_redirects_to_student_portal(self):
        resp = self._login_form('parent_student', 'student_g10_p', 'student_g10_p')
        # Redirect tới /student (portal student home).
        self.assertIn('/student', resp.url)
        self.assertIn('data-role="switch-child"', resp.text)

    def test_login_wrong_role_signals_mismatch(self):
        # Tài khoản học sinh nhưng chọn vai trò Website (Admin/Teacher) ->
        # role_mismatch và KHÔNG tự chuyển sang vai trò thật (session bị
        # đăng xuất).
        resp = self._login_form('website', 'student_g10_p', 'student_g10_p')
        self.assertIn('role_mismatch', resp.url)
        # Session không được đăng nhập: truy cập /student phải văng về login.
        home = self.url_open('/student')
        self.assertIn('/web/login', home.url)

    def test_login_mobile_role_with_student_account_mismatch(self):
        resp = self._login_form('mobile', 'student_g10_p', 'student_g10_p')
        self.assertIn('role_mismatch', resp.url)

    def test_login_page_shows_role_selector_when_no_role(self):
        page = self.url_open('/web/login')
        self.assertIn('Choose your role to continue.', page.text)
        self.assertIn('/web/login?role=website', page.text)
        self.assertIn('/web/login?role=parent_student', page.text)

    # ---------- Student: chỉ thấy hồ sơ của mình ----------

    def test_student_sees_own_profile_only(self):
        self.authenticate(self.student_user.login, self.student_user.login)
        resp = self.url_open('/student')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(self.student_a.name, resp.text)
        self.assertNotIn(self.student_b.name, resp.text)
        # Không lọt học sinh ngoài phạm vi.
        self.assertNotIn(self.student_c.name, resp.text)

    def test_student_cannot_inject_other_student_id(self):
        self.authenticate(self.student_user.login, self.student_user.login)
        # dù truyền ?student_id=student_b, ir.rule chặn -> vẫn thấy mình.
        resp = self.url_open('/student?student_id=%s' % self.student_b.id)
        self.assertIn(self.student_a.name, resp.text)
        self.assertNotIn(self.student_b.name, resp.text)

    def test_student_schedule_scoped_to_own_class(self):
        self.authenticate(self.student_user.login, self.student_user.login)
        resp = self.url_open('/student/schedule')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(self.subject_a.name, resp.text)
        self.assertNotIn(self.subject_b.name, resp.text)

    def test_student_grades_and_report_card_only_approved(self):
        self.authenticate(self.student_user.login, self.student_user.login)
        grades = self.url_open('/student/grades')
        self.assertIn(self.subject_a.name, grades.text)
        self.assertIn('8.5', grades.text)
        cards = self.url_open('/student/report-card')
        self.assertIn(self.year.name, cards.text)
        # Chỉ card ĐÃ duyệt hiện; card nháp năm sau không hiện.
        self.assertNotIn(self.year2.name, cards.text)

    # ---------- Parent: child switcher nhiều con + scope theo con ----------

    def test_parent_sees_child_selector_with_two_children(self):
        self.authenticate(self.parent_user.login, self.parent_user.login)
        resp = self.url_open('/student')
        self.assertIn('Choose a profile', resp.text)
        self.assertIn(self.student_a.name, resp.text)
        self.assertIn(self.student_b.name, resp.text)
        # Con ngoài phạm vi không xuất hiện.
        self.assertNotIn(self.student_c.name, resp.text)

    def test_parent_scope_follows_selected_child(self):
        self.authenticate(self.parent_user.login, self.parent_user.login)
        # Chọn con student_b -> schedule chỉ của lớp B.
        combo = self.url_open('/student/schedule?student_id=%s' % self.student_b.id)
        self.assertIn(self.subject_b.name, combo.text)
        self.assertNotIn(self.subject_a.name, combo.text)

    def test_parent_can_switch_back_to_child_selector(self):
        self.authenticate(self.parent_user.login, self.parent_user.login)
        # ?reset=1 xoá lựa chọn trong session -> quay lại khối chọn con.
        resp = self.url_open('/student?reset=1')
        self.assertIn('Choose a profile', resp.text)

    # ---------- Chặn route Teacher / phải đúng vai trò ----------

    def test_student_blocked_from_teacher_mutation_route(self):
        self.authenticate(self.student_user.login, self.student_user.login)
        resp = self.url_open('/gsms/notifications/new')
        self.assertEqual(resp.status_code, 404)

    def test_teacher_cannot_access_student_portal(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        resp = self.url_open('/student')
        self.assertEqual(resp.status_code, 404)

    def test_student_notifications_no_regression(self):
        self.authenticate(self.student_user.login, self.student_user.login)
        resp = self.url_open('/gsms/notifications')
        self.assertEqual(resp.status_code, 200)

    # ---------- Tài khoản: hub + trang Info (giống Teacher) ----------

    def test_account_hub_shows_menu_without_lang_form(self):
        self.authenticate(self.parent_user.login, self.parent_user.login)
        resp = self.url_open('/student/account')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('/student/account/info', resp.text)
        self.assertIn('About Us', resp.text)
        # Form sửa ngôn ngữ đã chuyển hết vào trang Info — không còn ở hub.
        self.assertNotIn('name="lang"', resp.text)

    def test_account_info_shows_form_for_student_and_parent(self):
        for user in (self.student_user, self.parent_user):
            with self.subTest(user=user.login):
                self.authenticate(user.login, user.login)
                resp = self.url_open('/student/account/info')
                self.assertEqual(resp.status_code, 200)
                self.assertIn('Full Name', resp.text)
                self.assertIn('name="phone"', resp.text)
                self.assertIn('name="email"', resp.text)
                self.assertIn('name="lang"', resp.text)
                self.assertIn(user.login, resp.text)

    def test_account_info_updates_partner_and_lang(self):
        self.authenticate(self.parent_user.login, self.parent_user.login)
        resp = self.url_open('/student/account/info', data={
            'name': 'Chị Phụ Huynh Mới',
            'phone': '0900000111',
            'email': 'me@example.com',
            'lang': 'vi_VN',
            'csrf_token': http.Request.csrf_token(self),
        })
        # Chỉ ghi res.partner của chính parent — không đụng gsms.student.
        self.assertEqual(resp.status_code, 200)
        self.parent_partner.invalidate_recordset()
        self.assertEqual(self.parent_partner.name, 'Chị Phụ Huynh Mới')
        self.assertEqual(self.parent_partner.phone, '0900000111')
        self.assertEqual(self.parent_partner.email, 'me@example.com')
        self.parent_user.invalidate_recordset()
        self.assertEqual(self.parent_user.lang, 'vi_VN')

    def test_teacher_cannot_access_student_account_info(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        resp = self.url_open('/student/account/info')
        self.assertEqual(resp.status_code, 404)
