# -*- coding: utf-8 -*-
import json
import re

from odoo.tests import HttpCase, tagged

from odoo.addons.gsms_core.tests.common import GsmsTestMixin


@tagged('-at_install', 'post_install')
class TestGiaiDoan8ChatPortal(HttpCase, GsmsTestMixin):
    """docs/giai-doan-8-nhan-tin.md mục 9 (Kiểm thử) — ranh giới
    authorization (Teacher<->Parent cùng/khác lớp, Teacher<->Management
    cùng/khác company, Student luôn fail, Parent<->Management/Parent<->
    Parent luôn fail), group chat chỉ gồm giáo viên + phụ huynh đúng lớp,
    realtime bus event tới đúng member khác."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.other_company = cls.env['res.company'].create({
            'name': 'Xứ đoàn khác G8', 'code': 'GX02G8',
        })

        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 G8 P', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.class_a = cls.env['gsms.class'].create({
            'name': 'Khai Tâm G8 A', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.class_b = cls.env['gsms.class'].create({
            'name': 'Khai Tâm G8 B', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })

        cls.student_a = cls.env['gsms.student'].create({
            'name': 'Học sinh G8 A', 'company_id': cls.company.id,
        })
        cls.guardian_a = cls.env['res.partner'].create({'name': 'Phụ huynh G8 A'})
        cls.student_a.guardian_ids = [(4, cls.guardian_a.id)]
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_a.id, 'class_id': cls.class_a.id,
        })

        cls.student_b = cls.env['gsms.student'].create({
            'name': 'Học sinh G8 B', 'company_id': cls.company.id,
        })
        cls.guardian_b = cls.env['res.partner'].create({'name': 'Phụ huynh G8 B'})
        cls.student_b.guardian_ids = [(4, cls.guardian_b.id)]
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_b.id, 'class_id': cls.class_b.id,
        })

        group_teacher = cls.env.ref('gsms_core.group_teacher')
        group_student = cls.env.ref('gsms_core.group_student')
        group_parent = cls.env.ref('gsms_core.group_parent')
        group_school_admin = cls.env.ref('gsms_core.group_school_admin')

        cls.teacher_profile = cls.env['gsms.teacher'].create({
            'name': 'Cô Mai G8', 'company_id': cls.company.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_g8_p', 'login': 'teacher_g8_p',
            'password': 'teacher_g8_p',
            'group_ids': [(6, 0, [group_teacher.id])],
            'teacher_id': cls.teacher_profile.id,
        })
        cls.teacher_profile.user_id = cls.teacher_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.class_a.id, 'teacher_id': cls.teacher_profile.id,
            'role': 'homeroom',
        })

        cls.parent_user_a = cls.env['res.users'].create({
            'name': 'parent_g8_a', 'login': 'parent_g8_a', 'password': 'parent_g8_a',
            'group_ids': [(6, 0, [group_parent.id])], 'partner_id': cls.guardian_a.id,
        })
        cls.parent_user_b = cls.env['res.users'].create({
            'name': 'parent_g8_b', 'login': 'parent_g8_b', 'password': 'parent_g8_b',
            'group_ids': [(6, 0, [group_parent.id])], 'partner_id': cls.guardian_b.id,
        })
        cls.student_user_a = cls.env['res.users'].create({
            'name': 'student_g8_a', 'login': 'student_g8_a', 'password': 'student_g8_a',
            'group_ids': [(6, 0, [group_student.id])], 'student_id': cls.student_a.id,
        })
        cls.school_admin_user = cls.env['res.users'].create({
            'name': 'school_admin_g8', 'login': 'school_admin_g8',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id, group_school_admin.id])],
            'company_id': cls.company.id, 'company_ids': [(6, 0, [cls.company.id])],
        })
        cls.other_company_admin = cls.env['res.users'].create({
            'name': 'school_admin_g8_other', 'login': 'school_admin_g8_other',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id, group_school_admin.id])],
            'company_id': cls.other_company.id, 'company_ids': [(6, 0, [cls.other_company.id])],
        })

    def _post_form(self, path, data, csrf_path=None):
        # /gsms/messages/new/direct và /gsms/messages/new/group chỉ có
        # POST (không có GET cùng path như feedback/notification) — phải
        # lấy csrf_token từ trang form thật /gsms/messages/new.
        page = self.url_open(csrf_path or path)
        match = re.search(r'name="csrf_token" value="([^"]+)"', page.text)
        data = dict(data)
        data['csrf_token'] = match.group(1) if match else ''
        return self.url_open(path, data=data)

    def _post_direct(self, data):
        return self._post_form('/gsms/messages/new/direct', data, csrf_path='/gsms/messages/new')

    def _post_group(self, data):
        return self._post_form('/gsms/messages/new/group', data, csrf_path='/gsms/messages/new')

    # ---------- Authorization: Teacher <-> Parent ----------

    def test_teacher_can_message_parent_of_own_class(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_direct({
            'partner_id': str(self.guardian_a.id),
        })
        self.assertEqual(response.status_code, 200)
        channel = self.env['discuss.channel'].search([
            ('channel_type', '=', 'chat'),
            ('channel_partner_ids', 'in', self.guardian_a.id),
        ])
        self.assertTrue(channel)
        self.assertIn(self.teacher_user.partner_id, channel.channel_partner_ids)

    def test_teacher_cannot_message_parent_of_other_class(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_direct({
            'partner_id': str(self.guardian_b.id),
        })
        self.assertEqual(response.status_code, 404)
        self.assertFalse(self.env['discuss.channel'].search([
            ('channel_type', '=', 'chat'),
            ('channel_partner_ids', 'in', self.guardian_b.id),
        ]))

    # ---------- Authorization: Teacher <-> Management ----------

    def test_teacher_can_message_management_same_company(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_direct({
            'partner_id': str(self.school_admin_user.partner_id.id),
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.env['discuss.channel'].search([
            ('channel_type', '=', 'chat'),
            ('channel_partner_ids', 'in', self.school_admin_user.partner_id.id),
        ]))

    def test_teacher_cannot_message_management_other_company(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_direct({
            'partner_id': str(self.other_company_admin.partner_id.id),
        })
        self.assertEqual(response.status_code, 404)

    # ---------- Authorization: Student luôn fail ----------

    def test_student_cannot_open_new_message_page(self):
        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        response = self.url_open('/gsms/messages/new')
        self.assertEqual(response.status_code, 404)

    def test_teacher_cannot_message_student_even_with_user_account(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_direct({
            'partner_id': str(self.student_user_a.partner_id.id),
        })
        self.assertEqual(response.status_code, 404)

    # ---------- Authorization: Parent <-> Management / Parent <-> Parent ----------

    def test_parent_cannot_message_management(self):
        self.authenticate(self.parent_user_a.login, self.parent_user_a.login)
        response = self._post_direct({
            'partner_id': str(self.school_admin_user.partner_id.id),
        })
        self.assertEqual(response.status_code, 404)

    def test_parent_cannot_message_other_parent(self):
        self.authenticate(self.parent_user_a.login, self.parent_user_a.login)
        response = self._post_direct({
            'partner_id': str(self.guardian_b.id),
        })
        self.assertEqual(response.status_code, 404)

    def test_parent_can_message_teacher_of_own_child_class(self):
        self.authenticate(self.parent_user_a.login, self.parent_user_a.login)
        response = self._post_direct({
            'partner_id': str(self.teacher_user.partner_id.id),
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.env['discuss.channel'].search([
            ('channel_type', '=', 'chat'),
            ('channel_partner_ids', 'in', self.teacher_user.partner_id.id),
        ]))

    # ---------- Group chat ----------

    def test_teacher_creates_group_for_own_class_only_guardians(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_group({
            'class_id': str(self.class_a.id),
        })
        self.assertEqual(response.status_code, 200)
        channel = self.env['discuss.channel'].search([
            ('channel_type', '=', 'group'),
            ('channel_partner_ids', 'in', self.guardian_a.id),
        ])
        self.assertTrue(channel)
        self.assertIn(self.teacher_user.partner_id, channel.channel_partner_ids)
        self.assertNotIn(self.student_a.name, channel.channel_partner_ids.mapped('name'))

    def test_teacher_cannot_create_group_for_other_class(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_group({
            'class_id': str(self.class_b.id),
        })
        self.assertEqual(response.status_code, 404)

    # ---------- Thread + send ----------

    def _direct_channel(self, teacher_login, partner):
        self.authenticate(teacher_login, teacher_login)
        response = self._post_direct({'partner_id': str(partner.id)})
        self.assertEqual(response.status_code, 200, "setup: failed to create direct channel")
        channel = self.env['discuss.channel'].search([
            ('channel_type', '=', 'chat'), ('channel_partner_ids', 'in', partner.id),
        ], limit=1)
        self.assertTrue(channel, "setup: direct channel not found after creation")
        return channel

    def test_thread_view_blocks_non_member(self):
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.parent_user_b.login, self.parent_user_b.login)
        response = self.url_open('/gsms/messages/%s' % channel.id)
        self.assertEqual(response.status_code, 404)

    def test_send_message_fires_bus_event_to_recipient(self):
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        before_ids = self.env['bus.bus'].search([]).ids
        result = self.make_jsonrpc_request(
            '/gsms/messages/%s/send' % channel.id, {'body': 'Xin chào phụ huynh'},
        )
        self.assertTrue(result.get('ok'))
        message = self.env['mail.message'].browse(result['id'])
        self.assertEqual(message.message_type, 'comment')
        bus_notifs = self.env['bus.bus'].search([('id', 'not in', before_ids)])
        chat_notifs = bus_notifs.filtered(lambda b: 'gsms.chat/new_message' in (b.message or ''))
        self.assertTrue(chat_notifs)
        payload = json.loads(chat_notifs[0].message)
        self.assertEqual(payload['payload']['channel_id'], channel.id)

    def test_send_message_requires_membership(self):
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.parent_user_b.login, self.parent_user_b.login)
        result = self.make_jsonrpc_request(
            '/gsms/messages/%s/send' % channel.id, {'body': 'Không được phép'},
        )
        self.assertFalse(result.get('ok'))
        self.assertEqual(result.get('error'), 'not_found')

    def test_messages_list_shows_other_party_name(self):
        self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/messages')
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.guardian_a.name, response.text)
