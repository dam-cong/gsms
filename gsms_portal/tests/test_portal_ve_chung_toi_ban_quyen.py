# -*- coding: utf-8 -*-
"""docs/giai-doan-6-ve-chung-toi-ban-quyen.md mục 4 — Portal "Về chúng
tôi" (/gsms/about) và "Bản quyền" (/gsms/legal): 2 trang truy cập được
cho mọi vai trò Portal (Teacher/Student/Parent), hub Account hiển thị
đúng thứ tự 4 mục (Info → About Us → Copyright → Log out). Nội dung 2
trang đọc từ ir.config_parameter — super_admin chỉnh trong wizard
gsms.website.config (gsms_core)."""

from odoo import exceptions
from odoo.tests import HttpCase, tagged

from odoo.addons.gsms_core.tests.common import GsmsTestMixin


@tagged('-at_install', 'post_install')
class TestPortalVeChungToiBanQuyen(HttpCase, GsmsTestMixin):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['res.lang']._activate_lang('vi_VN')
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 G6 P', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.klass = cls.env['gsms.class'].create({
            'name': 'Khai Tâm G6 P', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })

        # Teacher.
        group_teacher = cls.env.ref('gsms_core.group_teacher')
        cls.teacher_profile = cls.env['gsms.teacher'].create({
            'name': 'Cô G6 P', 'company_id': cls.company.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_g6_p', 'login': 'teacher_g6_p',
            'password': 'teacher_g6_p',
            'group_ids': [(6, 0, [group_teacher.id])],
            'teacher_id': cls.teacher_profile.id,
        })
        cls.teacher_profile.user_id = cls.teacher_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.klass.id, 'teacher_id': cls.teacher_profile.id,
            'role': 'homeroom',
        })

        # Student.
        group_student = cls.env.ref('gsms_core.group_student')
        cls.student = cls.env['gsms.student'].create({
            'name': 'Học sinh G6 P', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student.id, 'class_id': cls.klass.id,
        })
        cls.student_user = cls.env['res.users'].create({
            'name': 'student_g6_p', 'login': 'student_g6_p',
            'password': 'student_g6_p',
            'group_ids': [(6, 0, [group_student.id])],
            'student_id': cls.student.id,
        })

        # Super admin (backend — mở wizard gsms.website.config).
        group_super_admin = cls.env.ref('gsms_core.group_super_admin')
        cls.super_admin = cls.env['res.users'].create({
            'name': 'super_admin_g6_p', 'login': 'super_admin_g6_p',
            'password': 'super_admin_g6_p',
            'group_ids': [(6, 0, [group_super_admin.id])],
        })

        # Parent.
        group_parent = cls.env.ref('gsms_core.group_parent')
        cls.parent = cls.env['res.partner'].create({'name': 'Phụ huynh G6 P'})
        cls.student.guardian_ids = [(4, cls.parent.id)]
        cls.parent_user = cls.env['res.users'].create({
            'name': 'parent_g6_p', 'login': 'parent_g6_p',
            'password': 'parent_g6_p',
            'group_ids': [(6, 0, [group_parent.id])],
            'partner_id': cls.parent.id,
        })

    # ---------- Truy cập 2 trang cho cả 3 vai trò Portal ----------

    def test_about_and_legal_reachable_for_all_roles(self):
        for user in (self.teacher_user, self.student_user, self.parent_user):
            self.authenticate(user.login, user.login)
            about = self.url_open('/gsms/about')
            self.assertEqual(about.status_code, 200, user.login)
            legal = self.url_open('/gsms/legal')
            self.assertEqual(legal.status_code, 200, user.login)

    def test_about_legal_back_button_scoped_by_role(self):
        # G10: nút quay lại của About Us / Copyright phải đưa về đúng trang
        # tài khoản theo vai trò — student/parent -> /student/account,
        # teacher -> /gsms/account (trước đây hardcode /gsms/account nên
        # student bị đưa nhầm sang trang tài khoản của Teacher).
        pages = ('/gsms/about', '/gsms/legal')
        for login, account in (('teacher_g6_p', '/gsms/account'),
                               ('student_g6_p', '/student/account'),
                               ('parent_g6_p', '/student/account')):
            self.authenticate(login, login)
            for page in pages:
                resp = self.url_open(page)
                self.assertIn(account, resp.text, '%s %s' % (login, page))
        # Student/parent không được còn dính link tài khoản Teacher.
        self.authenticate('student_g6_p', 'student_g6_p')
        for page in pages:
            resp = self.url_open(page)
            self.assertNotIn('href="/gsms/account"', resp.text, page)


    def test_about_page_shows_intro_and_developer(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/about')
        self.assertEqual(response.status_code, 200)
        # Nội dung mặc định (seed ir.config_parameter + fallback controller):
        # giới thiệu hệ thống + slogan + đơn vị phát triển.
        self.assertIn('Galilee', response.text)
        self.assertIn('Catechism School Management System', response.text)
        self.assertIn('Multi-tenant', response.text)
        self.assertIn('where faith begins to be discovered', response.text)
        self.assertIn('Developed by', response.text)

    def test_legal_page_shows_copyright_year_version_contacts(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/legal')
        self.assertEqual(response.status_code, 200)
        from odoo import fields as odoo_fields
        expected_year = str(odoo_fields.Date.context_today(self.teacher_user).year)
        self.assertIn('© %s' % expected_year, response.text)
        self.assertIn('Galilee GSMS', response.text)
        self.assertIn('All rights reserved.', response.text)
        # legal_version param rỗng (seed) -> fallback về version gsms_core.
        module = self.env['ir.module.module'].search(
            [('name', '=', 'gsms_core')], limit=1)
        self.assertIn(module.latest_version, response.text)
        self.assertIn('support@example.com', response.text)
        self.assertIn('+84 xxx xxx xxx', response.text)

    # ---------- Hub Account: 4 mục đúng thứ tự ----------

    def test_account_menu_shows_4_items_in_order(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/account')
        self.assertEqual(response.status_code, 200)
        text = response.text
        # Giới hạn phạm vi assert trong o_gsms_account_menu (layout chứa
        # thêm navbar/footer link, .index() trên toàn HTML sẽ sai thứ tự).
        start = text.index('o_gsms_account_menu')
        menu = text[start:]
        # Thứ tự: Info → About Us → Copyright → Log out.
        self.assertIn('/gsms/account/info', menu)
        self.assertIn('/gsms/about', menu)
        self.assertIn('/gsms/legal', menu)
        self.assertIn('/web/session/logout?redirect=/web/login', menu)
        self.assertLess(menu.index('/gsms/account/info'), menu.index('/gsms/about'))
        self.assertLess(menu.index('/gsms/about'), menu.index('/gsms/legal'))
        self.assertLess(menu.index('/gsms/legal'), menu.index('/web/session/logout?redirect=/web/login'))

    # ---------- i18n tiếng Việt ----------

    def test_vietnamese_translations_applied(self):
        # Phần tĩnh của 2 trang (title, label) phải hiển thị tiếng Việt
        # khi user chọn vi_VN; nội dung lấy từ ir.config_parameter hiển
        # thị nguyên bản giá trị admin nhập (không dịch — đã chốt).
        self.teacher_user.invalidate_recordset()
        self.teacher_user.sudo().write({'lang': 'vi_VN'})
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        about = self.url_open('/gsms/about')
        self.assertEqual(about.status_code, 200)
        self.assertIn('Về chúng tôi', about.text)
        legal = self.url_open('/gsms/legal')
        self.assertEqual(legal.status_code, 200)
        self.assertIn('Bản quyền', legal.text)
        self.assertIn('Bảo lưu mọi quyền', legal.text)
        self.assertIn('Phiên bản', legal.text)
        self.assertIn('Email hỗ trợ', legal.text)

    # ---------- Backend: wizard cấu hình nội dung (gsms_core) ----------

    def test_super_admin_changes_about_and_legal_content(self):
        # Super admin lưu qua wizard -> 2 trang Portal hiển thị giá trị mới.
        wizard = self.env['gsms.website.config'].sudo().create({
            'about_developer': 'Developed by Test Dev.',
            'legal_copyright_owner': 'Test Owner',
            'legal_version': 'v-test',
            'legal_support_email': 'test@gsms.local',
            'legal_hotline': '+84 999 999 999',
        })
        wizard.action_save()
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        about = self.url_open('/gsms/about')
        self.assertEqual(about.status_code, 200)
        self.assertIn('Developed by Test Dev.', about.text)
        legal = self.url_open('/gsms/legal')
        self.assertEqual(legal.status_code, 200)
        self.assertIn('Test Owner', legal.text)
        self.assertIn('v-test', legal.text)
        self.assertIn('test@gsms.local', legal.text)
        self.assertIn('+84 999 999 999', legal.text)

    def test_wizard_translated_fields_per_language(self):
        # Field translate=True: admin en_US lưu "Hello", admin vi_VN lưu
        # "Xin chào" -> portal user thấy đúng ngôn ngữ của mình.
        Wizard = self.env['gsms.website.config'].sudo()
        # Admin en_US lưu nội dung.
        Wizard.with_context(lang='en_US').create({
            'about_slogan': 'Hello World',
            'about_developer': 'Dev EN',
            'legal_copyright_owner': 'Owner EN',
        }).action_save()
        # Admin vi_VN lưu nội dung riêng.
        Wizard.with_context(lang='vi_VN').create({
            'about_slogan': 'Xin chào thế giới',
            'about_developer': 'Dev VN',
            'legal_copyright_owner': 'Chủ sở hữu VN',
        }).action_save()
        # Portal user en_US thấy nội dung EN.
        self.teacher_user.sudo().write({'lang': 'en_US'})
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        about_en = self.url_open('/gsms/about')
        self.assertEqual(about_en.status_code, 200)
        self.assertIn('Hello World', about_en.text)
        self.assertIn('Dev EN', about_en.text)
        legal_en = self.url_open('/gsms/legal')
        self.assertIn('Owner EN', legal_en.text)
        # Portal user vi_VN thấy nội dung VN.
        self.teacher_user.sudo().write({'lang': 'vi_VN'})
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        about_vi = self.url_open('/gsms/about')
        self.assertEqual(about_vi.status_code, 200)
        self.assertIn('Xin chào thế giới', about_vi.text)
        self.assertIn('Dev VN', about_vi.text)
        legal_vi = self.url_open('/gsms/legal')
        self.assertIn('Chủ sở hữu VN', legal_vi.text)

    def test_wizard_denied_to_portal_user(self):
        # Portal user không có quyền CRUD trên gsms.website.config (access
        # chỉ cho group_super_admin — ir.model.access.csv).
        with self.assertRaises(exceptions.AccessError):
            self.env['gsms.website.config'].with_user(
                self.teacher_user).check_access('create')

    def test_legal_version_falls_back_to_module_version(self):
        # legal_version param rỗng -> trang hiển thị version gsms_core.
        self.env['ir.config_parameter'].sudo().set_param(
            'gsms.website.legal_version', '')
        module = self.env['ir.module.module'].search(
            [('name', '=', 'gsms_core')], limit=1)
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        legal = self.url_open('/gsms/legal')
        self.assertEqual(legal.status_code, 200)
        self.assertIn(module.latest_version, legal.text)
