# -*- coding: utf-8 -*-
import base64

from odoo import _, fields, http
from odoo.http import request

from .gsms_common import GsmsPortalTermMixin


class GsmsStudentPortal(GsmsPortalTermMixin, http.Controller):
    """Portal Học sinh & Phụ huynh (xem docs/giai-doan-10-portal-hoc-sinh-
    phu-huynh.md mục 5).

    Mọi route: `type='http', auth='user', website=True, sitemap=False`.
    Ngôn ngữ hiển thị do framework `website=True` tự set theo URL (`/vi/`)
    /cookie/session — không tự ép theo `res.users.lang` (xem
    `GsmsPortalTermMixin._apply_portal_lang`, gọi khi dropdown Language
    đổi để cập nhật session/cookie ngay). Resolve theo id luôn dùng
    `env['model'].search([('id', '=', x)])`, không
    `browse().exists()` — tránh lộ AccessError 500 (đúng convention
    `gsms_website.py`). Bảo mật do `ir.rule` trong `gsms_core` đảm nhiệm,
    controller chỉ lo UX (child switcher + nhớ lựa chọn qua request.session).
    """

    def _is_student_parent(self):
        user = request.env.user
        return (user.has_group('gsms_core.group_student')
                or user.has_group('gsms_core.group_parent'))

    def _get_current_student(self, student_id=None):
        # Reset (nút "Switch" ở trang chủ): bỏ lựa chọn đang nhớ trong
        # session để hiện lại khối chọn con.
        if request.params.get('reset'):
            request.session.pop('gsms_student_portal_student_id', None)
            return self.env['gsms.student']
        # search([]): ir.rule tự lọc chỉ trả về học sinh mà user hiện tại
        # được phép xem (Student: chính mình; Parent: các con). Không thêm
        # domain thủ công (CLAUDE.md mục 3.2).
        allowed = request.env['gsms.student'].search([])
        if student_id:
            try:
                student_id = int(student_id)
            except (TypeError, ValueError):
                student_id = None
        if student_id and student_id in allowed.ids:
            request.session['gsms_student_portal_student_id'] = student_id
            return allowed.filtered(lambda s: s.id == student_id)
        saved_id = request.session.get('gsms_student_portal_student_id')
        if saved_id and saved_id in allowed.ids:
            return allowed.filtered(lambda s: s.id == saved_id)
        if len(allowed) == 1:
            return allowed
        return self.env['gsms.student']  # rỗng -> render khối chọn con

    def _render_child_selector(self, title):
        allowed = request.env['gsms.student'].search([])
        return request.render('gsms_portal.student_child_selector', {
            'students': allowed,
            'page_title': title,
            'active_nav': 'home',
        })

    # ====================================================================
    # Trang chủ + chọn con
    # ====================================================================

    @http.route('/student', type='http', auth='user', website=True, sitemap=False)
    def home(self, student_id=None, **kwargs):
        if not self._is_student_parent():
            return request.not_found()
        student = self._get_current_student(student_id)
        if not student:
            return self._render_child_selector(_('My Profile'))
        classes = student.enrollment_ids.filtered('active').class_id
        guardian_ids = student.guardian_ids
        return request.render('gsms_portal.student_home', {
            'student': student,
            'classes': classes,
            'guardian_count': len(guardian_ids),
            'page_title': _('My Profile'),
            'active_nav': 'home',
        })

    # ====================================================================
    # Hồ sơ
    # ====================================================================

    @http.route('/student/profile', type='http', auth='user', website=True, sitemap=False)
    def profile(self, student_id=None, **kwargs):
        if not self._is_student_parent():
            return request.not_found()
        student = self._get_current_student(student_id)
        if not student:
            return self._render_child_selector(_('Profile'))
        return request.render('gsms_portal.student_profile', {
            'student': student,
            'page_title': _('Profile'),
            'active_nav': 'home',
        })

    # ====================================================================
    # Tài khoản (đổi ngôn ngữ/avatar trên res.users, không ghi gsms.student)
    # ====================================================================

    @http.route('/student/account', type='http', auth='user', website=True,
                sitemap=False, methods=['GET'])
    def account(self, **kwargs):
        if not self._is_student_parent():
            return request.not_found()
        langs = request.env['res.lang'].search([('active', '=', True)])
        return request.render('gsms_portal.student_account', {
            'langs': langs,
            'page_title': _('Account'),
            'active_nav': 'account',
        })

    @http.route('/student/account', type='http', auth='user', website=True,
                sitemap=False, methods=['POST'], csrf=True)
    def account_update(self, lang=None, **kwargs):
        user = request.env.user
        lang_changed = bool(lang and lang != user.lang)
        if lang_changed:
            # res.users tự sửa được giới hạn field; sudo() để ghi đúng
            # ngôn ngữ/avatar của chính user đang đăng nhập (pattern đã
            # dùng cho account_update Teacher).
            user.sudo().write({'lang': lang})
            self._apply_portal_lang(lang)
        avatar_file = request.httprequest.files.get('avatar')
        if avatar_file and avatar_file.filename:
            user.sudo().write({'image_1920': base64.b64encode(avatar_file.read())})
        if lang_changed:
            return request.redirect(self._lang_prefixed_url('/student/account', lang))
        return request.redirect('/student/account')

    # ====================================================================
    # Lịch học & điểm danh
    # ====================================================================

    @http.route('/student/schedule', type='http', auth='user', website=True, sitemap=False)
    def schedule(self, student_id=None, **kwargs):
        if not self._is_student_parent():
            return request.not_found()
        student = self._get_current_student(student_id)
        if not student:
            return self._render_child_selector(_('Schedule'))
        classes = student.enrollment_ids.filtered('active').class_id
        sessions = request.env['gsms.session'].search([('class_id', 'in', classes.ids)])
        format_hour = request.env['gsms.session']._format_hour
        # day: [{label, sessions: [dict, ...]}] — duyệt theo thứ tự
        # selection (Mon..Sun) để giữ thứ tự lịch, không cần sort.
        days = []
        # _description_selection() (không phải `.selection` tĩnh) để lấy
        # đúng nhãn đã dịch trong ir.model.fields.selection theo ngôn ngữ
        # hiện tại — `.selection` trả về list gốc tiếng Anh trong code
        # Python, bỏ qua bản dịch dù đã có sẵn trong DB.
        for week_code, label in request.env['gsms.session']._fields['weekday']._description_selection(request.env):
            day_sessions = [
                {
                    'subject': s.subject_id.name or s.class_id.name,
                    'class_name': s.class_id.name,
                    'time': format_hour(s.time_start),
                }
                for s in sessions if s.weekday == week_code
            ]
            if day_sessions:
                days.append({'label': label, 'sessions': day_sessions})
        return request.render('gsms_portal.student_schedule', {
            'student': student,
            'days': days,
            'page_title': _('Schedule'),
            'active_nav': 'schedule',
        })

    @http.route('/student/attendance', type='http', auth='user', website=True, sitemap=False)
    def attendance(self, student_id=None, term_id=None, **kwargs):
        if not self._is_student_parent():
            return request.not_found()
        student = self._get_current_student(student_id)
        if not student:
            return self._render_child_selector(_('Attendance'))
        classes = student.enrollment_ids.filtered('active').class_id
        term = self._get_class_terms(classes, term_id) if classes else request.env['gsms.term']
        recordset = request.env['gsms.attendance'].search([('student_id', '=', student.id)])
        if term:
            recordset = recordset.filtered(
                lambda a: a.date and term.date_start <= a.date <= term.date_end,
            )
        state_options = [
            ('present', _('Present'), 'fa-check'),
            ('late', _('Late'), 'fa-clock-o'),
            ('excused', _('Excused'), 'fa-file-text-o'),
            ('absent', _('Absent'), 'fa-times'),
        ]
        summary = {
            'present': sum(1 for a in recordset if a.state == 'present'),
            'late': sum(1 for a in recordset if a.state == 'late'),
            'excused': sum(1 for a in recordset if a.state == 'excused'),
            'absent': sum(1 for a in recordset if a.state == 'absent'),
        }
        return request.render('gsms_portal.student_attendance', {
            'student': student,
            'terms': classes.academic_year_id.term_ids if classes else request.env['gsms.term'],
            'term': term,
            'records': recordset.sorted(lambda a: a.date, reverse=True),
            'state_options': state_options,
            'summary': summary,
            'page_title': _('Attendance'),
            'active_nav': 'schedule',
        })

    # ====================================================================
    # Điểm, hạnh kiểm, học bạ
    # ====================================================================

    @http.route('/student/grades', type='http', auth='user', website=True, sitemap=False)
    def grades(self, student_id=None, **kwargs):
        if not self._is_student_parent():
            return request.not_found()
        student = self._get_current_student(student_id)
        if not student:
            return self._render_child_selector(_('Grades'))
        grades = request.env['gsms.grade'].search([('student_id', '=', student.id)])
        # nhóm theo term -> [(term, [grade,...])]
        by_term = {}
        for grade in grades:
            by_term.setdefault(grade.term_id, []).append(grade)
        terms = sorted(by_term.keys(), key=lambda t: t.date_start or t.date_end or t.id)
        return request.render('gsms_portal.student_grades', {
            'student': student,
            'by_term': [(t, by_term[t]) for t in terms],
            'page_title': _('Grades'),
            'active_nav': 'grades',
        })

    @http.route('/student/report-card', type='http', auth='user', website=True, sitemap=False)
    def report_card(self, student_id=None, **kwargs):
        if not self._is_student_parent():
            return request.not_found()
        student = self._get_current_student(student_id)
        if not student:
            return self._render_child_selector(_('Report Card'))
        # Chỉ hiện học bạ đã duyệt — Student/Parent không cần thấy trạng
        # thái nội bộ duyệt (docs/giai-doan-10-*.md mục 5.3).
        cards = request.env['gsms.report.card'].search([
            ('student_id', '=', student.id),
            ('state', '=', 'approved'),
        ])
        # _description_selection() để lấy nhãn đã dịch (xem comment ở
        # route schedule() phía trên — cùng bug).
        rank_labels = dict(request.env['gsms.report.card']._fields['academic_rank']._description_selection(request.env))
        conduct_labels = dict(request.env['gsms.conduct']._fields['state']._description_selection(request.env))
        conclusion_labels = dict(request.env['gsms.report.card']._fields['conclusion']._description_selection(request.env))
        return request.render('gsms_portal.student_report_card', {
            'student': student,
            'cards': cards,
            'rank_labels': rank_labels,
            'conduct_labels': conduct_labels,
            'conclusion_labels': conclusion_labels,
            'page_title': _('Report Card'),
            'active_nav': 'grades',
        })
