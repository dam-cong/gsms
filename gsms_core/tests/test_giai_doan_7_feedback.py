# -*- coding: utf-8 -*-
from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase

from .common import GsmsTestMixin


class TestGiaiDoan7FeedbackStateMachine(TransactionCase, GsmsTestMixin):
    """State machine new -> in_progress -> resolved -> closed (+ reopen) —
    docs/giai-doan-7-gop-y-phan-anh.md mục 3."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        group_school_admin = cls.env.ref('gsms_core.group_school_admin')
        cls.school_admin_user = cls.env['res.users'].create({
            'name': 'school_admin_g7', 'login': 'school_admin_g7',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id, group_school_admin.id])],
            'company_id': cls.company.id,
            'company_ids': [(6, 0, [cls.company.id])],
        })
        cls.feedback = cls.env['gsms.feedback'].create({
            'subject': 'Chậm điểm danh', 'description': 'Buổi học thứ 5 chưa điểm danh.',
            'category': 'academic',
        })

    def test_start_moves_to_in_progress_and_assigns_current_user(self):
        self.feedback.with_user(self.school_admin_user).action_start()
        self.assertEqual(self.feedback.state, 'in_progress')
        self.assertEqual(self.feedback.assigned_user_id, self.school_admin_user)

    def test_start_from_non_new_raises(self):
        self.feedback.with_user(self.school_admin_user).action_start()
        with self.assertRaises(UserError):
            self.feedback.with_user(self.school_admin_user).action_start()

    def test_resolve_requires_in_progress(self):
        with self.assertRaises(UserError):
            self.feedback.with_user(self.school_admin_user).action_resolve()
        self.feedback.with_user(self.school_admin_user).action_start()
        self.feedback.with_user(self.school_admin_user).action_resolve()
        self.assertEqual(self.feedback.state, 'resolved')

    def test_close_requires_resolved(self):
        with self.assertRaises(UserError):
            self.feedback.with_user(self.school_admin_user).action_close()
        self.feedback.with_user(self.school_admin_user).action_start()
        self.feedback.with_user(self.school_admin_user).action_resolve()
        self.feedback.with_user(self.school_admin_user).action_close()
        self.assertEqual(self.feedback.state, 'closed')

    def test_reopen_from_resolved_or_closed(self):
        self.feedback.with_user(self.school_admin_user).action_start()
        self.feedback.with_user(self.school_admin_user).action_resolve()
        self.feedback.with_user(self.school_admin_user).action_reopen()
        self.assertEqual(self.feedback.state, 'in_progress')
        self.feedback.with_user(self.school_admin_user).action_resolve()
        self.feedback.with_user(self.school_admin_user).action_close()
        self.feedback.with_user(self.school_admin_user).action_reopen()
        self.assertEqual(self.feedback.state, 'in_progress')

    def test_reopen_from_new_raises(self):
        with self.assertRaises(UserError):
            self.feedback.with_user(self.school_admin_user).action_reopen()


class TestGiaiDoan7FeedbackCode(TransactionCase, GsmsTestMixin):
    """Mã phiếu tự sinh qua ir.sequence (TICKET-YYMMDD-STT), chốt với
    người dùng 2026-08-28 — docs/giai-doan-7-gop-y-phan-anh.md mục 11."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)

    def test_code_is_generated_with_expected_prefix_and_is_unique(self):
        today_part = fields.Date.today().strftime('%y%m%d')
        feedback1 = self.env['gsms.feedback'].create({
            'subject': 'Phiếu 1', 'description': 'Nội dung 1', 'category': 'academic',
        })
        feedback2 = self.env['gsms.feedback'].create({
            'subject': 'Phiếu 2', 'description': 'Nội dung 2', 'category': 'academic',
        })
        self.assertTrue(feedback1.code.startswith('TICKET-%s-' % today_part))
        self.assertTrue(feedback2.code.startswith('TICKET-%s-' % today_part))
        self.assertNotEqual(feedback1.code, feedback2.code)


