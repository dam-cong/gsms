# -*- coding: utf-8 -*-
import json
import re

from odoo.tests import HttpCase, tagged

from odoo.addons.gsms_core.tests.common import GsmsTestMixin


@tagged('-at_install', 'post_install')
class TestGiaiDoan8ChatPortal(HttpCase, GsmsTestMixin):
    """docs/giai-doan-8-nhan-tin.md mục 9/17 (Kiểm thử) — ranh giới
    authorization chat 1:1 mở rộng: mọi user cùng giáo xứ (Teacher/
    Parent/Student) chat 1:1 với nhau (kể cả Student<->Student, Parent<->
    Parent), chỉ trừ Management (dùng Discuss gốc /web) và cách ly công ty.
    Group chat: mọi user (trừ Management) đều tạo được nhóm với người cùng
    giáo xứ, kể cả Thiếu nhi. Có test realtime bus event tới đúng member."""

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
        cls.student_user_b = cls.env['res.users'].create({
            'name': 'student_g8_b', 'login': 'student_g8_b', 'password': 'student_g8_b',
            'group_ids': [(6, 0, [group_student.id])], 'student_id': cls.student_b.id,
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

    def test_teacher_can_message_parent_of_other_class(self):
        # Mục 17: Teacher chat 1:1 với MỌI người cùng giáo xứ — không còn
        # giới hạn "chỉ phụ huynh cùng lớp" như G8 cũ.
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_direct({
            'partner_id': str(self.guardian_b.id),
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.env['discuss.channel'].search([
            ('channel_type', '=', 'chat'),
            ('channel_partner_ids', 'in', self.guardian_b.id),
        ]))

    # ---------- Authorization: Teacher <-> Management ----------

    def test_teacher_cannot_message_management_same_company(self):
        # Mở rộng (mục 17): Ban điều hành (Management) không chat qua route
        # GSMS — họ dùng Discuss backend gốc /web. Nên dù cùng giáo xứ,
        # Teacher cũng không khởi tạo chat 1:1 với Management qua GSMS.
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_direct({
            'partner_id': str(self.school_admin_user.partner_id.id),
        })
        self.assertEqual(response.status_code, 404)

    def test_teacher_cannot_message_management_other_company(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_direct({
            'partner_id': str(self.other_company_admin.partner_id.id),
        })
        self.assertEqual(response.status_code, 404)

    # ---------- Mục 17: Student chat 1:1 với mọi người cùng giáo xứ ----------

    def test_student_can_open_new_message_page(self):
        # Mục 17: đảo ngược "Student không bao giờ chat" — Student mở được
        # trang tạo chat mới /gsms/messages/new.
        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        response = self.url_open('/gsms/messages/new')
        self.assertEqual(response.status_code, 200)

    def test_student_can_message_teacher_same_company(self):
        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        response = self._post_direct({
            'partner_id': str(self.teacher_user.partner_id.id),
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.env['discuss.channel'].search([
            ('channel_type', '=', 'chat'),
            ('channel_partner_ids', 'in', self.teacher_user.partner_id.id),
        ]))

    def test_teacher_can_message_student_same_company(self):
        # Mục 17: Teacher chat 1:1 được với Student cùng giáo xứ.
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_direct({
            'partner_id': str(self.student_user_a.partner_id.id),
        })
        self.assertEqual(response.status_code, 200)

    def test_student_can_message_other_parent_same_company(self):
        # Mục 17: Student chat 1:1 với bất kỳ ai cùng giáo xứ — ở đây là
        # phụ huynh (parent_user_a ↔ guardian_a).
        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        response = self._post_direct({
            'partner_id': str(self.guardian_a.id),
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.env['discuss.channel'].search([
            ('channel_type', '=', 'chat'),
            ('channel_partner_ids', 'in', self.guardian_a.id),
        ]))

    def test_student_messages_new_has_company_candidates(self):
        # Mục 17: trang tạo chat mới của Student phải liệt kê mọi user cùng
        # giáo xứ (teacher + parent cùng company), trừ chính mình.
        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        response = self.url_open('/gsms/messages/new')
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.teacher_user.partner_id.name, response.text)
        self.assertIn(self.parent_user_b.partner_id.name, response.text)

    def test_student_can_message_other_student_same_company(self):
        # Mở rộng (mục 17): Student chat 1:1 với bất kỳ ai cùng giáo xứ,
        # kể cả Student khác (đảo ngược chính sách "Student không bao giờ
        # chat").
        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        response = self._post_direct({
            'partner_id': str(self.student_user_b.partner_id.id),
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.env['discuss.channel'].search([
            ('channel_type', '=', 'chat'),
            ('channel_partner_ids', 'in', self.student_user_b.partner_id.id),
        ]))

    def test_student_can_create_group(self):
        # Mở rộng (mục 17): mọi người cùng giáo xứ đều tạo được nhóm chat —
        # không còn giới hạn CHỈ Teacher như G8. Student tạo nhóm 201... 200.
        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        response = self._post_group({
            'name': 'Nhóm do student lập',
            'partner_ids': [str(self.teacher_user.partner_id.id)],
        })
        self.assertEqual(response.status_code, 200)
        channel = self.env['discuss.channel'].search([
            ('channel_type', '=', 'group'), ('name', '=', 'Nhóm do student lập'),
        ])
        self.assertTrue(channel)
        self.assertIn(self.student_user_a.partner_id, channel.channel_partner_ids)

    def test_student_sees_messages_tab_in_nav(self):
        # Mục 17: Student thấy tab Messages trong giao diện portal.
        self.authenticate(self.student_user_a.login, self.student_user_a.login)
        response = self.url_open('/gsms/messages')
        self.assertEqual(response.status_code, 200)
        self.assertIn('href="/gsms/messages"', response.text)

    # ---------- Authorization: Parent <-> Management / Parent <-> Parent ----------

    def test_parent_cannot_message_management(self):
        self.authenticate(self.parent_user_a.login, self.parent_user_a.login)
        response = self._post_direct({
            'partner_id': str(self.school_admin_user.partner_id.id),
        })
        self.assertEqual(response.status_code, 404)

    def test_parent_can_message_other_parent(self):
        # Mở rộng (mục 17): Parent chat 1:1 với bất kỳ ai cùng giáo xứ,
        # gồm cả Parent khác (không còn giới hạn chỉ Giáo lý viên của lớp
        # con như G8).
        self.authenticate(self.parent_user_a.login, self.parent_user_a.login)
        response = self._post_direct({
            'partner_id': str(self.guardian_b.id),
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.env['discuss.channel'].search([
            ('channel_type', '=', 'chat'),
            ('channel_partner_ids', 'in', self.guardian_b.id),
        ]))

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

    def test_parent_sees_messages_tab_in_nav(self):
        # Mục 17: Parent thấy tab Messages trong giao diện portal (giờ không
        # còn ẩn với is_student_parent như trước).
        self.authenticate(self.parent_user_a.login, self.parent_user_a.login)
        response = self.url_open('/gsms/messages')
        self.assertEqual(response.status_code, 200)
        self.assertIn('href="/gsms/messages"', response.text)

    # ---------- Group chat ----------

    def test_teacher_creates_group_with_chosen_people(self):
        # Mục 16 docs/giai-doan-8-nhan-tin.md: Teacher tự chọn từng người
        # (không còn tự động "cả lớp") + tự đặt tên nhóm.
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_group({
            'name': 'Nhóm test G16', 'partner_ids': [str(self.guardian_a.id)],
        })
        self.assertEqual(response.status_code, 200)
        channel = self.env['discuss.channel'].search([
            ('channel_type', '=', 'group'),
            ('channel_partner_ids', 'in', self.guardian_a.id),
        ])
        self.assertTrue(channel)
        self.assertEqual(channel.name, 'Nhóm test G16')
        self.assertIn(self.teacher_user.partner_id, channel.channel_partner_ids)

    def test_teacher_can_add_student_to_new_group(self):
        # Thay đổi CÓ CHỦ Ý (xác nhận qua AskUserQuestion 2026-08-29): cho
        # phép thêm cả Thiếu nhi vào nhóm mới — đảo ngược chính sách "Student
        # không bao giờ chat" chỉ cho riêng luồng tạo nhóm này.
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_group({
            'name': 'Nhóm có Thiếu nhi',
            'partner_ids': [str(self.guardian_a.id), str(self.student_user_a.partner_id.id)],
        })
        self.assertEqual(response.status_code, 200)
        channel = self.env['discuss.channel'].search([
            ('channel_type', '=', 'group'), ('name', '=', 'Nhóm có Thiếu nhi'),
        ])
        self.assertTrue(channel)
        self.assertIn(self.student_user_a.partner_id, channel.channel_partner_ids)

    def test_teacher_cannot_add_partner_from_other_company(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_group({
            'name': 'Nhóm sai công ty', 'partner_ids': [str(self.other_company_admin.partner_id.id)],
        })
        self.assertEqual(response.status_code, 404)

    def test_create_group_requires_name(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_group({'name': '', 'partner_ids': [str(self.guardian_a.id)]})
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

    def _group_channel(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_group({
            'name': 'Nhóm Khai Tâm A', 'partner_ids': [str(self.guardian_a.id)],
        })
        self.assertEqual(response.status_code, 200, "setup: failed to create group channel")
        channel = self.env['discuss.channel'].search([
            ('channel_type', '=', 'group'), ('channel_partner_ids', 'in', self.guardian_a.id),
        ], limit=1)
        self.assertTrue(channel, "setup: group channel not found after creation")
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

    def test_message_posted_from_native_discuss_also_fires_bus_event(self):
        # Bug thật phát hiện qua test tay 2026-08-28: Management trả lời từ
        # Discuss backend gốc (/odoo/discuss) gọi channel.message_post()
        # thẳng, không qua route GSMS nào — nếu chỉ bắn bus event ở route
        # /gsms/messages/<id>/send thì phía Portal không nhận tin nhắn
        # realtime, phải tải lại trang mới thấy. Khắc phục bằng
        # DiscussChannel._message_post_after_hook() (gsms_portal/models/
        # discuss_channel.py) — bắt được mọi đường gửi tin. Test này giả
        # lập đúng đường native (gọi message_post() trực tiếp qua ORM,
        # không qua route jsonrpc).
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        before_ids = self.env['bus.bus'].search([]).ids
        channel.with_user(self.teacher_user).message_post(
            body='Native message', message_type='comment', subtype_xmlid='mail.mt_comment',
        )
        # bus.bus record được tạo qua cr.precommit (chỉ thật sự chạy lúc
        # commit) — gọi tay để ép chạy ngay trong transaction test, đúng
        # pattern chuẩn của chính test suite `mail`
        # (`MailCommon.assertBusNotifications`, `odoo/addons/mail/tests/
        # common.py`).
        self.env.cr.precommit.run()
        bus_notifs = self.env['bus.bus'].search([('id', 'not in', before_ids)])
        chat_notifs = bus_notifs.filtered(lambda b: 'gsms.chat/new_message' in (b.message or ''))
        self.assertTrue(chat_notifs)

    def test_messages_list_shows_other_party_name(self):
        self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/messages')
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.guardian_a.name, response.text)

    # ---------- Mục 14: Đính kèm / Reaction / GIF ----------

    def _upload_pending_attachment(self, channel):
        # Đúng flow gsms_chat.js: lấy csrf_token từ trang thread, POST
        # multipart tới route gốc Odoo /mail/attachment/upload với
        # is_pending=true (mục 14 docs/giai-doan-8-nhan-tin.md).
        page = self.url_open('/gsms/messages/%s' % channel.id)
        match = re.search(r'name="csrf_token" value="([^"]+)"', page.text)
        response = self.url_open(
            '/mail/attachment/upload',
            data={
                'thread_id': str(channel.id), 'thread_model': 'discuss.channel',
                'is_pending': 'true', 'csrf_token': match.group(1) if match else '',
            },
            files={'ufile': ('note.txt', b'hello', 'text/plain')},
        )
        self.assertEqual(response.status_code, 200)
        return json.loads(response.text)['data']['attachment_id']

    def test_send_message_with_own_pending_attachment_links_it(self):
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        attachment_id = self._upload_pending_attachment(channel)
        result = self.make_jsonrpc_request(
            '/gsms/messages/%s/send' % channel.id,
            {'body': '', 'attachment_ids': [attachment_id]},
        )
        self.assertTrue(result.get('ok'))
        message = self.env['mail.message'].browse(result['id'])
        self.assertIn(attachment_id, message.attachment_ids.ids)
        self.assertEqual(result['attachments'][0]['name'], 'note.txt')

    def test_channel_member_can_view_attachment_binary_non_member_cannot(self):
        # Bug thật phát hiện qua báo cáo người dùng (2026-08-28): Odoo CE
        # chặn hoàn toàn quyền đọc `ir.attachment` cho Portal
        # (`ir.model.access.csv` gốc chỉ cấp cho `base.group_user`) — ảnh
        # gửi trong chat hiện ra ảnh vỡ dù đã đính kèm đúng vào message.
        # Khắc phục bằng ACL đọc-only mới cho Portal ở `gsms_core`
        # (`access_ir_attachment_gsms_*`) — phạm vi vẫn do
        # `ir.attachment._check_access()` gốc của Odoo tự giới hạn theo
        # quyền đọc bản ghi liên kết (`res_model`/`res_id`), không mở
        # rộng thêm quyền nào khác.
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        attachment_id = self._upload_pending_attachment(channel)
        result = self.make_jsonrpc_request(
            '/gsms/messages/%s/send' % channel.id,
            {'body': '', 'attachment_ids': [attachment_id]},
        )
        self.assertTrue(result.get('ok'))

        self.authenticate(self.parent_user_a.login, self.parent_user_a.login)
        response = self.url_open('/web/content/%s' % attachment_id)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b'hello')

        self.authenticate(self.parent_user_b.login, self.parent_user_b.login)
        response = self.url_open('/web/content/%s' % attachment_id)
        self.assertNotEqual(response.content, b'hello')

    def test_channel_member_can_view_other_member_avatar(self):
        # Route riêng /gsms/messages/<channel_id>/avatar/<partner_id>
        # (mục 14) — res.partner có ir.rule chặn Portal đọc partner ngoài
        # phạm vi commercial entity của mình (verify thực nghiệm
        # 2026-08-29: AccessError thật khi thử /web/image/res.partner/...
        # thẳng), nên phải qua route tự kiểm tra thành viên kênh + sudo()
        # đọc avatar, không mở rộng ACL res.partner gốc.
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.parent_user_a.login, self.parent_user_a.login)
        response = self.url_open(
            '/gsms/messages/%s/avatar/%s' % (channel.id, self.teacher_user.partner_id.id))
        self.assertEqual(response.status_code, 200)

    def test_avatar_route_rejects_partner_not_in_channel(self):
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open(
            '/gsms/messages/%s/avatar/%s' % (channel.id, self.guardian_b.id))
        self.assertEqual(response.status_code, 404)

    def test_avatar_route_rejects_non_channel_member_viewer(self):
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.parent_user_b.login, self.parent_user_b.login)
        response = self.url_open(
            '/gsms/messages/%s/avatar/%s' % (channel.id, self.teacher_user.partner_id.id))
        self.assertEqual(response.status_code, 404)

    def test_send_message_with_non_tenor_gif_url_rejected(self):
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        result = self.make_jsonrpc_request(
            '/gsms/messages/%s/send' % channel.id,
            {'gif_url': 'https://evil.example.com/x.gif'},
        )
        self.assertFalse(result.get('ok'))
        self.assertEqual(result.get('error'), 'invalid_gif_url')

    def test_send_message_with_tenor_gif_url_embeds_image(self):
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        result = self.make_jsonrpc_request(
            '/gsms/messages/%s/send' % channel.id,
            {'gif_url': 'https://media.tenor.com/abc.gif'},
        )
        self.assertTrue(result.get('ok'))
        self.assertIn('media.tenor.com/abc.gif', result['body'])

    def test_reaction_via_core_route_shows_in_thread(self):
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        send_result = self.make_jsonrpc_request(
            '/gsms/messages/%s/send' % channel.id, {'body': 'Xin chào'},
        )
        # Route gốc /mail/message/reaction (mail/controllers/
        # message_reaction.py) — không cần route riêng ở gsms_portal.
        reaction_result = self.make_jsonrpc_request(
            '/mail/message/reaction',
            {'message_id': send_result['id'], 'content': '👍', 'action': 'add'},
        )
        self.assertIsNotNone(reaction_result)
        page = self.url_open('/gsms/messages/%s' % channel.id)
        self.assertIn('👍', page.text)

    # ---------- Mục 14 (vòng 3): Ghim / Đổi tên nhóm / Tệp đính kèm ----------

    def test_member_can_pin_and_unpin_message(self):
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        send_result = self.make_jsonrpc_request(
            '/gsms/messages/%s/send' % channel.id, {'body': 'Ghim tin này'},
        )
        pin_result = self.make_jsonrpc_request(
            '/gsms/messages/%s/pin' % channel.id,
            {'message_id': send_result['id'], 'pinned': True},
        )
        self.assertTrue(pin_result.get('ok'))
        message = self.env['mail.message'].browse(send_result['id'])
        self.assertTrue(message.pinned_at)

        page = self.url_open('/gsms/messages/%s/pinned' % channel.id)
        self.assertEqual(page.status_code, 200)
        self.assertIn('Ghim tin này', page.text)

        unpin_result = self.make_jsonrpc_request(
            '/gsms/messages/%s/pin' % channel.id,
            {'message_id': send_result['id'], 'pinned': False},
        )
        self.assertTrue(unpin_result.get('ok'))
        message.invalidate_recordset(['pinned_at'])
        self.assertFalse(message.pinned_at)

    def test_pin_requires_membership(self):
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        send_result = self.make_jsonrpc_request(
            '/gsms/messages/%s/send' % channel.id, {'body': 'Bí mật'},
        )
        self.authenticate(self.parent_user_b.login, self.parent_user_b.login)
        result = self.make_jsonrpc_request(
            '/gsms/messages/%s/pin' % channel.id,
            {'message_id': send_result['id'], 'pinned': True},
        )
        self.assertFalse(result.get('ok'))

    def test_teacher_can_rename_group_channel(self):
        channel = self._group_channel()
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        result = self.make_jsonrpc_request(
            '/gsms/messages/%s/rename' % channel.id, {'name': 'Nhóm Khai Tâm A mới'},
        )
        self.assertTrue(result.get('ok'))
        self.assertEqual(channel.name, 'Nhóm Khai Tâm A mới')

    def test_rename_rejected_for_direct_channel(self):
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        result = self.make_jsonrpc_request(
            '/gsms/messages/%s/rename' % channel.id, {'name': 'Không được đổi'},
        )
        self.assertFalse(result.get('ok'))

    def test_attachments_list_shows_uploaded_file(self):
        channel = self._direct_channel(self.teacher_user.login, self.guardian_a)
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        attachment_id = self._upload_pending_attachment(channel)
        self.make_jsonrpc_request(
            '/gsms/messages/%s/send' % channel.id,
            {'body': '', 'attachment_ids': [attachment_id]},
        )
        page = self.url_open('/gsms/messages/%s/attachments' % channel.id)
        self.assertEqual(page.status_code, 200)
        self.assertIn('note.txt', page.text)
