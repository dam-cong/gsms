# -*- coding: utf-8 -*-
"""Giai đoạn 11 — route Portal (Teacher soạn bài /gsms/courses/*, Student/
Parent xem + làm quiz /student/courses/*). Trọng tâm: xác nhận cơ chế
"sudo() + domain tường minh" (không có ir.rule riêng cho group_student/
group_parent) thực sự cách ly đúng theo company/khối, và website_profile
bị chặn hoàn toàn (an toàn trẻ em)."""
from odoo import fields
from odoo.tests import HttpCase, tagged

from odoo.addons.gsms_core.tests.common import GsmsTestMixin


@tagged('-at_install', 'post_install')
class TestGiaiDoan11ElearningPortal(HttpCase, GsmsTestMixin):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env['res.company'].create({'name': 'Company A EL Portal', 'code': 'ELPA'})
        cls.company_b = cls.env['res.company'].create({'name': 'Company B EL Portal', 'code': 'ELPB'})
        cls._gsms_setup_company(cls.company_a, year_name='2024-2025 A')
        cls._gsms_setup_company(cls.company_b, year_name='2024-2025 B')

        cls.level_a = cls.env['gsms.level'].create({
            'name': 'Khối EL Portal A', 'code': 'ELPLA', 'company_id': cls.company_a.id,
        })
        cls.subject_a = cls.env['gsms.subject'].create({
            'name': 'Giáo lý EL Portal A', 'level_id': cls.level_a.id,
        })
        cls.level_b = cls.env['gsms.level'].create({
            'name': 'Khối EL Portal B', 'code': 'ELPLB', 'company_id': cls.company_b.id,
        })
        cls.subject_b = cls.env['gsms.subject'].create({
            'name': 'Giáo lý EL Portal B', 'level_id': cls.level_b.id,
        })

        group_teacher = cls.env.ref('gsms_core.group_teacher')
        group_student = cls.env.ref('gsms_core.group_student')
        group_parent = cls.env.ref('gsms_core.group_parent')

        cls.year_a = cls.env['gsms.academic.year'].search([
            ('company_id', '=', cls.company_a.id), ('is_current', '=', True),
        ], limit=1)
        cls.class_a = cls.env['gsms.class'].create({
            'name': 'Lớp EL Portal A', 'level_id': cls.level_a.id,
            'academic_year_id': cls.year_a.id, 'company_id': cls.company_a.id,
        })

        cls.teacher_profile_a = cls.env['gsms.teacher'].create({
            'name': 'GLV EL Portal A', 'company_id': cls.company_a.id,
        })
        cls.teacher_user_a = cls._create_user('teacher_elp_a', group_teacher, cls.company_a)
        cls.teacher_profile_a.user_id = cls.teacher_user_a.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.class_a.id, 'teacher_id': cls.teacher_profile_a.id,
            'role': 'homeroom',
        })

        cls.student_a = cls.env['gsms.student'].create({
            'name': 'Học sinh EL Portal A', 'company_id': cls.company_a.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_a.id, 'class_id': cls.class_a.id,
        })
        cls.student_user_a = cls._create_user('student_elp_a', group_student, cls.company_a)
        cls.student_user_a.student_id = cls.student_a.id

        cls.parent_partner_a = cls.env['res.partner'].create({
            'name': 'PH EL Portal A', 'type': 'parent', 'relationship': 'father',
        })
        cls.student_a.guardian_ids = [(4, cls.parent_partner_a.id)]
        cls.parent_user_a = cls._create_user('parent_elp_a', group_parent, cls.company_a)
        cls.parent_user_a.partner_id = cls.parent_partner_a.id

        # Khóa học công ty B đã duyệt — dùng để test cách ly company.
        cls.channel_b = cls.env['slide.channel'].sudo().create({
            'name': 'Khóa học EL Portal B', 'subject_id': cls.subject_b.id,
            'user_id': cls.env.ref('base.user_admin').id,
        })
        cls.channel_b.with_context(gsms_elearning_allow_state_write=True).sudo().write({
            'state': 'approved', 'website_published': True,
        })

        # --- Fixture riêng cho leaderboard: thêm 1 học sinh cùng lớp A
        # (để có >1 dòng xếp hạng) + 1 học sinh company B (test cách ly). ---
        cls.student_a2 = cls.env['gsms.student'].create({
            'name': 'Học sinh EL Portal A2', 'company_id': cls.company_a.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_a2.id, 'class_id': cls.class_a.id,
        })
        cls.student_user_a2 = cls._create_user('student_elp_a2', group_student, cls.company_a)
        cls.student_user_a2.student_id = cls.student_a2.id

        cls.year_b = cls.env['gsms.academic.year'].search([
            ('company_id', '=', cls.company_b.id), ('is_current', '=', True),
        ], limit=1)
        cls.class_b = cls.env['gsms.class'].create({
            'name': 'Lớp EL Portal B', 'level_id': cls.level_b.id,
            'academic_year_id': cls.year_b.id, 'company_id': cls.company_b.id,
        })
        cls.student_b = cls.env['gsms.student'].create({
            'name': 'Học sinh EL Portal B', 'company_id': cls.company_b.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_b.id, 'class_id': cls.class_b.id,
        })
        cls.student_user_b = cls._create_user('student_elp_b', group_student, cls.company_b)
        cls.student_user_b.student_id = cls.student_b.id

    @classmethod
    def _create_user(cls, login, group, company):
        return cls.env['res.users'].create({
            'name': login,
            'login': login,
            'password': login,
            'group_ids': [(6, 0, [group.id])],
            'company_id': company.id,
            'company_ids': [(6, 0, [company.id])],
        })

    # ---- Teacher soạn khóa học ----

    def test_teacher_create_course_and_submit(self):
        self.authenticate(self.teacher_user_a.login, self.teacher_user_a.login)
        resp = self.url_open('/gsms/courses/new', data={
            'csrf_token': self._get_csrf_token('/gsms/courses/new'),
            'name': 'Khóa học mới của Teacher A',
            'subject_id': str(self.subject_a.id),
        })
        self.assertEqual(resp.status_code, 200)
        channel = self.env['slide.channel'].search([
            ('name', '=', 'Khóa học mới của Teacher A'),
        ])
        self.assertTrue(channel)
        self.assertEqual(channel.user_id, self.teacher_user_a)
        self.assertEqual(channel.visibility, 'members')
        self.assertEqual(channel.state, 'draft')

        resp = self.url_open('/gsms/courses/%s/submit' % channel.id, data={
            'csrf_token': self._get_csrf_token('/gsms/courses/%s' % channel.id),
        })
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(channel.state, 'submitted')

    def test_teacher_cannot_manage_other_company_via_url(self):
        self.authenticate(self.teacher_user_a.login, self.teacher_user_a.login)
        resp = self.url_open('/gsms/courses/%s' % self.channel_b.id)
        self.assertEqual(resp.status_code, 404)

    def test_non_teacher_blocked_from_courses(self):
        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        resp = self.url_open('/gsms/courses')
        self.assertEqual(resp.status_code, 404)

    def _get_csrf_token(self, path):
        resp = self.url_open(path)
        # website=True form luôn có input hidden csrf_token trong HTML.
        import re
        match = re.search(r'name="csrf_token" value="([^"]+)"', resp.text)
        return match.group(1) if match else ''

    # ---- Student/Parent xem khóa học ----

    def test_student_does_not_see_unapproved_course(self):
        channel_a = self.env['slide.channel'].sudo().create({
            'name': 'Khóa học chưa duyệt A', 'subject_id': self.subject_a.id,
            'user_id': self.teacher_user_a.id,
        })
        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        resp = self.url_open('/student/courses')
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn('Khóa học chưa duyệt A', resp.text)
        resp = self.url_open('/student/courses/%s' % channel_a.id)
        self.assertEqual(resp.status_code, 404)

    def test_student_sees_approved_course_own_level_and_joins(self):
        channel_a = self.env['slide.channel'].sudo().create({
            'name': 'Khóa học đã duyệt A', 'subject_id': self.subject_a.id,
            'user_id': self.teacher_user_a.id,
        })
        channel_a.with_context(gsms_elearning_allow_state_write=True).sudo().write({
            'state': 'approved', 'website_published': True,
        })
        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        resp = self.url_open('/student/courses')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('Khóa học đã duyệt A', resp.text)

        resp = self.url_open('/student/courses/%s' % channel_a.id)
        self.assertEqual(resp.status_code, 200)
        membership = self.env['slide.channel.partner'].sudo().search([
            ('channel_id', '=', channel_a.id),
            ('partner_id', '=', self.student_user_a.partner_id.id),
        ])
        self.assertTrue(membership, "Student phải được tự động ghi danh (lazy-join) khi mở khóa học.")

    def test_student_cannot_access_other_company_course(self):
        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        resp = self.url_open('/student/courses/%s' % self.channel_b.id)
        self.assertEqual(resp.status_code, 404)
        resp = self.url_open('/student/courses')
        self.assertNotIn('Khóa học EL Portal B', resp.text)

    def test_parent_views_child_course_without_joining(self):
        channel_a = self.env['slide.channel'].sudo().create({
            'name': 'Khóa học đã duyệt cho PH', 'subject_id': self.subject_a.id,
            'user_id': self.teacher_user_a.id,
        })
        channel_a.with_context(gsms_elearning_allow_state_write=True).sudo().write({
            'state': 'approved', 'website_published': True,
        })
        self.authenticate(self.parent_user_a.login, self.parent_user_a.login)
        resp = self.url_open('/student/courses/%s' % channel_a.id)
        self.assertEqual(resp.status_code, 200)
        membership = self.env['slide.channel.partner'].sudo().search([
            ('channel_id', '=', channel_a.id),
            ('partner_id', '=', self.parent_user_a.partner_id.id),
        ])
        self.assertFalse(membership, "Parent không tự ghi danh hộ con.")

    # ---- Bảng xếp hạng ----

    def _grant_karma(self, user, amount, tracking_date=None):
        # KHÔNG ghi trực tiếp user.karma: write() override của
        # `gamification` (res_users.py) tự tạo THÊM 1 tracking record với
        # tracking_date=hôm nay mỗi khi karma bị ghi trực tiếp — phá test
        # reset-theo-kỳ (đã verify gặp lỗi thật). Chỉ tạo tracking record;
        # karma tự tính lại qua compute (@depends karma_tracking_ids).
        self.env['gamification.karma.tracking'].sudo().create({
            'user_id': user.id, 'old_value': user.karma, 'new_value': user.karma + amount,
            'origin_ref': 'res.users,%s' % user.id, 'reason': 'Test',
            **({'tracking_date': tracking_date} if tracking_date else {}),
        })

    def test_leaderboard_class_scope_excludes_other_company(self):
        self._grant_karma(self.student_user_a, 20)
        self._grant_karma(self.student_user_a2, 10)
        self._grant_karma(self.student_user_b, 99)

        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        resp = self.url_open('/student/leaderboard?scope=class')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(self.student_user_a2.name, resp.text)
        self.assertNotIn(self.student_user_b.name, resp.text)

    def test_leaderboard_company_scope_excludes_other_company(self):
        self._grant_karma(self.student_user_a, 20)
        self._grant_karma(self.student_user_b, 99)

        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        resp = self.url_open('/student/leaderboard?scope=company')
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn(self.student_user_b.name, resp.text)

    def test_leaderboard_resets_by_term_excludes_old_karma(self):
        term = self.env['gsms.term'].create({
            'name': 'Kỳ hiện tại', 'academic_year_id': self.year_a.id,
            'date_start': fields.Date.today(), 'date_end': fields.Date.today(),
        })
        self._grant_karma(self.student_user_a, 50, tracking_date='2020-01-01 00:00:00')

        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        resp = self.url_open('/student/leaderboard?scope=class&term_id=%s' % term.id)
        self.assertEqual(resp.status_code, 200)
        # Điểm năm 2020 nằm ngoài Kỳ hiện tại -> không được tính, bảng
        # xếp hạng rỗng. Không assertNotIn tên học sinh trực tiếp — tên
        # user đang đăng nhập luôn xuất hiện ở thanh nav trên mọi trang
        # (o_gsms_user_name), không phải chỉ trong bảng xếp hạng.
        self.assertIn('No ranking yet for this period.', resp.text)

    # ---- An toàn trẻ em: website_profile bị chặn hoàn toàn ----

    def test_website_profile_routes_blocked(self):
        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        resp = self.url_open('/profile/users')
        self.assertEqual(resp.status_code, 404)
        resp = self.url_open('/profile/user/%s' % self.student_user_a.id)
        self.assertEqual(resp.status_code, 404)
        resp = self.url_open('/profile/ranks_badges')
        self.assertEqual(resp.status_code, 404)