class TestGiaiDoan7FeedbackNotifyResponsible(TransactionCase, GsmsTestMixin):
    """create() giao activity + gửi gsms.notification cho nhóm phụ trách
    theo category — docs/giai-doan-7-gop-y-phan-anh.md mục 3."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        group_school_admin = cls.env.ref('gsms_core.group_school_admin')
        group_cha_xu = cls.env.ref('gsms_core.group_cha_xu')
        cls.school_admin_user = cls.env['res.users'].create({
            'name': 'school_admin_g7_notify', 'login': 'school_admin_g7_notify',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id, group_school_admin.id])],
            'company_id': cls.company.id,
            'company_ids': [(6, 0, [cls.company.id])],
        })
        cls.cha_xu_user = cls.env['res.users'].create({
            'name': 'cha_xu_g7_notify', 'login': 'cha_xu_g7_notify',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id, group_cha_xu.id])],
            'company_id': cls.company.id,
            'company_ids': [(6, 0, [cls.company.id])],
        })

    def test_academic_feedback_notifies_school_admin(self):
        feedback = self.env['gsms.feedback'].create({
            'subject': 'Xin bổ sung tài liệu học vụ', 'description': 'Cần thêm tài liệu.',
            'category': 'academic',
        })
        activity = feedback.activity_ids.filtered(lambda a: a.user_id == self.school_admin_user)
        self.assertTrue(activity)
        notif = self.env['gsms.notification'].search([
            ('title', 'like', feedback.subject),
        ])
        self.assertTrue(notif)
        self.assertEqual(notif.state, 'sent')
        self.assertIn(self.school_admin_user.partner_id, notif._get_recipient_partners())

    def test_pastoral_feedback_notifies_cha_xu_not_school_admin(self):
        feedback = self.env['gsms.feedback'].create({
            'subject': 'Xin xưng tội', 'description': 'Mong sắp xếp giờ xưng tội.',
            'category': 'pastoral',
        })
        activity_users = feedback.activity_ids.mapped('user_id')
        self.assertIn(self.cha_xu_user, activity_users)
        self.assertNotIn(self.school_admin_user, activity_users)

    def test_no_responsible_user_in_company_skips_notification_silently(self):
        # gsms-dev là DB dev dùng chung, tích luỹ dữ liệu thật theo thời
        # gian — không thể giả định base.main_company (cls.company) không
        # có sẵn user nào thuộc group_truong_xu_doan. Dùng company mới tạo
        # riêng cho test này để đảm bảo chắc chắn không có Trưởng xứ đoàn
        # nào, đúng tinh thần "misconfigured" mà test muốn kiểm tra.
        empty_company = self.env['res.company'].create({
            'name': 'Xứ đoàn chưa có Trưởng xứ đoàn G7', 'code': 'GX03G7',
        })
        feedback = self.env['gsms.feedback'].create({
            'subject': 'Sinh hoạt xứ đoàn', 'description': 'Chưa có Trưởng xứ đoàn.',
            'category': 'youth_group', 'company_id': empty_company.id,
        })
        self.assertFalse(feedback.activity_ids)


class TestGiaiDoan7FeedbackImages(TransactionCase, GsmsTestMixin):
    """`image_ids` computed field hiển thị ảnh đính kèm trong form Admin —
    docs/giai-doan-7-gop-y-phan-anh.md mục 11."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.feedback = cls.env['gsms.feedback'].create({
            'subject': 'Có ảnh', 'description': 'Nội dung.', 'category': 'academic',
        })

    def test_image_ids_only_includes_own_image_attachments(self):
        image_attachment = self.env['ir.attachment'].create({
            'name': 'photo.png', 'res_model': 'gsms.feedback', 'res_id': self.feedback.id,
            'datas': b'ZmFrZQ==', 'mimetype': 'image/png',
        })
        self.env['ir.attachment'].create({
            'name': 'note.txt', 'res_model': 'gsms.feedback', 'res_id': self.feedback.id,
            'datas': b'ZmFrZQ==', 'mimetype': 'text/plain',
        })
        other_feedback = self.env['gsms.feedback'].create({
            'subject': 'Khác', 'description': 'Nội dung khác.', 'category': 'academic',
        })
        self.env['ir.attachment'].create({
            'name': 'other.png', 'res_model': 'gsms.feedback', 'res_id': other_feedback.id,
            'datas': b'ZmFrZQ==', 'mimetype': 'image/png',
        })
        self.assertEqual(self.feedback.image_ids, image_attachment)


