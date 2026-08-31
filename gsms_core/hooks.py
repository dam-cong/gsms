# -*- coding: utf-8 -*-
"""Khắc phục gotcha i18n (xem docs/giai-doan-3-diem-hoc-ba.md mục 6):
`.po` không nạp đúng bản dịch `vi_VN` cho một phần field_description/
help/tên model/menu/action/nội dung view của module này.

**Nguyên nhân gốc đã xác định (2026-08-23, xem
docs/giai-doan-5-bao-cao-dashboard.md mục 15.5)**: với message lỗi
Python (`UserError`/`ValidationError` qua `_()`), Odoo nạp bản dịch qua
`odoo.tools.translate.PoFileReader` — class này, khi đọc `<module>/i18n/
<lang>.po`, tự tìm và **merge với `<module>/i18n/<module>.pot`** cùng
thư mục (`PoFileReader.get_pot_path()`); `polib.merge()` đánh dấu
**obsolete** mọi entry trong `.po` mà KHÔNG tồn tại trong `.pot` tham
chiếu, và `PoFileReader.__iter__` bỏ qua thẳng entry `obsolete` — nên
nếu quên regenerate `.pot` sau khi thêm msgid mới vào `.po`, bản dịch
mới **bị âm thầm bỏ qua** dù `.po` đúng cú pháp và `-u`/`--i18n-overwrite`
báo "loading translation file" bình thường (đã verify trực tiếp qua
`odoo shell` + đọc `odoo/tools/translate.py`, không suy đoán). Field
label/help/selection/menu/action/view-term ở dưới **không bị ảnh hưởng**
bởi lỗi này vì hook này ghi thẳng qua ORM (`with_context(lang=...).write()`),
không đi qua `.po`/`.pot` — chỉ message lỗi Python thuần `_()` mới phụ
thuộc `.pot` phải đồng bộ. Cách phòng tránh: mỗi khi thêm msgid code
(`_()`) mới vào `vi.po`, chạy lại
`odoo i18n export -d <db> -l pot -o gsms_core/i18n/gsms_core.pot gsms_core`
để đồng bộ `.pot` trước khi `-u`.

Hook `post_init_fix_translations` chạy 1 lần sau khi cài mới module
(`post_init_hook`, không chạy lại khi `-u`) để tự set trực tiếp qua ORM,
đảm bảo môi trường cài mới (staging/production) không bị thiếu bản dịch
như đã gặp trên máy dev — với DB đã cài từ trước, phải gọi lại hàm này
thủ công qua `odoo shell` (an toàn, idempotent) sau khi `-u`.
"""

