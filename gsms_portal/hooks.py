# -*- coding: utf-8 -*-
"""Khắc phục gotcha i18n (xem docs/giai-doan-3-diem-hoc-ba.md mục 6) cho
template Portal — cùng bug với `gsms_core/hooks.py`, chạy sau khi cài
mới `gsms_portal` để môi trường cài mới không thiếu bản dịch như trên
máy dev."""

from odoo.addons.gsms_core.hooks import _fix_view_terms

VIEW_TERM_REPLACEMENTS = {
    'My Classes': 'Lớp của tôi',
    'Sessions Today': 'Buổi học hôm nay',
    'Students': 'Học sinh',
    'Dashboard': 'Tổng quan',
    'No session scheduled for today.': 'Không có buổi học nào hôm nay.',
    "Today's Sessions": 'Buổi học hôm nay',
    'Account': 'Cá nhân',
    'Full Name': 'Họ tên',
    'Language': 'Ngôn ngữ',
    'Login': 'Tên đăng nhập',
    'Phone': 'Số điện thoại',
    'Save': 'Lưu',
    'Info': 'Thông tin',
    'Log out': 'Đăng xuất',
    'New attendance sheet': 'Tạo mới phiếu điểm danh',
    'Attendance': 'Điểm danh',
    'No attendance record for this session instance.': 'Buổi học này chưa có dữ liệu điểm danh.',
    'This session instance has been cancelled.': 'Buổi học này đã bị hủy.',
    'Attendance and weekly schedule': 'Điểm danh và lịch buổi học hằng tuần',
    'Class': 'Lớp',
    'Close': 'Đóng',
    'Continue': 'Tiếp tục',
    'Date': 'Ngày',
    'New Attendance Sheet': 'Tạo mới phiếu điểm danh',
    'No class has been assigned to you yet.': 'Bạn chưa được phân công lớp nào.',
    'Title': 'Tiêu đề',
    'e.g. Sunday attendance': 'vd. Điểm danh Chúa Nhật',
    'Conduct': 'Hạnh kiểm',
    'No student enrolled yet.': 'Chưa có học sinh nào ghi danh.',
    'No term configured for this academic year yet.': 'Chưa cấu hình học kỳ nào cho năm học này.',
    'Grades': 'Điểm',
    'No subject configured for this level yet.': 'Chưa cấu hình môn học nào cho khối này.',
    'Student ID No.': 'Mã số Thiếu nhi',
    'Student': 'Thiếu nhi',
    'Weekly Schedule': 'Lịch buổi học hằng tuần',
    'Report Cards': 'Học bạ',
    'Submit': 'Nộp',
    'Student List': 'Danh sách Thiếu nhi',
    'No subject selected yet. Tap + to choose subjects.': 'Chưa chọn môn học nào. Bấm + để chọn môn cần nhập điểm.',
    'Select subjects': 'Chọn môn học',
    'Apply': 'Áp dụng',
    'No session instance generated yet.': 'Chưa có buổi học nào được sinh.',
    'No weekly session configured for this class yet.': 'Lớp này chưa có lịch buổi học hằng tuần.',
    'Notifications': 'Thông báo',
    'No notification for you yet.': 'Bạn chưa có thông báo nào.',
    'New notification': 'Thông báo mới',
    'New Notification': 'Thông báo mới',
    'Content': 'Nội dung',
    'Recipients': 'Người nhận',
    'My class': 'Lớp của tôi',
    'Specific students / parents': 'Học sinh / phụ huynh cụ thể',
    'Choose recipients': 'Chọn người nhận',
    'Notification Type': 'Loại thông báo',
    'Normal': 'Thường',
    'Important': 'Quan trọng',
    'Save draft': 'Lưu nháp',
    'Send': 'Gửi',
    'Enable notifications': 'Bật thông báo',
    'About Us': 'Về chúng tôi',
    'Copyright': 'Bản quyền',
    'All rights reserved.': 'Bảo lưu mọi quyền.',
    'Version': 'Phiên bản',
    'Support Email': 'Email hỗ trợ',
    'Hotline': 'Đường dây nóng',
    # get_trans_terms() trả về term với entity XML CHƯA decode (xác minh
    # qua odoo shell 2026-08-28) — phải khớp đúng '&amp;' literal, không
    # phải ký tự '&' thật, khác với các key khác trong dict này (không
    # chứa dấu &).
    'Feedback &amp; Suggestions': 'Góp ý & Phản ánh',
    'New Feedback': 'Góp ý mới',
    'Category': 'Phân loại',
    'Subject': 'Tiêu đề',
    'Description': 'Nội dung',
    '-- Select --': '-- Chọn --',
    'Academic': 'Học vụ',
    'Pastoral': 'Mục vụ',
    'Youth Group Activities': 'Sinh hoạt xứ đoàn',
    'Technical': 'Kỹ thuật',
    'Other': 'Khác',
    'No feedback yet.': 'Bạn chưa có phản ánh nào.',
    'Photos (optional)': 'Hình ảnh (không bắt buộc)',
    'Submitted on': 'Đã gửi lúc',
    'Messages': 'Tin nhắn',
    'No conversations yet.': 'Bạn chưa có cuộc trò chuyện nào.',
    'New Conversation': 'Cuộc trò chuyện mới',
    'Direct Message': 'Nhắn tin 1:1',
    'New Group': 'Tạo nhóm mới',
    'No one available to message yet.': 'Chưa có ai để nhắn tin.',
    'Type a message...': 'Nhập tin nhắn...',
}

VIEW_XMLIDS = [
    'gsms_home', 'gsms_account', 'gsms_account_menu', 'layout',
    'gsms_attendance', 'portal_my_home_gsms', 'gsms_quick_attendance_form',
    'gsms_class_conduct', 'gsms_class_grades', 'gsms_class_detail',
    'gsms_class_report_cards', 'gsms_class_sessions', 'gsms_classes',
    'gsms_class_students', 'quick_attendance_form_fields',
    'gsms_notifications', 'gsms_notification_new',
    'gsms_notification_detail', 'nav_item_notifications_content',
    'gsms_about', 'gsms_legal',
    'gsms_feedback_list', 'gsms_feedback_new', 'gsms_feedback_detail',
    'nav_item_messages_content', 'gsms_messages', 'gsms_messages_new',
    'gsms_message_thread',
]


def post_init_fix_translations(env):
    if not env['res.lang']._lang_get('vi_VN'):
        return
    _fix_view_terms(env, 'gsms_portal', VIEW_XMLIDS, VIEW_TERM_REPLACEMENTS)
