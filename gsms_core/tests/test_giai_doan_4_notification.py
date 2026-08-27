# -*- coding: utf-8 -*-
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase

from .common import GsmsTestMixin


class TestGiaiDoan4NotificationModel(TransactionCase, GsmsTestMixin):
    """gsms.notification — model + constraint + write() khoá field sau gửi
    — docs/giai-doan-4-thong-bao.md mục 2/3."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 G4', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.klass = cls.env['gsms.class'].create({
            'name': 'Khai Tâm G4', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.student = cls.env['gsms.student'].create({
            'name': 'Học sinh G4', 'company_id': cls.company.id,
        })
        cls.parent = cls.env['res.partner'].create({'name': 'Phụ huynh G4'})
        cls.student.guardian_ids = [(4, cls.parent.id)]
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student.id, 'class_id': cls.klass.id,
        })
        cls.student_user = cls.env['res.users'].create({
            'name': 'student_g4', 'login': 'student_g4',
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_student').id])],
            'student_id': cls.student.id,
        })
        cls.teacher_profile = cls.env['gsms.teacher'].create({
            'name': 'Cô Hà G4', 'company_id': cls.company.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_g4', 'login': 'teacher_g4',
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_teacher').id])],
            'teacher_id': cls.teacher_profile.id,
        })
        cls.teacher_profile.user_id = cls.teacher_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.klass.id, 'teacher_id': cls.teacher_profile.id,
            'role': 'homeroom',
        })
        cls.cha_xu_user = cls.env['res.users'].create({
            'name': 'cha_xu_g4', 'login': 'cha_xu_g4',
            'group_ids': [(6, 0, [
                cls.env.ref('base.group_user').id,
                cls.env.ref('gsms_core.group_cha_xu').id,
            ])],
            'company_id': cls.company.id,
            'company_ids': [(6, 0, [cls.company.id])],
        })

    def _new_notification(self, **kwargs):
        vals = {
            'title': 'Thông báo G4', 'body': '<p>Nội dung G4</p>',
            'company_id': self.company.id,
        }
        vals.update(kwargs)
        return self.env['gsms.notification'].create(vals)

    def test_constraint_scope_requires_matching_field(self):
        with self.assertRaises(ValidationError):
            self._new_notification(scope='class')
        with self.assertRaises(ValidationError):
            self._new_notification(scope='level')
        with self.assertRaises(ValidationError):
            self._new_notification(scope='custom')

    def test_scope_class_ok_with_class_id(self):
        notif = self._new_notification(scope='class', class_id=self.klass.id)
        self.assertEqual(notif.state, 'draft')

    def test_write_state_without_context_raises(self):
        notif = self._new_notification()
        with self.assertRaises(UserError):
            notif.state = 'sent'

    def test_write_protected_field_after_sent_raises(self):
        notif = self._new_notification()
        notif.action_send()
        with self.assertRaises(UserError):
            notif.title = 'Đổi sau khi gửi'

    def test_write_protected_field_on_draft_ok(self):
        notif = self._new_notification()
        notif.title = 'Sửa trước khi gửi'
        self.assertEqual(notif.title, 'Sửa trước khi gửi')


class TestGiaiDoan4NotificationSend(TransactionCase, GsmsTestMixin):
    """action_send: recipients theo scope, override notify ép inbox (không
    email), đọc-chưa đọc cho Portal — docs/giai-doan-4-thong-bao.md mục
    2/8."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 G4 S', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.klass = cls.env['gsms.class'].create({
            'name': 'Khai Tâm G4 S', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.other_klass = cls.env['gsms.class'].create({
            'name': 'Rước Lễ G4 S', 'company_id': cls.company.id,
            'level_id': cls.env.ref('gsms_core.level_ruoc_le').id,
            'academic_year_id': cls.year.id,
        })
        cls.student = cls.env['gsms.student'].create({
            'name': 'Học sinh G4 S', 'company_id': cls.company.id,
        })
        cls.parent = cls.env['res.partner'].create({'name': 'Phụ huynh G4 S'})
        cls.student.guardian_ids = [(4, cls.parent.id)]
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student.id, 'class_id': cls.klass.id,
        })
        cls.student_user = cls.env['res.users'].create({
            'name': 'student_g4s', 'login': 'student_g4s',
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_student').id])],
            'student_id': cls.student.id,
        })
        cls.teacher_profile = cls.env['gsms.teacher'].create({
            'name': 'Cô Hà G4 S', 'company_id': cls.company.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_g4s', 'login': 'teacher_g4s',
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_teacher').id])],
            'teacher_id': cls.teacher_profile.id,
        })
        cls.teacher_profile.user_id = cls.teacher_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.klass.id, 'teacher_id': cls.teacher_profile.id,
            'role': 'homeroom',
        })
        cls.cha_xu_user = cls.env['res.users'].create({
            'name': 'cha_xu_g4s', 'login': 'cha_xu_g4s',
            'group_ids': [(6, 0, [
                cls.env.ref('base.group_user').id,
                cls.env.ref('gsms_core.group_cha_xu').id,
            ])],
            'company_id': cls.company.id,
            'company_ids': [(6, 0, [cls.company.id])],
        })

    def test_admin_send_company_scope_notifies_teachers_students_parents(self):
        notif = self.env['gsms.notification'].with_user(self.cha_xu_user).create({
            'title': 'Toàn trường', 'body': '<p>x</p>', 'scope': 'company',
            'company_id': self.company.id,
        })
        message = notif.with_user(self.cha_xu_user).action_send()
        self.assertEqual(notif.state, 'sent')
        self.assertTrue(notif.sent_date)
        # Teacher (giáo lý viên) + student + parent đều là recipient.
        expected = set([
            self.teacher_user.partner_id.id,
            self.student_user.partner_id.id,
            self.parent.id,
        ])
        # DB dev có sẵn dữ liệu khác trong main_company → scope='company'
        # còn trả thêm recipient; assert subset (chứa đủ người mong đợi),
        # không assert chính xác tập đầy đủ.
        self.assertTrue(expected <= set(message.partner_ids.ids))
        # Không gửi email: mail.notification type inbox cho mọi recipient.
        notifications = message.notification_ids
        self.assertEqual(len(notifications), len(set(message.partner_ids.ids)))
        self.assertTrue(all(n.notification_type == 'inbox' for n in notifications))
        # Không tạo mail.mail (không email thật).
        self.assertEqual(
            self.env['mail.mail'].search_count([
                ('model', '=', 'gsms.notification'),
            ]), 0,
        )

    def test_admin_send_class_scope_limited_to_class(self):
        notif = self.env['gsms.notification'].with_user(self.cha_xu_user).create({
            'title': 'Theo lớp', 'body': '<p>x</p>', 'scope': 'class',
            'class_id': self.klass.id, 'company_id': self.company.id,
        })
        message = notif.with_user(self.cha_xu_user).action_send()
        expected = set([
            self.teacher_user.partner_id.id,
            self.student_user.partner_id.id,
            self.parent.id,
        ])
        self.assertEqual(set(message.partner_ids.ids), expected)

    def test_teacher_send_own_class_ok(self):
        notif = self.env['gsms.notification'].with_user(self.teacher_user).create({
            'title': 'Thông báo lớp', 'body': '<p>x</p>', 'scope': 'class',
            'class_id': self.klass.id, 'company_id': self.company.id,
        })
        message = notif.with_user(self.teacher_user).action_send()
        # Teacher chỉ tới student + parent, KHÔNG tới giáo lý viên đồng nghiệp.
        expected = set([self.student_user.partner_id.id, self.parent.id])
        self.assertEqual(set(message.partner_ids.ids), expected)
        self.assertEqual(notif.state, 'sent')

    def test_teacher_cannot_send_company_scope(self):
        notif = self.env['gsms.notification'].with_user(self.teacher_user).create({
            'title': 'Phạm vi trường', 'body': '<p>x</p>', 'scope': 'company',
            'company_id': self.company.id,
        })
        with self.assertRaises(AccessError):
            notif.with_user(self.teacher_user).action_send()

    def test_teacher_cannot_send_other_class(self):
        notif = self.env['gsms.notification'].with_user(self.teacher_user).create({
            'title': 'Lớp khác', 'body': '<p>x</p>', 'scope': 'class',
            'class_id': self.other_klass.id, 'company_id': self.company.id,
        })
        with self.assertRaises(AccessError):
            notif.with_user(self.teacher_user).action_send()

    def test_teacher_custom_scope_limited_to_own_class_people(self):
        notif = self.env['gsms.notification'].with_user(self.teacher_user).create({
            'title': 'Custom', 'body': '<p>x</p>', 'scope': 'custom',
            'partner_ids': [(6, 0, [
                self.student_user.partner_id.id, self.parent.id,
            ])],
            'company_id': self.company.id,
        })
        message = notif.with_user(self.teacher_user).action_send()
        expected = set([self.student_user.partner_id.id, self.parent.id])
        self.assertEqual(set(message.partner_ids.ids), expected)

    def test_teacher_custom_scope_rejects_outside_partner(self):
        outsider = self.env['res.partner'].create({'name': 'Người ngoài'})
        notif = self.env['gsms.notification'].with_user(self.teacher_user).create({
            'title': 'Custom xấu', 'body': '<p>x</p>', 'scope': 'custom',
            'partner_ids': [(6, 0, [outsider.id])],
            'company_id': self.company.id,
        })
        with self.assertRaises(AccessError):
            notif.with_user(self.teacher_user).action_send()

    def test_send_twice_raises(self):
        notif = self.env['gsms.notification'].with_user(self.cha_xu_user).create({
            'title': 'Một lần', 'body': '<p>x</p>', 'scope': 'company',
            'company_id': self.company.id,
        })
        notif.with_user(self.cha_xu_user).action_send()
        with self.assertRaises(UserError):
            notif.with_user(self.cha_xu_user).action_send()

    def test_send_no_recipients_raises(self):
        # Lớp không có học sinh/phụ huynh/gvien → không ai nhận.
        empty_klass = self.env['gsms.class'].create({
            'name': 'Lớp trống', 'company_id': self.company.id,
            'level_id': self.level.id, 'academic_year_id': self.year.id,
        })
        notif = self.env['gsms.notification'].with_user(self.cha_xu_user).create({
            'title': 'Không ai', 'body': '<p>x</p>', 'scope': 'class',
            'class_id': empty_klass.id, 'company_id': self.company.id,
        })
        with self.assertRaises(UserError):
            notif.with_user(self.cha_xu_user).action_send()

    def test_portal_student_can_read_and_mark_read(self):
        notif = self.env['gsms.notification'].with_user(self.cha_xu_user).create({
            'title': 'Cho Portal', 'body': '<p>x</p>', 'scope': 'company',
            'company_id': self.company.id,
        })
        message = notif.with_user(self.cha_xu_user).action_send()
        notif_partner = message.notification_ids.filtered(
            lambda n: n.res_partner_id == self.student_user.partner_id
        )
        self.assertTrue(notif_partner)
        self.assertFalse(notif_partner.is_read)
        # Đánh dấu đã đọc theo đúng partner hiện tại (set_message_done chuẩn
        # của Odoo 19) — Portal gọi được qua route JSON-RPC auth='user'.
        message.with_user(self.student_user).set_message_done()
        self.assertTrue(notif_partner.is_read)