# Nhãn chỉ có trong gsms_core, không tìm được bản dịch có sẵn ở model
# khác để tự copy — dịch tay 1 lần, dùng lại cho cả field_description
# lẫn model name tuỳ ngữ cảnh.
FIELD_DESCRIPTION_FIXES = {
    ('gsms.session', 'name'): 'Tên buổi học',
    ('gsms.session', 'weekday'): 'Thứ',
    ('gsms.session', 'time_start'): 'Giờ bắt đầu',
    ('gsms.session', 'time_end'): 'Giờ kết thúc',
    ('gsms.session', 'date_start'): 'Ngày bắt đầu hiệu lực',
    ('gsms.session', 'session_instance_ids'): 'Buổi học',
    ('gsms.session', 'instance_count'): 'Số buổi học',
    ('gsms.session.instance', 'time_start'): 'Giờ bắt đầu',
    ('gsms.session.instance', 'time_end'): 'Giờ kết thúc',
    ('gsms.session.instance', 'attendance_ids'): 'Điểm danh',
    ('gsms.session.instance', 'attendance_count'): 'Số lượt điểm danh',
    ('gsms.attendance', 'session_instance_id'): 'Buổi học',
    ('gsms.class', 'grade_count'): 'Số điểm',
    ('gsms.class', 'conduct_count'): 'Số hạnh kiểm',
    ('gsms.class', 'report_card_count'): 'Số học bạ',
    ('gsms.class', 'session_ids'): 'Lịch buổi',
    ('gsms.class', 'session_count'): 'Số lịch buổi',
    ('gsms.student', 'attendance_count'): 'Số lượt điểm danh',
    ('gsms.grade', 'score'): 'Điểm',
    ('gsms.notification', 'title'): 'Tiêu đề',
    ('gsms.notification', 'body'): 'Nội dung',
    ('gsms.notification', 'notification_type'): 'Loại thông báo',
    ('gsms.notification', 'state'): 'Trạng thái',
    ('gsms.notification', 'scope'): 'Phạm vi',
    ('gsms.notification', 'partner_ids'): 'Người nhận',
    ('gsms.notification', 'sent_date'): 'Ngày gửi',
    ('gsms.notification', 'recipient_count'): 'Số người nhận',
    ('gsms.notification', 'read_count'): 'Số đã đọc',
    ('gsms.feedback', 'code'): 'Mã phiếu',
    ('gsms.feedback', 'subject'): 'Tiêu đề',
    ('gsms.feedback', 'description'): 'Nội dung',
    ('gsms.feedback', 'category'): 'Phân loại',
    ('gsms.feedback', 'state'): 'Trạng thái',
    ('gsms.feedback', 'user_id'): 'Người gửi',
    ('gsms.feedback', 'assigned_user_id'): 'Người phụ trách',
    ('gsms.feedback', 'image_ids'): 'Hình ảnh đính kèm',
    ('gsms.report.card', 'submitted_date'): 'Ngày nộp',
    ('gsms.report.card', 'approved_date'): 'Ngày duyệt',
    ('res.partner', 'gsms_student_ids'): 'Thiếu nhi',
    ('res.partner', 'relationship'): 'Quan hệ',
    ('res.partner', 'student_count'): 'Số thiếu nhi',
    ('res.users', 'gsms_student_ids'): 'Thiếu nhi',
    ('res.users', 'relationship'): 'Quan hệ',
    ('res.users', 'student_count'): 'Số thiếu nhi',
    ('gsms.report.card', 'academic_rank'): 'Học lực',
    ('res.company', 'gsms_rank_excellent_min'): 'Ngưỡng Giỏi',
    ('res.company', 'gsms_rank_good_min'): 'Ngưỡng Khá',
    ('res.company', 'gsms_rank_average_min'): 'Ngưỡng Trung bình',
    # res.config.settings có field_description riêng (không tự copy từ
    # res.company qua _copy_known_translations() vì hàm đó chạy TRƯỚC
    # dict này trong post_init_fix_translations() — set thẳng luôn).
    ('res.config.settings', 'gsms_rank_excellent_min'): 'Ngưỡng Giỏi',
    ('res.config.settings', 'gsms_rank_good_min'): 'Ngưỡng Khá',
    ('res.config.settings', 'gsms_rank_average_min'): 'Ngưỡng Trung bình',
}

MODEL_NAME_FIXES = {
    'gsms.session': 'Lịch buổi hằng tuần',
    'gsms.session.instance': 'Buổi học',
    'gsms.attendance': 'Điểm danh',
    'gsms.grade': 'Điểm',
    'gsms.conduct': 'Hạnh kiểm',
    'gsms.report.card': 'Học bạ',
    'gsms.notification': 'Thông báo',
    'gsms.feedback': 'Góp ý & Phản ánh',
    'gsms.student.edit.request': 'Yêu cầu sửa hồ sơ',
}

MENU_NAME_FIXES = {
    'menu_galilee_parents': 'Phụ huynh',
    'menu_galilee_attendance': 'Điểm danh',
    'menu_galilee_attendance_root': 'Điểm danh',
    'menu_galilee_sessions': 'Lịch buổi',
    'menu_galilee_session_instances': 'Buổi học',
    'menu_galilee_grades_root': 'Điểm & Học bạ',
    'menu_galilee_grades': 'Điểm',
    'menu_galilee_conduct': 'Hạnh kiểm',
    'menu_galilee_report_cards': 'Học bạ',
    'menu_galilee_notifications': 'Thông báo',
    'menu_galilee_report_cards_pending': 'Học bạ cần duyệt',
    'menu_galilee_feedback': 'Góp ý & Phản ánh',
    'menu_galilee_student_edit_requests': 'Yêu cầu sửa hồ sơ',
}

