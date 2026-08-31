# -*- coding: utf-8 -*-
"""Giai đoạn 11 — model/security layer của slide.channel/slide.slide.

Xem docs/giai-doan-11-elearning-gamification.md (kiến trúc) — quan
trọng nhất: rule combination OR giữa ir.rule mới thêm và
rule_slide_channel_visibility_signed_in_user gốc của website_slides
không được làm rò rỉ dữ liệu chéo company/chéo giáo viên, đồng thời vẫn
phải cho Teacher đọc được khóa học nháp của chính mình và School
Admin/Cha xứ đọc được khóa học chờ duyệt.
"""
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase

from odoo.addons.gsms_core.tests.common import GsmsTestMixin


class TestGiaiDoan11ElearningCore(TransactionCase, GsmsTestMixin):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env['res.company'].create({'name': 'Company A EL', 'code': 'ELCA'})
        cls.company_b = cls.env['res.company'].create({'name': 'Company B EL', 'code': 'ELCB'})
        cls._gsms_setup_company(cls.company_a, year_name='2024-2025 A')
        cls._gsms_setup_company(cls.company_b, year_name='2024-2025 B')

        cls.level_a = cls.env['gsms.level'].create({
            'name': 'Khối EL A', 'code': 'ELA', 'company_id': cls.company_a.id,
        })
        cls.subject_a = cls.env['gsms.subject'].create({
            'name': 'Giáo lý EL A', 'level_id': cls.level_a.id,
        })
        cls.level_b = cls.env['gsms.level'].create({
            'name': 'Khối EL B', 'code': 'ELB', 'company_id': cls.company_b.id,
        })
        cls.subject_b = cls.env['gsms.subject'].create({
            'name': 'Giáo lý EL B', 'level_id': cls.level_b.id,
        })

        group_teacher = cls.env.ref('gsms_core.group_teacher')
        group_school_admin = cls.env.ref('gsms_core.group_school_admin')

        cls.teacher_profile_a = cls.env['gsms.teacher'].create({
            'name': 'GLV A', 'company_id': cls.company_a.id,
        })
        cls.teacher_user_a = cls._create_user('teacher_a_el', group_teacher, cls.company_a)
        cls.teacher_profile_a.user_id = cls.teacher_user_a.id

        cls.teacher_profile_a2 = cls.env['gsms.teacher'].create({
            'name': 'GLV A2', 'company_id': cls.company_a.id,
        })
        cls.teacher_user_a2 = cls._create_user('teacher_a2_el', group_teacher, cls.company_a)
        cls.teacher_profile_a2.user_id = cls.teacher_user_a2.id

        cls.school_admin_a = cls._create_user('school_admin_el_a', group_school_admin, cls.company_a)
        cls.school_admin_b = cls._create_user('school_admin_el_b', group_school_admin, cls.company_b)

        # website_slides.create() tự thêm creator vào channel_partner_ids
        # (field group-restricted cho group_website_slides_officer) —
        # Teacher không thuộc group đó nên không thể create() trần; route
        # Portal thật sẽ check has_group('gsms_core.group_teacher') rồi
        # sudo().create() (đúng pattern "check trước, sudo() sau" dùng
        # xuyên suốt gsms_website.py) — mô phỏng lại đúng cách đó ở đây.
        cls.channel = cls.env['slide.channel'].sudo().create({
            'name': 'Khóa học EL A',
            'subject_id': cls.subject_a.id,
            'user_id': cls.teacher_user_a.id,
        })

    @classmethod
    def _create_user(cls, login, group, company):
        return cls.env['res.users'].create({
            'name': login,
            'login': login,
            'password': 'test',
            'group_ids': [(6, 0, [group.id])],
            'company_id': company.id,
            'company_ids': [(6, 0, [company.id])],
        })

    # ---- company_id / visibility luôn bị ép ----

    def test_company_id_follows_subject_level(self):
        self.assertEqual(self.channel.company_id, self.company_a)

    def test_visibility_always_forced_to_members(self):
        # Kể cả khi truyền visibility khác lúc tạo, vẫn phải bị ép về
        # 'members' + enroll tự compute thành 'invite' (constraint SQL
        # _check_enroll của website_slides).
        channel = self.env['slide.channel'].sudo().create({
            'name': 'Khóa học ép visibility',
            'subject_id': self.subject_a.id,
            'user_id': self.teacher_user_a.id,
            'visibility': 'public',
        })
        self.assertEqual(channel.visibility, 'members')
        self.assertEqual(channel.enroll, 'invite')

    def test_write_cannot_change_visibility(self):
        self.channel.with_user(self.teacher_user_a).write({'visibility': 'connected'})
        self.assertEqual(self.channel.visibility, 'members')

    # ---- state machine guard ----

    def test_direct_state_write_blocked(self):
        with self.assertRaises(UserError):
            self.channel.with_user(self.teacher_user_a).write({'state': 'approved'})

    def test_submit_approve_flow(self):
        self.channel.with_user(self.teacher_user_a).action_submit()
        self.assertEqual(self.channel.state, 'submitted')
        self.assertTrue(self.channel.activity_ids)

        self.channel.with_user(self.school_admin_a).action_approve()
        self.assertEqual(self.channel.state, 'approved')
        self.assertTrue(self.channel.website_published)
        self.assertFalse(self.channel.activity_ids)

    def test_reject_flow(self):
        self.channel.with_user(self.teacher_user_a).action_submit()
        self.channel.with_user(self.school_admin_a).action_reject()
        self.assertEqual(self.channel.state, 'rejected')
        self.assertFalse(self.channel.website_published)

    def test_non_approver_cannot_approve(self):
        self.channel.with_user(self.teacher_user_a).action_submit()
        with self.assertRaises(AccessError):
            self.channel.with_user(self.teacher_user_a).action_approve()

    def test_cannot_submit_twice(self):
        self.channel.with_user(self.teacher_user_a).action_submit()
        with self.assertRaises(UserError):
            self.channel.with_user(self.teacher_user_a).action_submit()

    # ---- RBAC: teacher chỉ quản own course, management theo company ----

    def test_teacher_does_not_see_other_teacher_course(self):
        found = self.env['slide.channel'].with_user(self.teacher_user_a2).search([
            ('id', '=', self.channel.id),
        ])
        self.assertFalse(found)
        with self.assertRaises(AccessError):
            self.channel.with_user(self.teacher_user_a2).read(['name'])

    def test_teacher_cannot_write_other_teacher_course(self):
        with self.assertRaises(AccessError):
            self.channel.with_user(self.teacher_user_a2).write({'description': 'x'})

    def test_management_sees_draft_course_own_company(self):
        # School Admin phải đọc được khóa học DRAFT (chưa
        # website_published) để duyệt — không dựa vào rule gốc của
        # website_slides (yêu cầu website_published=True).
        found = self.channel.with_user(self.school_admin_a).read(['name', 'state'])
        self.assertTrue(found)

    def test_management_other_company_cannot_read(self):
        with self.assertRaises(AccessError):
            self.channel.with_user(self.school_admin_b).read(['name'])

    def test_management_other_company_not_in_search(self):
        found = self.env['slide.channel'].with_user(self.school_admin_b).search([
            ('id', '=', self.channel.id),
        ])
        self.assertFalse(found)
