# -*- coding: utf-8 -*-
"""docs/giai-doan-13-yeu-cau-sua-ho-so-hoc-sinh.md — route Portal:
/student/profile/edit (Phụ huynh nộp), /gsms/student-edit-requests
(GLV/Trưởng xứ đoàn duyệt/từ chối), scope theo ir.rule end-to-end qua
HTTP thật (không chỉ unit test model)."""
from odoo import http
from odoo.tests import HttpCase, tagged

from odoo.addons.gsms_core.tests.common import GsmsTestMixin


@tagged('-at_install', 'post_install')
class TestGiaiDoan13StudentEditRequestPortal(HttpCase, GsmsTestMixin):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company, year_name='2026-2027 G13 P')
        cls.year = cls.env['gsms.academic.year'].search([
            ('company_id', '=', cls.company.id), ('is_current', '=', True),
        ], limit=1)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')

        cls.class_a = cls.env['gsms.class'].create({
            'name': 'Lớp A G13 P', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.class_b = cls.env['gsms.class'].create({
            'name': 'Lớp B G13 P', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })

        cls.student_a = cls.env['gsms.student'].create({
            'name': 'Em A G13 P', 'company_id': cls.company.id,
            'address': 'Địa chỉ cũ',
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_a.id, 'class_id': cls.class_a.id,
        })

        cls.teacher_a_profile = cls.env['gsms.teacher'].create({
            'name': 'GLV A G13 P', 'company_id': cls.company.id,
        })
        cls.teacher_a_user = cls.env['res.users'].create({
            'name': 'teacher_a_g13p', 'login': 'teacher_a_g13p',
            'password': 'teacher_a_g13p',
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
            'name': 'GLV B G13 P', 'company_id': cls.company.id,
        })
        cls.teacher_b_user = cls.env['res.users'].create({
            'name': 'teacher_b_g13p', 'login': 'teacher_b_g13p',
            'password': 'teacher_b_g13p',
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_teacher').id])],
            'teacher_id': cls.teacher_b_profile.id,
            'company_id': cls.company.id, 'company_ids': [(6, 0, [cls.company.id])],
        })
        cls.teacher_b_profile.user_id = cls.teacher_b_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.class_b.id, 'teacher_id': cls.teacher_b_profile.id,
            'role': 'homeroom',
        })

        cls.parent_partner = cls.env['res.partner'].create({'name': 'Phụ huynh A G13 P'})
        cls.student_a.guardian_ids = [(4, cls.parent_partner.id)]
        cls.parent_user = cls.env['res.users'].create({
            'name': 'parent_a_g13p', 'login': 'parent_a_g13p',
            'password': 'parent_a_g13p',
            'partner_id': cls.parent_partner.id,
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_parent').id])],
        })

        cls.student_user = cls.env['res.users'].create({
            'name': 'student_a_g13p', 'login': 'student_a_g13p',
            'password': 'student_a_g13p',
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_student').id])],
            'student_id': cls.student_a.id,
        })

    def test_student_cannot_access_profile_edit(self):
        self.authenticate(self.student_user.login, self.student_user.login)
        resp = self.url_open('/student/profile/edit')
        self.assertEqual(resp.status_code, 404)

    def test_parent_get_profile_edit_shows_current_values(self):
        self.authenticate(self.parent_user.login, self.parent_user.login)
        resp = self.url_open('/student/profile/edit')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('>Địa chỉ cũ</textarea>', resp.text)

    def test_parent_submit_creates_edit_request(self):
        self.authenticate(self.parent_user.login, self.parent_user.login)
        resp = self.url_open('/student/profile/edit', data={
            'address': 'Địa chỉ mới HTTP',
            'csrf_token': http.Request.csrf_token(self),
        })
        self.assertEqual(resp.status_code, 200)
        req = self.env['gsms.student.edit.request'].search([
            ('student_id', '=', self.student_a.id),
        ])
        self.assertTrue(req)
        self.assertEqual(req.requested_changes.get('address'), 'Địa chỉ mới HTTP')
        self.assertEqual(req.state, 'submitted')

    def test_parent_submit_no_changes_shows_error(self):
        self.authenticate(self.parent_user.login, self.parent_user.login)
        resp = self.url_open('/student/profile/edit', data={
            'address': 'Địa chỉ cũ',
            'csrf_token': http.Request.csrf_token(self),
        })
        self.assertEqual(resp.status_code, 200)
        self.assertIn('No changes detected', resp.text)
        self.assertFalse(self.env['gsms.student.edit.request'].search([
            ('student_id', '=', self.student_a.id),
        ]))

    def test_non_approver_cannot_access_review_page(self):
        for user in (self.parent_user, self.student_user):
            with self.subTest(user=user.login):
                self.authenticate(user.login, user.login)
                resp = self.url_open('/gsms/student-edit-requests')
                self.assertEqual(resp.status_code, 404)

    def test_homeroom_teacher_sees_and_approves_own_class_request(self):
        req = self.env['gsms.student.edit.request'].with_user(self.parent_user).create({
            'student_id': self.student_a.id, 'requested_changes': {'address': 'Địa chỉ mới GLV'},
        })
        self.authenticate(self.teacher_a_user.login, self.teacher_a_user.login)
        page = self.url_open('/gsms/student-edit-requests')
        self.assertEqual(page.status_code, 200)
        self.assertIn(self.student_a.name, page.text)

        resp = self.url_open(
            '/gsms/student-edit-requests/%s/approve' % req.id,
            data={'csrf_token': http.Request.csrf_token(self)},
        )
        self.assertEqual(resp.status_code, 200)
        req.invalidate_recordset()
        self.assertEqual(req.state, 'approved')
        self.student_a.invalidate_recordset()
        self.assertEqual(self.student_a.address, 'Địa chỉ mới GLV')

    def test_teacher_outside_class_does_not_see_or_affect_request(self):
        req = self.env['gsms.student.edit.request'].with_user(self.parent_user).create({
            'student_id': self.student_a.id, 'requested_changes': {'address': 'Địa chỉ khác lớp'},
        })
        self.authenticate(self.teacher_b_user.login, self.teacher_b_user.login)
        page = self.url_open('/gsms/student-edit-requests')
        self.assertEqual(page.status_code, 200)
        self.assertNotIn(self.student_a.name, page.text)

        resp = self.url_open(
            '/gsms/student-edit-requests/%s/approve' % req.id,
            data={'csrf_token': http.Request.csrf_token(self)},
        )
        self.assertEqual(resp.status_code, 200)
        req.invalidate_recordset()
        self.assertEqual(req.state, 'submitted')

    def test_reject_without_feedback_shows_error_and_keeps_submitted(self):
        req = self.env['gsms.student.edit.request'].with_user(self.parent_user).create({
            'student_id': self.student_a.id, 'requested_changes': {'address': 'Địa chỉ bị từ chối'},
        })
        self.authenticate(self.teacher_a_user.login, self.teacher_a_user.login)
        resp = self.url_open(
            '/gsms/student-edit-requests/%s/reject' % req.id,
            data={'feedback': '', 'csrf_token': http.Request.csrf_token(self)},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn('rejection reason is required', resp.text)
        req.invalidate_recordset()
        self.assertEqual(req.state, 'submitted')

    def test_reject_with_feedback_sets_rejected_state(self):
        req = self.env['gsms.student.edit.request'].with_user(self.parent_user).create({
            'student_id': self.student_a.id, 'requested_changes': {'address': 'Địa chỉ bị từ chối 2'},
        })
        self.authenticate(self.teacher_a_user.login, self.teacher_a_user.login)
        resp = self.url_open(
            '/gsms/student-edit-requests/%s/reject' % req.id,
            data={'feedback': 'Thiếu giấy tờ', 'csrf_token': http.Request.csrf_token(self)},
        )
        self.assertEqual(resp.status_code, 200)
        req.invalidate_recordset()
        self.assertEqual(req.state, 'rejected')
        self.assertEqual(req.feedback, 'Thiếu giấy tờ')