ACTION_WINDOW_NAME_FIXES = {
    'action_gsms_parent': 'Phụ huynh',
    'action_gsms_session': 'Lịch buổi',
    'action_gsms_session_instance': 'Buổi học',
    'action_gsms_attendance': 'Điểm danh',
    'action_gsms_grade': 'Điểm',
    'action_gsms_conduct': 'Hạnh kiểm',
    'action_gsms_report_card': 'Học bạ',
    'action_gsms_notification': 'Thông báo',
    'action_gsms_report_card_pending': 'Học bạ cần duyệt',
    'action_gsms_feedback': 'Góp ý & Phản ánh',
    'action_gsms_student_edit_request': 'Yêu cầu sửa hồ sơ',
}

ACTION_REPORT_NAME_FIXES = {
    'action_report_gsms_report_card': 'Học bạ',
}

CONSTRAINT_MESSAGE_FIXES = {
    'constraint_gsms_grade_student_subject_term_uniq':
        'Học sinh này đã có điểm cho môn học này trong học kỳ này.',
    'constraint_gsms_conduct_student_class_term_uniq':
        'Học sinh này đã có hạnh kiểm cho học kỳ này.',
    'constraint_gsms_report_card_student_academic_year_uniq':
        'Học sinh này đã có học bạ cho năm học này.',
}

SELECTION_FIXES = {
    ('gsms.conduct', 'state', 'good'): 'Tốt',
    ('gsms.conduct', 'state', 'fair'): 'Khá',
    ('gsms.conduct', 'state', 'average'): 'Trung bình',
    ('gsms.conduct', 'state', 'weak'): 'Yếu',
    ('gsms.report.card', 'state', 'draft'): 'Nháp',
    ('gsms.report.card', 'state', 'submitted'): 'Đã nộp',
    ('gsms.report.card', 'state', 'approved'): 'Đã duyệt',
    ('gsms.report.card', 'state', 'rejected'): 'Bị từ chối',
    ('gsms.report.card', 'conclusion', 'promoted'): 'Lên lớp',
    ('gsms.report.card', 'conclusion', 'reconsider'): 'Xét lại',
    ('gsms.report.card', 'conclusion', 'held_back'): 'Ở lại',
    ('gsms.notification', 'notification_type', 'normal'): 'Thường',
    ('gsms.notification', 'notification_type', 'important'): 'Quan trọng',
    ('gsms.notification', 'state', 'draft'): 'Nháp',
    ('gsms.notification', 'state', 'sent'): 'Đã gửi',
    ('gsms.notification', 'scope', 'company'): 'Toàn trường',
    ('gsms.notification', 'scope', 'level'): 'Khối',
    ('gsms.notification', 'scope', 'class'): 'Lớp',
    ('gsms.notification', 'scope', 'custom'): 'Nhóm cụ thể',
    ('res.partner', 'relationship', 'father'): 'Cha',
    ('res.partner', 'relationship', 'mother'): 'Mẹ',
    ('res.partner', 'relationship', 'other'): 'Người giám hộ khác',
    ('gsms.report.card', 'academic_rank', 'excellent'): 'Giỏi',
    ('gsms.report.card', 'academic_rank', 'good'): 'Khá',
    ('gsms.report.card', 'academic_rank', 'average'): 'Trung bình',
    ('gsms.report.card', 'academic_rank', 'weak'): 'Yếu',
    ('gsms.feedback', 'category', 'academic'): 'Học vụ',
    ('gsms.feedback', 'category', 'pastoral'): 'Mục vụ',
    ('gsms.feedback', 'category', 'youth_group'): 'Sinh hoạt xứ đoàn',
    ('gsms.feedback', 'category', 'technical'): 'Kỹ thuật',
    ('gsms.feedback', 'category', 'other'): 'Khác',
    ('gsms.feedback', 'state', 'new'): 'Mới',
    ('gsms.feedback', 'state', 'in_progress'): 'Đang xử lý',
    ('gsms.feedback', 'state', 'resolved'): 'Đã giải quyết',
    ('gsms.feedback', 'state', 'closed'): 'Đã đóng',
    ('gsms.student.edit.request', 'state', 'submitted'): 'Chờ duyệt',
    ('gsms.student.edit.request', 'state', 'approved'): 'Đã duyệt',
    ('gsms.student.edit.request', 'state', 'rejected'): 'Bị từ chối',
}

