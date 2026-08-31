# -*- coding: utf-8 -*-
"""docs/giai-doan-13-yeu-cau-sua-ho-so-hoc-sinh.md — gsms.student.edit.request:
validate whitelist, scope tạo/duyệt theo ir.rule, áp dụng thay đổi bằng
sudo() khi approve, bắt buộc feedback khi reject."""
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase

from .common import GsmsTestMixin


class TestGiaiDoan13StudentEditRequest(TransactionCase, GsmsTestMixin):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company, year_name='2026-2027 G13')
        cls.year = cls.env['gsms.academic.year'].search([
            ('company_id', '=', cls.company.id), ('is_current', '=', True),
        ], limit=1)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')

        cls.class_a = cls.env['gsms.class'].create({
            'name': 'Lớp A G13', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.class_b = cls.env['gsms.class'].create({
            'name': 'Lớp B G13', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })

        cls.student_a = cls.env['gsms.student'].create({
            'name': 'Em A G13', 'company_id': cls.company.id,
            'address': 'Địa chỉ cũ',
        })
        cls.student_b = cls.env['gsms.student'].create({
            'name': 'Em B G13', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_a.id, 'class_id': cls.class_a.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_b.id, 'class_id': cls.class_b.id,
        })

        cls.teacher_a_profile = cls.env['gsms.teacher'].create({
            'name': 'GLV A G13', 'company_id': cls.company.id,
        })
        cls.teacher_a_user = cls.env['res.users'].create({
            'name': 'teacher_a_g13', 'login': 'teacher_a_g13',
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_teacher').id])],
            'teacher_id': cls.teacher_a_profile.id,
            'company_id': cls.company.id, 'company_ids': [(6, 0, [cls.company.id])],
        })
        cls.teacher_a_profile.user_id = cls.teacher_a_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.class_a.id, 'teacher_id': cls.teacher_a_profile.id,
            'role': 'homeroom',
        })

        cls.teacher_b_profile = cls.env['gsms.teacher'].create({
            'name': 'GLV B G13', 'company_id': cls.company.id,
        })
        cls.teacher_b_user = cls.env['res.users'].create({
            'name': 'teacher_b_g13', 'login': 'teacher_b_g13',
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_teacher').id])],
            'teacher_id': cls.teacher_b_profile.id,
            'company_id': cls.company.id, 'company_ids': [(6, 0, [cls.company.id])],
        })
        cls.teacher_b_profile.user_id = cls.teacher_b_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.class_b.id, 'teacher_id': cls.teacher_b_profile.id,
            'role': 'homeroom',
        })

        cls.truong_xu_doan_user = cls.env['res.users'].create({
            'name': 'txd_g13', 'login': 'txd_g13',
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_truong_xu_doan').id])],
            'company_id': cls.company.id, 'company_ids': [(6, 0, [cls.company.id])],
        })

        cls.parent_partner = cls.env['res.partner'].create({'name': 'Phụ huynh A G13'})
        cls.student_a.guardian_ids = [(4, cls.parent_partner.id)]
        cls.parent_user = cls.env['res.users'].create({
            'name': 'parent_a_g13', 'login': 'parent_a_g13',
            'partner_id': cls.parent_partner.id,
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_parent').id])],
        })

    def _create_request(self, user, student, changes, note=''):
        return self.env['gsms.student.edit.request'].with_user(user).create({
            'student_id': student.id, 'requested_changes': changes, 'note': note,
        })

    def test_parent_can_create_request_for_own_child(self):
        req = self._create_request(
            self.parent_user, self.student_a, {'address': 'Địa chỉ mới'},
        )
        self.assertEqual(req.state, 'submitted')
        self.assertEqual(req.requested_changes, {'address': 'Địa chỉ mới'})
        self.assertEqual(req.requested_by_id, self.parent_partner)

    def test_parent_cannot_create_request_for_other_child(self):
        with self.assertRaises(AccessError):
            self._create_request(
                self.parent_user, self.student_b, {'address': 'X'},
            )

    def test_create_rejects_field_outside_whitelist(self):
        with self.assertRaises(UserError):
            self._create_request(self.parent_user, self.student_a, {'mshs': '000999'})

    def test_create_rejects_empty_changes(self):
        with self.assertRaises(UserError):
            self._create_request(self.parent_user, self.student_a, {})

    def test_create_rejects_no_actual_change_detected(self):
        # 'sacraments' rỗng/không hợp lệ + không có field nào khác -> "No
        # valid changes were detected." (khác message với dict rỗng ở trên).
        with self.assertRaises(UserError):
            self._create_request(self.parent_user, self.student_a, {'sacraments': []})

    def test_cannot_write_after_submit_outside_action(self):
        req = self._create_request(
            self.parent_user, self.student_a, {'address': 'Địa chỉ mới'},
        )
        with self.assertRaises(UserError):
            req.with_user(self.parent_user).write({'note': 'sửa lại'})
        with self.assertRaises(UserError):
            req.with_user(self.parent_user).write({'state': 'approved'})

    def test_non_homeroom_teacher_cannot_approve(self):
        req = self._create_request(
            self.parent_user, self.student_a, {'address': 'Địa chỉ mới'},
        )
        with self.assertRaises(AccessError):
            req.with_user(self.teacher_b_user).action_approve()

    def test_homeroom_teacher_approve_applies_changes_and_notifies(self):
        req = self._create_request(
            self.parent_user, self.student_a, {'address': 'Địa chỉ mới'},
        )
        req.with_user(self.teacher_a_user).action_approve()
        self.assertEqual(req.state, 'approved')
        self.assertEqual(req.approver_id, self.teacher_a_user)
        self.assertTrue(req.approval_date)
        self.assertEqual(self.student_a.address, 'Địa chỉ mới')
        notif = self.env['gsms.notification'].search([
            ('title', 'like', self.student_a.name),
        ])
        self.assertTrue(notif)
        self.assertIn(self.parent_partner, notif._get_recipient_partners())

    def test_truong_xu_doan_can_approve_any_class(self):
        req = self._create_request(
            self.parent_user, self.student_a, {'address': 'Địa chỉ mới TXĐ'},
        )
        req.with_user(self.truong_xu_doan_user).action_approve()
        self.assertEqual(req.state, 'approved')
        self.assertEqual(self.student_a.address, 'Địa chỉ mới TXĐ')

    def test_approve_applies_sacrament_changes(self):
        req = self._create_request(
            self.parent_user, self.student_a,
            {'sacraments': [{
                'sacrament_type': 'baptism', 'state': 'done',
                'date': '2020-01-01', 'parish': 'Giáo xứ Test',
            }]},
        )
        req.with_user(self.teacher_a_user).action_approve()
        line = self.student_a.sacrament_ids.filtered(lambda s: s.sacrament_type == 'baptism')
        self.assertTrue(line)
        self.assertEqual(line.state, 'done')
        self.assertEqual(line.parish, 'Giáo xứ Test')

    def test_cannot_approve_twice(self):
        req = self._create_request(
            self.parent_user, self.student_a, {'address': 'Địa chỉ mới'},
        )
        req.with_user(self.teacher_a_user).action_approve()
        with self.assertRaises(UserError):
            req.with_user(self.teacher_a_user).action_approve()

    def test_reject_requires_feedback(self):
        req = self._create_request(
            self.parent_user, self.student_a, {'address': 'Địa chỉ mới'},
        )
        with self.assertRaises(UserError):
            req.with_user(self.teacher_a_user).action_reject(feedback='')

    def test_reject_with_feedback_notifies_parent(self):
        req = self._create_request(
            self.parent_user, self.student_a, {'address': 'Địa chỉ mới'},
        )
        req.with_user(self.teacher_a_user).action_reject(feedback='Thiếu giấy tờ chứng minh')
        self.assertEqual(req.state, 'rejected')
        self.assertEqual(req.feedback, 'Thiếu giấy tờ chứng minh')
        self.assertEqual(self.student_a.address, 'Địa chỉ cũ')
        notif = self.env['gsms.notification'].search([
            ('title', 'like', self.student_a.name),
        ])
        self.assertTrue(notif)