class TestGiaiDoan7FeedbackRbac(TransactionCase, GsmsTestMixin):
    """ir.rule cho gsms.feedback: lọc theo category + submitter chỉ thấy
    phản ánh của mình + company isolation — docs/giai-doan-7-gop-y-phan-
    anh.md mục 4."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.other_company = cls.env['res.company'].create({
            'name': 'Xứ đoàn khác G7', 'code': 'GX02G7',
        })

        group_school_admin = cls.env.ref('gsms_core.group_school_admin')
        group_cha_xu = cls.env.ref('gsms_core.group_cha_xu')
        group_truong_xu_doan = cls.env.ref('gsms_core.group_truong_xu_doan')
        group_teacher = cls.env.ref('gsms_core.group_teacher')

        cls.school_admin_user = cls.env['res.users'].create({
            'name': 'school_admin_g7_rbac', 'login': 'school_admin_g7_rbac',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id, group_school_admin.id])],
            'company_id': cls.company.id, 'company_ids': [(6, 0, [cls.company.id])],
        })
        cls.cha_xu_user = cls.env['res.users'].create({
            'name': 'cha_xu_g7_rbac', 'login': 'cha_xu_g7_rbac',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id, group_cha_xu.id])],
            'company_id': cls.company.id, 'company_ids': [(6, 0, [cls.company.id])],
        })
        cls.truong_xu_doan_user = cls.env['res.users'].create({
            'name': 'txd_g7_rbac', 'login': 'txd_g7_rbac',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id, group_truong_xu_doan.id])],
            'company_id': cls.company.id, 'company_ids': [(6, 0, [cls.company.id])],
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_g7_rbac', 'login': 'teacher_g7_rbac',
            'group_ids': [(6, 0, [group_teacher.id])],
            'company_id': cls.company.id, 'company_ids': [(6, 0, [cls.company.id])],
        })
        cls.other_teacher_user = cls.env['res.users'].create({
            'name': 'teacher2_g7_rbac', 'login': 'teacher2_g7_rbac',
            'group_ids': [(6, 0, [group_teacher.id])],
            'company_id': cls.company.id, 'company_ids': [(6, 0, [cls.company.id])],
        })

        cls.feedback_academic = cls.env['gsms.feedback'].with_user(cls.teacher_user).create({
            'subject': 'Học vụ A', 'description': 'Nội dung A', 'category': 'academic',
        })
        cls.feedback_pastoral = cls.env['gsms.feedback'].with_user(cls.teacher_user).create({
            'subject': 'Mục vụ A', 'description': 'Nội dung B', 'category': 'pastoral',
        })
        cls.feedback_youth = cls.env['gsms.feedback'].with_user(cls.other_teacher_user).create({
            'subject': 'Xứ đoàn A', 'description': 'Nội dung C', 'category': 'youth_group',
        })

    def test_teacher_submitter_feedback_notifies_without_access_error(self):
        # Regression: create() gọi gsms.notification.action_send() —
        # notif phải được tạo qua with_user(SUPERUSER_ID), nếu không
        # gsms.notification._check_teacher_scope() hiểu nhầm đây là thông
        # báo do chính Teacher (create_uid) tự soạn cho lớp mình, và chặn
        # AccessError vì partner nhận (school_admin) không thuộc lớp của
        # Teacher.
        notif = self.env['gsms.notification'].search([
            ('title', 'like', self.feedback_academic.subject),
        ])
        self.assertTrue(notif)
        self.assertEqual(notif.state, 'sent')

    def test_school_admin_sees_academic_technical_other_not_pastoral_or_youth(self):
        found = self.env['gsms.feedback'].with_user(self.school_admin_user).search([
            ('id', 'in', (self.feedback_academic | self.feedback_pastoral | self.feedback_youth).ids),
        ])
        self.assertEqual(found, self.feedback_academic)

    def test_cha_xu_sees_only_pastoral(self):
        found = self.env['gsms.feedback'].with_user(self.cha_xu_user).search([
            ('id', 'in', (self.feedback_academic | self.feedback_pastoral | self.feedback_youth).ids),
        ])
        self.assertEqual(found, self.feedback_pastoral)

    def test_truong_xu_doan_sees_only_youth_group(self):
        found = self.env['gsms.feedback'].with_user(self.truong_xu_doan_user).search([
            ('id', 'in', (self.feedback_academic | self.feedback_pastoral | self.feedback_youth).ids),
        ])
        self.assertEqual(found, self.feedback_youth)

    def test_submitter_sees_only_own_feedback(self):
        found = self.env['gsms.feedback'].with_user(self.teacher_user).search([
            ('id', 'in', (self.feedback_academic | self.feedback_pastoral | self.feedback_youth).ids),
        ])
        self.assertEqual(found, self.feedback_academic | self.feedback_pastoral)

    def test_submitter_cannot_write_own_feedback(self):
        with self.assertRaises(AccessError):
            self.feedback_academic.with_user(self.teacher_user).write({'subject': 'Sửa lại'})

    def test_management_roles_do_not_see_other_company_feedback(self):
        other_company_teacher = self.env['res.users'].create({
            'name': 'teacher_other_company_g7', 'login': 'teacher_other_company_g7',
            'group_ids': [(6, 0, [self.env.ref('gsms_core.group_teacher').id])],
            'company_id': self.other_company.id,
            'company_ids': [(6, 0, [self.other_company.id])],
        })
        other_feedback = self.env['gsms.feedback'].with_user(other_company_teacher).create({
            'subject': 'Học vụ công ty khác', 'description': 'Nội dung khác công ty',
            'category': 'academic',
        })
        found = self.env['gsms.feedback'].with_user(self.school_admin_user).search([
            ('id', '=', other_feedback.id),
        ])
        self.assertFalse(found)