# Cụm nguồn -> tiếng Việt, áp dụng bằng cách thay thế chuỗi con lên TỪNG
# "term" thật mà Odoo tự trích qua `field.get_trans_terms(arch)` — nhiều
# term không phải chỉ đúng phần chữ hiển thị mà là cả khối multi-line
# gồm nhiều thẻ tĩnh liền kề (span/i không có t-field/t-esc ở giữa bị
# gộp chung 1 term), nên set qua msgid ngắn thông thường theo cách cũ
# (dict cố định theo view) đã xác nhận SAI/im lặng bỏ qua một số term —
# xem `docs/giai-doan-3-diem-hoc-ba.md` mục 6, cập nhật 2026-08-13.
VIEW_TERM_REPLACEMENTS = {
    'Submit': 'Nộp', 'Approve': 'Duyệt', 'Reject': 'Từ chối',
    'Recompute Rank': 'Tính lại học lực',
    'Academic Rank Thresholds': 'Ngưỡng học lực',
    'Search Grades': 'Tìm kiếm Điểm', 'Search Conduct': 'Tìm kiếm Hạnh kiểm',
    'Search Report Cards': 'Tìm kiếm Học bạ',
    '<strong>Academic Year:</strong>': '<strong>Năm học:</strong>',
    '<strong>Average Score:</strong>': '<strong>Điểm trung bình:</strong>',
    '<strong>Class:</strong>': '<strong>Lớp:</strong>',
    '<strong>Conclusion:</strong>': '<strong>Kết luận:</strong>',
    '<strong>Status:</strong>': '<strong>Trạng thái:</strong>',
    '<strong>Student:</strong>': '<strong>Học sinh:</strong>',
    'Search Sessions': 'Tìm kiếm Lịch buổi', 'Archived': 'Đã lưu trữ',
    'Class': 'Lớp', 'Term': 'Học kỳ', 'Weekday': 'Thứ', 'School': 'Trường',
    'Session Instances': 'Buổi học', 'Session Instance': 'Buổi học',
    'Sessions': 'Lịch buổi', 'Session': 'Lịch buổi',
    'Generate Instances': 'Tạo buổi học', 'Instances': 'Buổi học',
    'Attendance': 'Điểm danh',
    'Search Session Instances': 'Tìm kiếm Buổi học',
    'Planned': 'Dự kiến', 'Done': 'Hoàn thành', 'Cancelled': 'Đã hủy',
    'Status': 'Trạng thái', 'Date': 'Ngày',
    'Search Attendance': 'Tìm kiếm Điểm danh',
    'Present': 'Có mặt', 'Absent': 'Vắng', 'Late': 'Muộn',
    'Excused': 'Có phép', 'Early Leave': 'Về sớm',
    'Report Card': 'Học bạ', 'Grades': 'Điểm', 'Conduct': 'Hạnh kiểm',
    'Subject': 'Môn học', 'Score': 'Điểm', 'Draft': 'Nháp',
    'Academic Year': 'Năm học',
    'Notifications': 'Thông báo', 'Notification': 'Thông báo',
    'Send': 'Gửi', 'Sent': 'Đã gửi',
    'Search Notifications': 'Tìm kiếm Thông báo', 'Important': 'Quan trọng',
    'Recipients': 'Người nhận', 'Read': 'Đã đọc',
    'Scope': 'Phạm vi', 'Type': 'Loại',
    'Partners who have not read this notification yet':
        'Những người chưa đọc thông báo này',
    'Partners who have read this notification':
        'Những người đã đọc thông báo này',
    'Search Feedback': 'Tìm kiếm Góp ý & Phản ánh',
    'Feedback': 'Góp ý & Phản ánh',
    'In Progress': 'Đang xử lý',
    'Resolved': 'Đã giải quyết',
    'Closed': 'Đã đóng',
    'Start': 'Bắt đầu xử lý',
    'Resolve': 'Giải quyết',
    'Close': 'Đóng',
    'Reopen': 'Mở lại',
    'New': 'Mới',
}

