# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase

from .common import GsmsTestMixin


class TestGiaiDoan9KanbanCalendar(TransactionCase, GsmsTestMixin):
    """Kanban (Class/Student/Teacher) + Calendar (Session Instance) cho
    Admin (giai-doan-9-kanban-calendar-admin.md mục 6) — view arch hợp lệ
    đã được `--test-enable` tự validate lúc load module; các test dưới
    đây chỉ xác nhận đúng view_mode/loại view mới đã đăng ký."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company, _year = cls._gsms_setup_company(cls.env.ref('base.main_company'))

    def test_action_class_has_kanban_view_mode(self):
        action = self.env.ref('gsms_core.action_gsms_class')
        self.assertIn('kanban', action.view_mode)

    def test_action_student_has_kanban_view_mode(self):
        action = self.env.ref('gsms_core.action_gsms_student')
        self.assertIn('kanban', action.view_mode)

    def test_action_teacher_has_kanban_view_mode(self):
        action = self.env.ref('gsms_core.action_gsms_teacher')
        self.assertIn('kanban', action.view_mode)

    def test_action_session_instance_has_calendar_view_mode(self):
        action = self.env.ref('gsms_core.action_gsms_session_instance')
        self.assertIn('calendar', action.view_mode)

    def test_action_attendance_has_calendar_view_mode(self):
        action = self.env.ref('gsms_core.action_gsms_attendance')
        self.assertIn('calendar', action.view_mode)

    def test_action_session_has_calendar_view_mode(self):
        action = self.env.ref('gsms_core.action_gsms_session')
        self.assertIn('calendar', action.view_mode)

    def test_class_kanban_view_registered(self):
        view = self.env.ref('gsms_core.view_gsms_class_kanban')
        self.assertEqual(view.type, 'kanban')
        self.assertEqual(view.model, 'gsms.class')

    def test_student_kanban_view_registered(self):
        view = self.env.ref('gsms_core.view_gsms_student_kanban')
        self.assertEqual(view.type, 'kanban')
        self.assertEqual(view.model, 'gsms.student')

    def test_teacher_kanban_view_registered(self):
        view = self.env.ref('gsms_core.view_gsms_teacher_kanban')
        self.assertEqual(view.type, 'kanban')
        self.assertEqual(view.model, 'gsms.teacher')

    def test_session_instance_calendar_view_registered(self):
        view = self.env.ref('gsms_core.view_gsms_session_instance_calendar')
        self.assertEqual(view.type, 'calendar')
        self.assertEqual(view.model, 'gsms.session.instance')

    def test_attendance_calendar_view_registered(self):
        view = self.env.ref('gsms_core.view_gsms_attendance_calendar')
        self.assertEqual(view.type, 'calendar')
        self.assertEqual(view.model, 'gsms.attendance')
        self.assertIn('date_start="date"', view.arch)

    def test_session_calendar_view_registered(self):
        view = self.env.ref('gsms_core.view_gsms_session_calendar')
        self.assertEqual(view.type, 'calendar')
        self.assertEqual(view.model, 'gsms.session')
        self.assertIn('date_start="date_start"', view.arch)

    def test_kanban_views_readable_with_demo_data(self):
        # Xác nhận Admin (quyền read chuẩn, không cần ir.rule/ACL mới,
        # đúng mục 5) đọc được kanban với dữ liệu thật — gọi search_read
        # trên đúng field mà kanban arch dùng, phát hiện sớm nếu field
        # nào bị đổi tên/xoá sau này mà quên cập nhật view.
        level = self.env['gsms.level'].search([], limit=1)
        year = self.env['gsms.academic.year'].search(
            [('company_id', '=', self.company.id)], limit=1)
        klass = self.env['gsms.class'].create({
            'name': 'Kanban Test Class', 'company_id': self.company.id,
            'level_id': level.id, 'academic_year_id': year.id,
        })
        data = klass.read(['name', 'ms_lop', 'level_id', 'academic_year_id',
                            'class_teacher_ids', 'student_count', 'teacher_count'])
        self.assertTrue(data)

    def test_calendar_view_uses_date_field(self):
        view = self.env.ref('gsms_core.view_gsms_session_instance_calendar')
        self.assertIn('date_start="date"', view.arch)
