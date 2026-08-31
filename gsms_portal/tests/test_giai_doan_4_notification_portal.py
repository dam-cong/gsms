# -*- coding: utf-8 -*-
import re

from odoo.tests import HttpCase, tagged
from odoo.tests.common import JsonRpcException

from odoo.addons.gsms_core.tests.common import GsmsTestMixin


@tagged('-at_install', 'post_install')
class TestGiaiDoan4NotificationPortal(HttpCase, GsmsTestMixin):
    """docs/giai-doan-4-thong-bao.md mục 6/10 — Portal Thông báo: danh
    sách, chi tiết (đánh dấu đã đọc), Teacher soạn/gửi (class/custom,
    chặn scope), badge chưa đọc, route web push."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 G4 P', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.klass = cls.env['gsms.class'].create({
            'name': 'Khai Tâm G4 P', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.other_klass = cls.env['gsms.class'].create({
            'name': 'Rước Lễ G4 P', 'company_id': cls.company.id,
            'level_id': cls.env.ref('gsms_core.level_ruoc_le').id,
            'academic_year_id': cls.year.id,
        })

        cls.student = cls.env['gsms.student'].create({
            'name': 'Học sinh G4 P', 'company_id': cls.company.id,
        })
        cls.parent = cls.env['res.partner'].create({'name': 'Phụ huynh G4 P'})
        cls.student.guardian_ids = [(4, cls.parent.id)]
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student.id, 'class_id': cls.klass.id,
        })
        group_student = cls.env.ref('gsms_core.group_student')
        cls.student_user = cls.env['res.users'].create({
            'name': 'student_g4_p', 'login': 'student_g4_p',
            'password': 'student_g4_p',
            'group_ids': [(6, 0, [group_student.id])],
            'student_id': cls.student.id,
        })

        # Học sinh của lớp KHÁC (không được giao cho teacher) — dùng để
        # kiểm tra chặn scope gửi custom sang ngoài phạm vi.
        cls.other_student = cls.env['gsms.student'].create({
            'name': 'Học sinh lớp khác G4 P', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.other_student.id, 'class_id': cls.other_klass.id,
        })
        cls.other_student_user = cls.env['res.users'].create({
            'name': 'student_other_g4_p', 'login': 'student_other_g4_p',
            'password': 'student_other_g4_p',
            'group_ids': [(6, 0, [group_student.id])],
            'student_id': cls.other_student.id,
        })

        group_teacher = cls.env.ref('gsms_core.group_teacher')
        cls.teacher_profile = cls.env['gsms.teacher'].create({
            'name': 'Cô Hà G4 P', 'company_id': cls.company.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_g4_p', 'login': 'teacher_g4_p',
            'password': 'teacher_g4_p',
            'group_ids': [(6, 0, [group_teacher.id])],
            'teacher_id': cls.teacher_profile.id,
        })
        cls.teacher_profile.user_id = cls.teacher_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.klass.id, 'teacher_id': cls.teacher_profile.id,
            'role': 'homeroom',
        })

    def _post_form(self, path, data):
        # POST form chuẩn (csrf=True): lấy token từ chính trang GET (cùng
        # session requests), rồi submit — pattern thật của form Portal.
        page = self.url_open(path)
        match = re.search(r'name="csrf_token" value="([^"]+)"', page.text)
        data = dict(data)
        data['csrf_token'] = match.group(1) if match else ''
        return self.url_open(path, data=data)

    def _teacher_send(self, scope='class', **kwargs):
        vals = {
            'title': 'Thông báo G4 P', 'body': '<p>Nội dung</p>',
            'company_id': self.company.id, 'scope': scope,
        }
        vals.update(kwargs)
        notif = self.env['gsms.notification'].create(vals)
        notif.action_send()
        return notif

    # ---------- Teacher: danh sách, soạn, gửi ----------

    def test_teacher_notifications_page_lists_sent(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        notif = self._teacher_send(scope='class', class_id=self.klass.id)
        response = self.url_open('/gsms/notifications')
        self.assertEqual(response.status_code, 200)
        self.assertIn(notif.title, response.text)
        # Tab "Thông báo" + badge có trong layout (Bước 4).
        self.assertIn('/gsms/notifications"', response.text)
        self.assertIn('data-role="notif-badge"', response.text)

    def test_teacher_new_page_has_class_and_allowed_partners(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self.url_open('/gsms/notifications/new')
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.klass.name, response.text)
        self.assertIn('name="scope"', response.text)
        # Input loại thông báo Thường/Quan trọng (Bước 6 bổ sung).
        self.assertIn('name="notification_type"', response.text)
        self.assertIn('value="important"', response.text)
        # Tập partner cho scope='custom': học sinh (qua user) + phụ huynh
        # của lớp mình; không chứa học sinh lớp khác.
        self.assertIn(self.student_user.partner_id.name, response.text)
        self.assertIn(self.parent.name, response.text)
        self.assertNotIn(self.other_student_user.partner_id.name, response.text)
        self.assertNotIn(self.other_klass.name, response.text)

    def test_teacher_send_important_notification_via_form(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_form('/gsms/notifications/new', {
            'title': 'Thông báo quan trọng',
            'body': 'Nội dung quan trọng',
            'scope': 'class', 'class_id': str(self.klass.id),
            'notification_type': 'important',
            'action': 'send',
        })
        self.assertEqual(response.status_code, 200)
        notif = self.env['gsms.notification'].search([
            ('title', '=', 'Thông báo quan trọng'),
        ])
        self.assertTrue(notif)
        self.assertEqual(notif.state, 'sent')
        self.assertEqual(notif.notification_type, 'important')

    def test_teacher_send_class_notification_via_form(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_form('/gsms/notifications/new', {
            'title': 'Thông báo qua form',
            'body': 'Nội dung qua form',
            'scope': 'class', 'class_id': str(self.klass.id),
            'action': 'send',
        })
        self.assertEqual(response.status_code, 200)
        notif = self.env['gsms.notification'].search([
            ('title', '=', 'Thông báo qua form'),
        ])
        self.assertTrue(notif)
        self.assertEqual(notif.state, 'sent')
        # Recipients class scope: học sinh (qua user) + phụ huynh.
        message = notif._get_sent_message()
        self.assertTrue(message)
        recipient_partners = set(message.notification_ids.res_partner_id.ids)
        self.assertIn(self.student_user.partner_id.id, recipient_partners)
        self.assertIn(self.parent.id, recipient_partners)
        # Sau redirect tới danh sách, teacher (người soạn) KHÔNG phải
        # recipient của class scope (chỉ học sinh + phụ huynh) nên thông
        # báo không xuất hiện trong list của chính mình — đúng thiết kế.
        self.assertIn('>Notifications<', response.text)
        self.assertNotIn(notif.title, response.text)

    def test_teacher_custom_scope_send_via_form(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_form('/gsms/notifications/new', {
            'title': 'Thông báo custom',
            'body': 'Nội dung custom',
            'scope': 'custom',
            'partner_ids': [str(self.parent.id), str(self.student_user.partner_id.id)],
            'action': 'send',
        })
        self.assertEqual(response.status_code, 200)
        notif = self.env['gsms.notification'].search([
            ('title', '=', 'Thông báo custom'),
        ])
        self.assertTrue(notif)
        self.assertEqual(notif.state, 'sent')
        self.assertEqual(set(notif.partner_ids.ids), {
            self.parent.id, self.student_user.partner_id.id,
        })

    def test_teacher_custom_scope_outside_class_rejected(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_form('/gsms/notifications/new', {
            'title': 'Thông báo sai phạm vi',
            'body': 'Nội dung',
            'scope': 'custom',
            'partner_ids': [str(self.other_student_user.partner_id.id)],
            'action': 'send',
        })
        self.assertEqual(response.status_code, 200)
        # Form render lại kèm lỗi, không có notification được tạo.
        self.assertIn('only send to students and parents', response.text)
        self.assertFalse(self.env['gsms.notification'].search([
            ('title', '=', 'Thông báo sai phạm vi'),
        ]))

    def test_teacher_custom_scope_requires_recipient(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_form('/gsms/notifications/new', {
            'title': 'Thông báo thiếu người nhận',
            'body': 'Nội dung',
            'scope': 'custom',
            'action': 'send',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('at least one recipient', response.text)
        self.assertFalse(self.env['gsms.notification'].search([
            ('title', '=', 'Thông báo thiếu người nhận'),
        ]))

    def test_teacher_draft_not_sent(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        response = self._post_form('/gsms/notifications/new', {
            'title': 'Bản nháp',
            'body': 'Nội dung',
            'scope': 'class', 'class_id': str(self.klass.id),
            'action': 'draft',
        })
        self.assertEqual(response.status_code, 200)
        notif = self.env['gsms.notification'].search([('title', '=', 'Bản nháp')])
        self.assertTrue(notif)
        self.assertEqual(notif.state, 'draft')
        self.assertFalse(notif.message_ids)

    # ---------- Student / quyền xem ----------

    def test_student_sees_and_marks_read_notification(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        notif = self._teacher_send(scope='class', class_id=self.klass.id)
        self.authenticate(self.student_user.login, self.student_user.login)
        response = self.url_open('/gsms/notifications')
        self.assertEqual(response.status_code, 200)
        self.assertIn(notif.title, response.text)
        # Mở chi tiết → đánh dấu đã đọc cho student user.
        detail = self.url_open('/gsms/notifications/%s' % notif.id)
        self.assertEqual(detail.status_code, 200)
        self.assertIn(notif.title, detail.text)
        # UI detail: badge + title + ngày trên 1 dòng căn trái, footer
        # hiển thị người tạo (Giai đoạn 4', Bước 3 — cập nhật UI 2026-08-16).
        self.assertIn('o_gsms_notif_detail_header', detail.text)
        self.assertIn('o_gsms_notif_footer', detail.text)
        self.assertIn(notif.create_uid.name, detail.text)
        message = notif._get_sent_message()
        student_notif = message.notification_ids.filtered(
            lambda n: n.res_partner_id == self.student_user.partner_id
        )
        self.assertTrue(student_notif)
        self.assertTrue(student_notif.is_read)

    def test_student_sees_unread_badge_count(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        self._teacher_send(scope='class', class_id=self.klass.id)
        self.authenticate(self.student_user.login, self.student_user.login)
        response = self.url_open('/gsms')
        self.assertEqual(response.status_code, 200)
        self.assertIn('data-role="notif-badge"', response.text)
        # Số 1 trong badge của thông báo chưa đọc.
        self.assertIn('>1<', response.text)

    def test_non_recipient_cannot_open_detail(self):
        # Gửi custom tới đúng phụ huynh — học sinh (không phải recipient)
        # và chính teacher (chỉ là người soạn) đều không xem được.
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        notif = self._teacher_send(
            scope='custom', partner_ids=[(6, 0, [self.parent.id])],
        )
        teacher_detail = self.url_open('/gsms/notifications/%s' % notif.id)
        self.assertEqual(teacher_detail.status_code, 404)
        self.authenticate(self.student_user.login, self.student_user.login)
        student_detail = self.url_open('/gsms/notifications/%s' % notif.id)
        self.assertEqual(student_detail.status_code, 404)

    def test_student_cannot_open_new_page(self):
        self.authenticate(self.student_user.login, self.student_user.login)
        response = self.url_open('/gsms/notifications/new')
        self.assertEqual(response.status_code, 404)

    def test_student_cannot_submit_new_notification(self):
        self.authenticate(self.student_user.login, self.student_user.login)
        # Lấy csrf token hợp lệ từ trang Info tài khoản student
        # (/student/account/info có form POST) — từ Giai đoạn 10, Quick
        # Actions modal (nguồn token cũ) đã bị ẩn với student/parent trong
        # layout, trang account hub cũng không còn form. Route vẫn phải chặn
        # bằng 404 vì _is_teacher() False.
        home = self.url_open('/student/account/info')
        match = re.search(r'name="csrf_token" value="([^"]+)"', home.text)
        self.assertTrue(match)
        response = self.url_open('/gsms/notifications/new', data={
            'csrf_token': match.group(1),
            'title': 'X', 'body': 'Y', 'scope': 'class', 'action': 'send',
        })
        self.assertEqual(response.status_code, 404)
        self.assertFalse(self.env['gsms.notification'].search([('title', '=', 'X')]))

    # ---------- Web push (Bước 5) ----------

    def test_sw_route_serves_portal_service_worker(self):
        response = self.url_open('/gsms/notifications/service-worker.js')
        self.assertEqual(response.status_code, 200)
        self.assertIn('application/javascript', response.headers['Content-Type'])
        self.assertIn("'push'", response.text)
        self.assertIn('openWindow', response.text)

    def test_push_vapid_route_returns_key(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        result = self.make_jsonrpc_request('/gsms/notifications/push/vapid', {})
        self.assertIsInstance(result, str)
        self.assertTrue(result)

    def test_push_register_route_creates_device(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        vapid_key = self.make_jsonrpc_request('/gsms/notifications/push/vapid', {})
        endpoint = 'https://example.test/push/endpoint-123'
        result = self.make_jsonrpc_request('/gsms/notifications/push/register', {
            'endpoint': endpoint,
            'keys': {'p256dh': 'aaa', 'auth': 'bbb'},
            'vapid_public_key': vapid_key,
        })
        self.assertTrue(result.get('ok'))
        device = self.env['mail.push.device'].search([('endpoint', '=', endpoint)])
        self.assertTrue(device)
        self.assertEqual(device.partner_id, self.teacher_user.partner_id)

    def test_push_register_rejects_wrong_vapid_key(self):
        self.authenticate(self.teacher_user.login, self.teacher_user.login)
        endpoint = 'https://example.test/push/endpoint-456'
        with self.assertRaises(JsonRpcException):
            self.make_jsonrpc_request('/gsms/notifications/push/register', {
                'endpoint': endpoint,
                'keys': {'p256dh': 'aaa', 'auth': 'bbb'},
                'vapid_public_key': 'fake-key',
            })
        self.assertFalse(self.env['mail.push.device'].search([
            ('endpoint', '=', endpoint),
        ]))