# Riêng cho gsms.student.edit.request: "Submitted"/"Approved"/"Rejected"
# CHỈ áp dụng cho view search của model này (list truyền riêng cho
# _fix_view_terms bên dưới) — không gộp vào VIEW_TERM_REPLACEMENTS dùng
# chung ở trên vì "Approved"/"Rejected" trùng khả năng xuất hiện ở view
# khác (vd. gsms.report.card cũng có state approved/rejected nhưng nghĩa
# tiếng Việt khác ngữ cảnh — "Đã duyệt"/"Bị từ chối" tình cờ trùng nghĩa
# ở đây nhưng vẫn tách riêng cho an toàn/rõ ràng phạm vi).
STUDENT_EDIT_REQUEST_VIEW_XMLIDS = ['view_gsms_student_edit_request_search']
STUDENT_EDIT_REQUEST_VIEW_TERM_REPLACEMENTS = dict(VIEW_TERM_REPLACEMENTS, **{
    'Submitted': 'Chờ duyệt',
    'Approved': 'Đã duyệt',
    'Rejected': 'Bị từ chối',
})

VIEW_XMLIDS = [
    'view_gsms_report_card_form', 'view_gsms_grade_search',
    'view_gsms_conduct_search', 'view_gsms_report_card_search',
    'report_gsms_report_card_document',
    'view_gsms_session_tree', 'view_gsms_session_form', 'view_gsms_session_search',
    'view_gsms_session_instance_tree', 'view_gsms_session_instance_form',
    'view_gsms_session_instance_search',
    'view_gsms_attendance_tree', 'view_gsms_attendance_form', 'view_gsms_attendance_search',
    'view_gsms_notification_tree', 'view_gsms_notification_form',
    'view_gsms_notification_search',
    'view_gsms_res_config_settings_form', 'view_company_form_inherit_gsms_core',
    'view_gsms_feedback_list', 'view_gsms_feedback_form', 'view_gsms_feedback_search',
]


def _fix_view_terms(env, module, xmlids, replacements):
    for xmlid in xmlids:
        view = env.ref('%s.%s' % (module, xmlid), raise_if_not_found=False)
        if not view:
            continue
        terms = view._fields['arch_db'].get_trans_terms(view.arch_db)
        # Thay thế theo thứ tự key DÀI trước (longest-match-first): tránh key
        # ngắn ("Student") thay thế nhầm vào trong key dài ("Student List" ->
        # "Thiếu nhi List") — gặp thật trên ô "Student List" ở gsms_class_detail.
        ordered = sorted(replacements.items(), key=lambda kv: -len(kv[0]))
        translations = {}
        for term in terms:
            new_term = term
            for en, vi in ordered:
                if en in new_term:
                    new_term = new_term.replace(en, vi)
            if new_term != term:
                translations[term] = new_term
        if translations:
            view.update_field_translations('arch_db', {'vi_VN': translations})


def _copy_known_translations(env):
    """Với mọi field_description/help của model gsms.*/res.partner/
    res.users đang thiếu vi_VN, nếu có model/field KHÁC trong toàn hệ
    thống (kể cả module core) đã dịch đúng cùng 1 chuỗi nguồn en_US thì
    copy lại — xử lý phần lớn field kế thừa chuẩn (id, name, active,
    create_date, message_ids...) mà không cần liệt kê tay từng field.
    """
    cr = env.cr

    def build_dict(table, column):
        cr.execute(
            "SELECT DISTINCT {0}->>'en_US', {0}->>'vi_VN' FROM {1} "
            "WHERE {0} ? 'vi_VN' AND {0}->>'vi_VN' != ''".format(column, table)
        )
        result = {}
        for en, vi in cr.fetchall():
            if en and vi and en not in result:
                result[en] = vi
        return result

    field_dict = build_dict('ir_model_fields', 'field_description')
    help_dict = build_dict('ir_model_fields', 'help')

    Field = env['ir.model.fields']
    cr.execute("""
        SELECT id, field_description->>'en_US' FROM ir_model_fields
        WHERE (model LIKE 'gsms.%%' OR model IN ('res.partner', 'res.users'))
          AND (field_description ? 'vi_VN') IS NOT TRUE
          AND field_description ? 'en_US'
    """)
    for fid, en in cr.fetchall():
        vi = field_dict.get(en)
        if vi:
            Field.browse(fid).with_context(lang='vi_VN').write({'field_description': vi})

    cr.execute("""
        SELECT id, help->>'en_US' FROM ir_model_fields
        WHERE (model LIKE 'gsms.%%' OR model IN ('res.partner', 'res.users'))
          AND help IS NOT NULL AND help->>'en_US' IS NOT NULL AND help->>'en_US' != ''
          AND (help ? 'vi_VN') IS NOT TRUE
    """)
    for fid, en in cr.fetchall():
        vi = help_dict.get(en)
        if vi:
            Field.browse(fid).with_context(lang='vi_VN').write({'help': vi})


def post_init_fix_translations(env):
    if not env['res.lang']._lang_get('vi_VN'):
        return

    _copy_known_translations(env)

    Field = env['ir.model.fields']
    for (model, name), label in FIELD_DESCRIPTION_FIXES.items():
        rec = Field.search([('model', '=', model), ('name', '=', name)])
        if rec:
            rec.with_context(lang='vi_VN').write({'field_description': label})

    Model = env['ir.model']
    for model, label in MODEL_NAME_FIXES.items():
        rec = Model.search([('model', '=', model)])
        if rec:
            rec.with_context(lang='vi_VN').write({'name': label})

    for xmlid, label in MENU_NAME_FIXES.items():
        rec = env.ref('gsms_core.%s' % xmlid, raise_if_not_found=False)
        if rec:
            rec.with_context(lang='vi_VN').write({'name': label})

    for xmlid, label in ACTION_WINDOW_NAME_FIXES.items():
        rec = env.ref('gsms_core.%s' % xmlid, raise_if_not_found=False)
        if rec:
            rec.with_context(lang='vi_VN').write({'name': label})

    for xmlid, label in ACTION_REPORT_NAME_FIXES.items():
        rec = env.ref('gsms_core.%s' % xmlid, raise_if_not_found=False)
        if rec:
            rec.with_context(lang='vi_VN').write({'name': label})

    for xmlid, label in CONSTRAINT_MESSAGE_FIXES.items():
        rec = env.ref('gsms_core.%s' % xmlid, raise_if_not_found=False)
        if rec:
            rec.with_context(lang='vi_VN').write({'message': label})

    Selection = env['ir.model.fields.selection']
    for (model, field, value), label in SELECTION_FIXES.items():
        sel = Selection.search([
            ('field_id.model', '=', model), ('field_id.name', '=', field),
            ('value', '=', value),
        ])
        if sel:
            sel.with_context(lang='vi_VN').write({'name': label})

    _fix_view_terms(env, 'gsms_core', VIEW_XMLIDS, VIEW_TERM_REPLACEMENTS)
    _fix_view_terms(
        env, 'gsms_core', STUDENT_EDIT_REQUEST_VIEW_XMLIDS,
        STUDENT_EDIT_REQUEST_VIEW_TERM_REPLACEMENTS,
    )
