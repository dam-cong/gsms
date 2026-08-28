# -*- coding: utf-8 -*-
import base64
import json
import os

from markupsafe import Markup, escape
from odoo import _, fields, http
from odoo.exceptions import AccessError, UserError
from odoo.http import request
from odoo.modules import get_module_path


class GsmsWebsite(http.Controller):

    def _get_current_term(self, classes):
        """Find the academic term containing today's date for these classes,
        or fall back to the latest term."""
        today = fields.Date.context_today(request.env.user)
        terms = classes.mapped('academic_year_id.term_ids')
        current = terms.filtered(
            lambda t: t.date_start and t.date_end and t.date_start <= today <= t.date_end,
        )
        return current[:1] or terms[:1]

    @http.route('/gsms', type='http', auth='user', website=True, sitemap=False)
    def home(self, **kwargs):
        # website=True mặc định render theo ngôn ngữ của Website (cookie/
        # config), không theo res.users.lang — ép lại theo ngôn ngữ của
        # user đang đăng nhập để Portal luôn đúng ngôn ngữ của họ.
        request.update_context(lang=request.env.user.lang)
        classes = request.env['gsms.class'].search([])
        students = classes.enrollment_ids.filtered('active').student_id
        today = fields.Date.context_today(request.env.user)
        today_instances = request.env['gsms.session.instance'].search([
            ('session_id.class_id', 'in', classes.ids),
            ('date', '=', today),
            ('state', '!=', 'cancelled'),
        ])

        # Dashboard stats — embedded as JSON for Chart.js
        dashboard_data = self._compute_dashboard_stats(classes, students, today)
        dashboard_data_json = json.dumps(dashboard_data)

        return request.render('gsms_portal.gsms_home', {
            'classes': classes,
            'student_count': len(students),
            'today_instances': today_instances,
            'dashboard_data_json': Markup(dashboard_data_json),
            'dashboard_data': dashboard_data,
            'active_nav': 'home',
        })

    def _compute_dashboard_stats(self, classes, students, today):
        env = request.env
        Attendance = env['gsms.attendance']
        Conduct = env['gsms.conduct']

        # --- Attendance today breakdown by state ---
        today_instances = env['gsms.session.instance'].search([
            ('session_id.class_id', 'in', classes.ids),
            ('date', '=', today),
            ('state', '!=', 'cancelled'),
        ])
        today_attendances = Attendance.search([
            ('session_instance_id', 'in', today_instances.ids),
        ])
        breakdown = {'present': 0, 'late': 0, 'absent': 0, 'excused': 0}
        for att in today_attendances:
            state = att.state
            if state in breakdown:
                breakdown[state] += 1
        total_today = sum(breakdown.values())
        attendance_today_pct = round(
            breakdown['present'] / total_today * 100, 1,
        ) if total_today else 0

        # --- Class attendance ranking (current semester) ---
        term = self._get_current_term(classes)
        class_ranking = []
        for cls in classes:
            cls_instances = env['gsms.session.instance'].search([
                ('session_id.class_id', '=', cls.id),
                ('state', '=', 'done'),
            ])
            if term:
                cls_instances = cls_instances.filtered(
                    lambda i: i.date and term.date_start <= i.date <= term.date_end,
                )
            cls_atts = Attendance.search([
                ('session_instance_id', 'in', cls_instances.ids),
            ])
            cls_total = len(cls_atts)
            cls_present = sum(1 for a in cls_atts if a.is_present)
            rate = round(cls_present / cls_total * 100, 1) if cls_total else 0
            class_ranking.append({
                'name': cls.name,
                'rate': rate,
            })
        class_ranking.sort(key=lambda c: c['rate'], reverse=True)

        # --- Conduct distribution (current semester) ---
        conduct_domain = [('class_id', 'in', classes.ids)]
        if term:
            conduct_domain.append(('term_id', '=', term.id))
        conduct_records = Conduct.search(conduct_domain)
        conduct_labels = {'good': 'Good', 'fair': 'Fair', 'average': 'Average', 'weak': 'Weak'}
        conduct_distribution = {label: 0 for label in conduct_labels.values()}
        for c in conduct_records:
            label = conduct_labels.get(c.state, c.state)
            conduct_distribution[label] += 1

        # --- Students of concern: >=3 absences OR weak conduct ---
        students_of_concern = self._get_students_of_concern(classes, term)

        return {
            'attendance_today_pct': attendance_today_pct,
            'attendance_today_breakdown': breakdown,
            'class_attendance_ranking': class_ranking,
            'conduct_distribution': conduct_distribution,
            'students_of_concern': students_of_concern,
        }

    def _get_students_of_concern(self, classes, term):
        """Find students with >=3 absences in the semester OR weak conduct."""
        env = request.env
        Attendance = env['gsms.attendance']
        Conduct = env['gsms.conduct']
        Enrollment = env['gsms.enrollment']

        # Get all active students in these classes
        enrollments = Enrollment.search([
            ('class_id', 'in', classes.ids),
        ])
        all_student_ids = set(enrollments.filtered('active').student_id.ids)

        concern_students = {}  # student_id -> {name, mshs, reasons}

        # >=3 absences in current semester
        if term:
            absent_attendances = Attendance.search([
                ('class_id', 'in', classes.ids),
                ('state', '=', 'absent'),
                ('date', '>=', term.date_start),
                ('date', '<=', term.date_end),
            ])
            from collections import Counter
            absence_counts = Counter(a.student_id.id for a in absent_attendances)
            for sid, count in absence_counts.items():
                if count >= 3 and sid in all_student_ids:
                    student = env['gsms.student'].browse(sid)
                    concern_students[sid] = {
                        'name': student.name,
                        'mshs': student.mshs or '',
                        'reasons': [_("Absent %(count)s times", count=count)],
                        'absence_count': count,
                    }

        # Weak conduct in current semester
        conduct_domain = [
            ('class_id', 'in', classes.ids),
            ('state', '=', 'weak'),
        ]
        if term:
            conduct_domain.append(('term_id', '=', term.id))
        weak_conducts = Conduct.search(conduct_domain)
        for c in weak_conducts:
            sid = c.student_id.id
            if sid in all_student_ids:
                if sid in concern_students:
                    concern_students[sid]['reasons'].append(_("Weak conduct"))
                else:
                    concern_students[sid] = {
                        'name': c.student_id.name,
                        'mshs': c.student_id.mshs or '',
                        'reasons': [_("Weak conduct")],
                    }

        # Sort by total absence count descending
        result = sorted(
            concern_students.values(),
            key=lambda s: -s.get('absence_count', 0),
        )
        return result

    @http.route('/gsms/students-of-concern', type='http', auth='user', website=True, sitemap=False)
    def students_of_concern(self, **kwargs):
        request.update_context(lang=request.env.user.lang)
        classes = request.env['gsms.class'].search([])
        term = self._get_current_term(classes)
        students = self._get_students_of_concern(classes, term)
        return request.render('gsms_portal.gsms_students_of_concern', {
            'students': students,
            'term': term,
            'active_nav': 'home',
        })

    @http.route('/gsms/classes', type='http', auth='user', website=True, sitemap=False)
    def classes(self, **kwargs):
        request.update_context(lang=request.env.user.lang)
        classes = request.env['gsms.class'].search([])
        return request.render('gsms_portal.gsms_classes', {
            'classes': classes,
            'active_nav': 'classes',
        })

    @http.route('/gsms/classes/<int:class_id>', type='http', auth='user', website=True, sitemap=False)
    def class_detail(self, class_id, **kwargs):
        request.update_context(lang=request.env.user.lang)
        klass = request.env['gsms.class'].search([('id', '=', class_id)])
        if not klass:
            return request.not_found()
        homeroom = klass.class_teacher_ids.filtered(lambda t: t.role == 'homeroom')
        homeroom_teacher = homeroom[:1].teacher_id if homeroom else False
        return request.render('gsms_portal.gsms_class_detail', {
            'klass': klass,
            'homeroom_teacher': homeroom_teacher,
            'active_nav': 'classes',
            'can_manage_grades': self._can_manage_grades(),
        })

    @http.route('/gsms/classes/<int:class_id>/students', type='http', auth='user', website=True, sitemap=False)
    def class_students(self, class_id, **kwargs):
        request.update_context(lang=request.env.user.lang)
        klass = request.env['gsms.class'].search([('id', '=', class_id)])
        if not klass:
            return request.not_found()
        homeroom = klass.class_teacher_ids.filtered(lambda t: t.role == 'homeroom')
        homeroom_teacher = homeroom[:1].teacher_id if homeroom else False
        enrollments = request.env['gsms.enrollment'].search([('class_id', '=', klass.id)])
        students = enrollments.filtered('active').student_id
        return request.render('gsms_portal.gsms_class_students', {
            'klass': klass,
            'homeroom_teacher': homeroom_teacher,
            'students': students,
            'active_nav': 'classes',
            'can_manage_grades': self._can_manage_grades(),
        })

    def _can_manage_grades(self):
        # Nhập điểm/hạnh kiểm/nộp học bạ qua Portal chỉ dành cho Teacher
        # (và các role quản lý dùng chung layout Web Client, hiếm khi qua
        # đây) — Student/Parent xem học bạ để dành giai đoạn sau (đã chốt
        # ở docs/giai-doan-3-diem-hoc-ba.md mục "Phạm vi"), chưa có UI.
        user = request.env.user
        return not (
            user.has_group('gsms_core.group_student')
            or user.has_group('gsms_core.group_parent')
        )

    @http.route('/gsms/classes/<int:class_id>/sessions', type='http', auth='user', website=True, sitemap=False)
    def class_sessions(self, class_id, **kwargs):
        request.update_context(lang=request.env.user.lang)
        klass = request.env['gsms.class'].search([('id', '=', class_id)])
        if not klass:
            return request.not_found()
        return request.render('gsms_portal.gsms_class_sessions', {
            'klass': klass,
            'sessions': klass.session_ids,
            'active_nav': 'classes',
        })

    def _get_class_term(self, klass, term_id=None):
        terms = klass.academic_year_id.term_ids
        if term_id:
            try:
                term_id = int(term_id)
            except (TypeError, ValueError):
                term_id = None
        if term_id:
            requested = terms.filtered(lambda t: t.id == term_id)
            if requested:
                return requested
        today = fields.Date.context_today(request.env.user)
        current = terms.filtered(
            lambda t: t.date_start and t.date_end and t.date_start <= today <= t.date_end,
        )
        return current[:1] or terms[:1]

    @http.route('/gsms/classes/<int:class_id>/grades', type='http', auth='user', website=True, sitemap=False)
    def class_grades(self, class_id, term_id=None, subject_ids=None, **kwargs):
        request.update_context(lang=request.env.user.lang)
        if not self._can_manage_grades():
            return request.not_found()
        klass = request.env['gsms.class'].search([('id', '=', class_id)])
        if not klass:
            return request.not_found()
        term = self._get_class_term(klass, term_id)
        all_subjects = request.env['gsms.subject'].search([('level_id', '=', klass.level_id.id)])
        selected_ids = []
        if subject_ids:
            for part in subject_ids.split(','):
                part = part.strip()
                if part.isdigit():
                    selected_ids.append(int(part))
        selected_subjects = all_subjects.filtered(lambda s: s.id in selected_ids)
        subjects = selected_subjects
        students = klass.enrollment_ids.filtered('active').student_id
        grades = request.env['gsms.grade'].search([
            ('class_id', '=', klass.id), ('term_id', '=', term.id),
            ('subject_id', 'in', subjects.ids),
        ]) if term and subjects else request.env['gsms.grade']
        grade_by_key = {(grade.student_id.id, grade.subject_id.id): grade for grade in grades}
        return request.render('gsms_portal.gsms_class_grades', {
            'klass': klass,
            'terms': klass.academic_year_id.term_ids,
            'term': term,
            'all_subjects': all_subjects,
            'subjects': subjects,
            'selected_subjects': selected_subjects,
            'students': students,
            'grade_by_key': grade_by_key,
            'active_nav': 'classes',
        })

    @http.route('/gsms/classes/<int:class_id>/grades/save', type='jsonrpc', auth='user', website=True)
    def class_grades_save(self, class_id, term_id, scores=None):
        if not self._can_manage_grades():
            return {'ok': False, 'error': 'forbidden'}
        klass = request.env['gsms.class'].search([('id', '=', class_id)])
        term = request.env['gsms.term'].search([('id', '=', term_id)])
        if not klass or not term:
            return {'ok': False, 'error': 'not_found'}
        Grade = request.env['gsms.grade']
        for key, score in (scores or {}).items():
            student_id, subject_id = (int(part) for part in key.split('_'))
            grade = Grade.search([
                ('student_id', '=', student_id), ('class_id', '=', klass.id),
                ('subject_id', '=', subject_id), ('term_id', '=', term.id),
            ], limit=1)
            if score in (None, ''):
                # unlink không nằm trong ACL của teacher (chỉ read/write/
                # create) — xoá điểm khi giáo lý viên xoá trắng ô là thao
                # tác hợp lệ trên đúng bản ghi đã tìm qua ir.rule ở trên,
                # dùng sudo() để thực hiện (cùng lý do với account_update).
                grade.sudo().unlink()
                continue
            if grade:
                grade.score = float(score)
            else:
                Grade.create({
                    'student_id': student_id, 'class_id': klass.id,
                    'subject_id': subject_id, 'term_id': term.id,
                    'score': float(score),
                })
        return {'ok': True}

    @http.route('/gsms/classes/<int:class_id>/conduct', type='http', auth='user', website=True, sitemap=False)
    def class_conduct(self, class_id, term_id=None, **kwargs):
        request.update_context(lang=request.env.user.lang)
        if not self._can_manage_grades():
            return request.not_found()
        klass = request.env['gsms.class'].search([('id', '=', class_id)])
        if not klass:
            return request.not_found()
        term = self._get_class_term(klass, term_id)
        students = klass.enrollment_ids.filtered('active').student_id
        conducts = request.env['gsms.conduct'].search([
            ('class_id', '=', klass.id), ('term_id', '=', term.id),
        ]) if term else request.env['gsms.conduct']
        conduct_by_student = {conduct.student_id.id: conduct for conduct in conducts}
        # Nhãn sinh trong request (không phải hằng số module-level) để dịch
        # đúng theo ngôn ngữ user hiện tại — cùng lý do với route attendance.
        state_options = [
            ('good', _('Good'), 'fa-smile-o'),
            ('fair', _('Fair'), 'fa-meh-o'),
            ('average', _('Average'), 'fa-frown-o'),
            ('weak', _('Weak'), 'fa-thumbs-o-down'),
        ]
        return request.render('gsms_portal.gsms_class_conduct', {
            'klass': klass,
            'terms': klass.academic_year_id.term_ids,
            'term': term,
            'students': students,
            'conduct_by_student': conduct_by_student,
            'state_options': state_options,
            'active_nav': 'classes',
        })

    @http.route('/gsms/classes/<int:class_id>/conduct/save', type='jsonrpc', auth='user', website=True)
    def class_conduct_save(self, class_id, term_id, states=None):
        if not self._can_manage_grades():
            return {'ok': False, 'error': 'forbidden'}
        klass = request.env['gsms.class'].search([('id', '=', class_id)])
        term = request.env['gsms.term'].search([('id', '=', term_id)])
        if not klass or not term:
            return {'ok': False, 'error': 'not_found'}
        Conduct = request.env['gsms.conduct']
        for student_id, state in (states or {}).items():
            student_id = int(student_id)
            conduct = Conduct.search([
                ('student_id', '=', student_id), ('class_id', '=', klass.id),
                ('term_id', '=', term.id),
            ], limit=1)
            if conduct:
                conduct.state = state
            else:
                Conduct.create({
                    'student_id': student_id, 'class_id': klass.id,
                    'term_id': term.id, 'state': state,
                })
        return {'ok': True}

    @http.route('/gsms/classes/<int:class_id>/report-cards', type='http', auth='user', website=True, sitemap=False)
    def class_report_cards(self, class_id, **kwargs):
        request.update_context(lang=request.env.user.lang)
        if not self._can_manage_grades():
            return request.not_found()
        klass = request.env['gsms.class'].search([('id', '=', class_id)])
        if not klass:
            return request.not_found()
        students = klass.enrollment_ids.filtered('active').student_id
        ReportCard = request.env['gsms.report.card']
        cards = ReportCard.browse([
            ReportCard.get_or_create(student.id, klass.id, klass.academic_year_id.id).id
            for student in students
        ])
        return request.render('gsms_portal.gsms_class_report_cards', {
            'klass': klass,
            'cards': cards,
            'active_nav': 'classes',
        })

    @http.route('/gsms/report-cards/<int:card_id>/submit', type='jsonrpc', auth='user', website=True)
    def report_card_submit(self, card_id):
        if not self._can_manage_grades():
            return {'ok': False, 'error': 'forbidden'}
        card = request.env['gsms.report.card'].search([('id', '=', card_id)])
        if not card:
            return {'ok': False, 'error': 'not_found'}
        try:
            card.action_submit()
        except UserError as error:
            return {'ok': False, 'error': str(error)}
        state_label = dict(card._fields['state']._description_selection(card.env)).get(card.state)
        return {'ok': True, 'state': card.state, 'state_label': state_label}

    @http.route('/gsms/attendance/<int:instance_id>', type='http', auth='user', website=True, sitemap=False)
    def attendance(self, instance_id, **kwargs):
        request.update_context(lang=request.env.user.lang)
        instance = request.env['gsms.session.instance'].search([('id', '=', instance_id)])
        if not instance:
            return request.not_found()
        # Nhãn trạng thái phải sinh trong request (không phải hằng số ở
        # module-level) để _() dịch theo ngôn ngữ của user hiện tại,
        # không bị "đóng băng" theo ngôn ngữ lúc module được import.
        # Bỏ 'early_leave' khỏi UI portal theo yêu cầu người dùng
        # (2026-08-12) — model/admin vẫn giữ trạng thái này.
        state_options = [
            ('present', _('Present'), 'fa-check'),
            ('late', _('Late'), 'fa-clock-o'),
            ('excused', _('Excused'), 'fa-file-text-o'),
            ('absent', _('Absent'), 'fa-times'),
        ]
        present_count = len(instance.attendance_ids.filtered(lambda a: a.state == 'present'))
        return request.render('gsms_portal.gsms_attendance', {
            'instance': instance,
            'active_nav': 'classes',
            'state_options': state_options,
            'attendance_summary': _('%s/%s Students') % (present_count, len(instance.attendance_ids)),
        })

    @http.route('/gsms/attendance/<int:instance_id>/save', type='jsonrpc', auth='user', website=True)
    def attendance_save(self, instance_id, states=None):
        instance = request.env['gsms.session.instance'].search([('id', '=', instance_id)])
        if not instance:
            return {'ok': False, 'error': 'not_found'}
        attendance_by_id = {attendance.id: attendance for attendance in instance.attendance_ids}
        for attendance_id, state in (states or {}).items():
            attendance = attendance_by_id.get(int(attendance_id))
            if attendance:
                attendance.state = state
        return {'ok': True}

    @http.route('/gsms/quick-attendance', type='http', auth='user', website=True,
                sitemap=False, methods=['GET'])
    def quick_attendance_form(self, class_id=None, **kwargs):
        # Luồng "+" đăng ký bản chấm công (mục 9 giai-doan-2-auth-portal-
        # diem-danh.md) — Teacher chọn Lớp + nhập Tiêu đề, Ngày cố định
        # = hôm nay (không cho sửa). Nếu có class_id (từ nút "+" trên trang
        # chi tiết lớp/sessions) thì pre-select lớp đó.
        request.update_context(lang=request.env.user.lang)
        classes = request.env['gsms.class'].search([])
        default_class_id = None
        if class_id:
            try:
                default_class_id = int(class_id)
            except (TypeError, ValueError):
                pass
        return request.render('gsms_portal.gsms_quick_attendance_form', {
            'classes': classes,
            'default_class_id': default_class_id,
            'today': fields.Date.context_today(request.env.user),
            'active_nav': False,
        })

    @http.route('/gsms/quick-attendance', type='http', auth='user', website=True,
                sitemap=False, methods=['POST'], csrf=True)
    def quick_attendance_submit(self, class_id, name=None, **kwargs):
        request.update_context(lang=request.env.user.lang)
        klass = request.env['gsms.class'].search([('id', '=', int(class_id))])
        if not klass:
            return request.not_found()
        instance = request.env['gsms.session.instance'].get_or_create_for_class_today(
            klass.id, name=name or False,
        )
        return request.redirect('/gsms/attendance/%s' % instance.id)

    @http.route('/gsms/account', type='http', auth='user', website=True,
                sitemap=False, methods=['GET'])
    def account(self, **kwargs):
        # Tab "Cá nhân" ở bottom tab bar mobile (mục 9) — màn hình hub đưa
        # ra 2 lựa chọn rõ ràng (Info / Đăng xuất trực tiếp), không đăng
        # xuất ngay khi bấm vào tab (phương án người dùng chốt 2026-08-12).
        request.update_context(lang=request.env.user.lang)
        return request.render('gsms_portal.gsms_account_menu', {
            'active_nav': 'account',
            'teacher': request.env.user.teacher_id,
        })

    @http.route('/gsms/account/info', type='http', auth='user', website=True,
                sitemap=False, methods=['GET'])
    def account_info(self, **kwargs):
        # Màn hình sửa hồ sơ Teacher (họ tên/SĐT/email trên gsms.teacher —
        # nguồn dữ liệu chính, không phải res.partner) + avatar/ngôn ngữ
        # trên res.users; không còn nút Đăng xuất (đã chuyển lên hub).
        request.update_context(lang=request.env.user.lang)
        langs = request.env['res.lang'].search([('active', '=', True)])
        return request.render('gsms_portal.gsms_account', {
            'active_nav': 'account',
            'teacher': request.env.user.teacher_id,
            'langs': langs,
        })

    @http.route('/gsms/account/info', type='http', auth='user', website=True,
                sitemap=False, methods=['POST'], csrf=True)
    def account_update(self, name=None, phone=None, email=None, lang=None, **kwargs):
        request.update_context(lang=request.env.user.lang)
        user = request.env.user
        # Teacher chỉ có read trên gsms.teacher (Admin mới ghi được theo
        # ACL) và res.users tự sửa cũng bị giới hạn field cho phép; dùng
        # sudo() vì luôn chỉ ghi vào chính record của user đang đăng
        # nhập (user.teacher_id/user), không nhận id từ input.
        teacher = user.teacher_id
        if teacher:
            teacher.sudo().write({'name': name or teacher.name, 'phone': phone, 'email': email})
        if lang and lang != user.lang:
            user.sudo().write({'lang': lang})
        avatar_file = request.httprequest.files.get('avatar')
        if avatar_file and avatar_file.filename:
            user.sudo().write({'image_1920': base64.b64encode(avatar_file.read())})
        return request.redirect('/gsms/account/info')

    # Field name -> ir.config_parameter base key.
    _TRANSLATED_PARAM_KEYS = {
        'about_intro': 'gsms.website.about_intro',
        'about_slogan': 'gsms.website.about_slogan',
        'about_developer': 'gsms.website.about_developer',
        'legal_copyright_owner': 'gsms.website.legal_copyright_owner',
    }

    def _get_lang_param(self, params, key, lang_code):
        """Đọc ir.config_parameter theo ngôn ngữ, fallback key gốc."""
        if lang_code and lang_code != 'en_US':
            val = params.get_param(f'{key}.{lang_code}', '')
            if val:
                return val
        return params.get_param(key, '')

    @http.route('/gsms/about', type='http', auth='user', website=True,
                sitemap=False, methods=['GET'])
    def about(self, **kwargs):
        request.update_context(lang=request.env.user.lang)
        lang_code = request.env.user.lang or 'en_US'
        params = request.env['ir.config_parameter'].sudo()
        return request.render('gsms_portal.gsms_about', {
            'active_nav': 'account',
            'about_intro': self._get_lang_param(
                params, 'gsms.website.about_intro', lang_code) or (
                'Galilee – Catechism School Management System (GSMS): '
                'a platform built for parish catechism schools — managing '
                'students, teachers and classes by level, weekly session '
                'attendance, grades, conduct, report cards, notifications '
                'and reports for parish leadership. Multi-tenant from the '
                'ground up — one system serving many parishes, with data '
                'isolated per parish.'),
            'about_slogan': self._get_lang_param(
                params, 'gsms.website.about_slogan', lang_code) or (
                'Galilee – where faith begins to be discovered and to '
                'grow.'),
            'about_developer': self._get_lang_param(
                params, 'gsms.website.about_developer', lang_code) or (
                'Developed by Galilee Business.'),
        })

    @http.route('/gsms/legal', type='http', auth='user', website=True,
                sitemap=False, methods=['GET'])
    def legal(self, **kwargs):
        request.update_context(lang=request.env.user.lang)
        lang_code = request.env.user.lang or 'en_US'
        current_year = fields.Date.context_today(request.env.user).year
        params = request.env['ir.config_parameter'].sudo()
        legal_version = params.get_param('gsms.website.legal_version', '')
        if not legal_version:
            module = request.env['ir.module.module'].sudo().search(
                [('name', '=', 'gsms_core')], limit=1)
            legal_version = module.latest_version if module else ''
        return request.render('gsms_portal.gsms_legal', {
            'active_nav': 'account',
            'current_year': current_year,
            'legal_copyright_owner': self._get_lang_param(
                params, 'gsms.website.legal_copyright_owner',
                lang_code) or 'Galilee GSMS',
            'legal_version': legal_version,
            'legal_support_email': params.get_param(
                'gsms.website.legal_support_email', 'support@example.com'),
            'legal_hotline': params.get_param(
                'gsms.website.legal_hotline', '+84 xxx xxx xxx'),
        })

    # ====================================================================
    # Giai đoạn 4' — Thông báo (xem docs/giai-doan-4-thong-bao.md)
    # ====================================================================

    def _is_teacher(self):
        # UI Portal soạn thông báo chỉ dành cho Teacher (Admin roles dùng
        # Web Client), đảm bảo không phải Student/Parent/Admin roles.
        user = request.env.user
        return user.has_group('gsms_core.group_teacher') and not any(
            user.has_group(group) for group in (
                'gsms_core.group_super_admin',
                'gsms_core.group_school_admin',
                'gsms_core.group_cha_xu',
                'gsms_core.group_truong_xu_doan',
            )
        )

    def _teacher_classes(self):
        # Chỉ lớp được giao cho teacher hiện tại (không liệt kê toàn bộ
        # như các trang khác dùng chung cho Admin) — trùng domain ir.rule
        # của gsms.class.
        user = request.env.user
        return request.env['gsms.class'].search([
            ('class_teacher_ids.teacher_id.user_id', '=', user.id),
        ])

    def _teacher_allowed_partners(self, classes):
        # Tập partner hợp lệ khi gửi scope='custom': học sinh đang theo
        # học của chính các lớp trên + phụ huynh của các học sinh đó.
        # Đọc qua sudo vì base rule res.partner (portal) giấu phụ huynh
        # và res.users_rule_portal giới hạn user — _check_teacher_scope
        # (gsms_core) chặn lại lúc gửi nên không mở lỗ hổng.
        students = classes.enrollment_ids.filtered('active').student_id
        student_users = request.env['res.users'].sudo().search([
            ('student_id', 'in', students.ids),
        ])
        return student_users.partner_id | students.sudo().guardian_ids

    @http.route('/gsms/notifications', type='http', auth='user', website=True, sitemap=False)
    def notifications_list(self, **kwargs):
        request.update_context(lang=request.env.user.lang)
        partner = request.env.user.partner_id
        # Nguồn chân lý = mail.notification (tạo lúc action_send), đọc qua
        # sudo vì base rule res.partner ẩn chính phụ huynh của user. Mỗi
        # mail.message có đúng 1 bản notification cho 1 partner.
        user_notifications = request.env['mail.notification'].sudo().search([
            ('res_partner_id', '=', partner.id),
            ('mail_message_id.model', '=', 'gsms.notification'),
        ])
        seen = set()
        items = []
        for notif in user_notifications.sorted(lambda n: n.mail_message_id.date, reverse=True):
            if notif.mail_message_id.id in seen:
                continue
            seen.add(notif.mail_message_id.id)
            gsms_notif = request.env['gsms.notification'].sudo().browse(notif.mail_message_id.res_id)
            if not gsms_notif.exists():
                continue
            items.append({
                'gsms_notif': gsms_notif,
                'is_read': notif.is_read,
                'date': notif.mail_message_id.date,
            })
        return request.render('gsms_portal.gsms_notifications', {
            'items': items,
            'is_teacher': self._is_teacher(),
            'active_nav': 'notifications',
        })

    @http.route('/gsms/notifications/<int:notif_id>', type='http', auth='user', website=True, sitemap=False)
    def notification_detail(self, notif_id, **kwargs):
        request.update_context(lang=request.env.user.lang)
        gsms_notif = request.env['gsms.notification'].sudo().search([
            ('id', '=', notif_id),
            ('state', '=', 'sent'),
        ])
        if not gsms_notif:
            return request.not_found()
        message = gsms_notif._get_sent_message()
        partner = request.env.user.partner_id
        user_notif = message.notification_ids.filtered(lambda n: n.res_partner_id == partner)
        if not user_notif:
            # Chưa từng thật sự nhận thông báo này (kể cả gửi theo
            # scope='custom') — không cho xem.
            return request.not_found()
        if not user_notif.is_read:
            # Đánh dấu đã đọc theo từng user (mail.message.set_message_done)
            # — đã chứng minh hoạt động cho Portal user trong test model.
            message.with_user(request.env.user).set_message_done()
        return request.render('gsms_portal.gsms_notification_detail', {
            'gsms_notif': gsms_notif,
            'message': message,
            'active_nav': 'notifications',
        })

    @http.route('/gsms/notifications/new', type='http', auth='user', website=True,
                sitemap=False, methods=['GET'])
    def notifications_new(self, **kwargs):
        request.update_context(lang=request.env.user.lang)
        if not self._is_teacher():
            return request.not_found()
        classes = self._teacher_classes()
        return request.render('gsms_portal.gsms_notification_new', {
            'classes': classes,
            'partner_options': self._teacher_allowed_partners(classes),
            'error': None,
            'values': {'title': '', 'body': '', 'notification_type': 'normal',
                       'scope': 'class', 'class_id': '', 'partner_ids': ''},
            'active_nav': 'notifications',
        })

    @http.route('/gsms/notifications/new', type='http', auth='user', website=True,
                sitemap=False, methods=['POST'], csrf=True)
    def notifications_create(self, title=None, body=None, scope='class', class_id=None,
                             notification_type='normal', action=None, **kwargs):
        request.update_context(lang=request.env.user.lang)
        if not self._is_teacher():
            return request.not_found()
        # Checkbox name="partner_ids" gửi nhiều giá trị cùng key — không
        # khai báo param trong signature vì Odoo bind MultiDict chỉ lấy
        # giá trị cuối; đọc getlist từ raw form (pattern đã dùng cho
        # subject_ids của trang Grades phải gom qua hidden comma vì lý do
        # này).
        partner_ids_raw = request.httprequest.form.getlist('partner_ids')
        classes = self._teacher_classes()
        values = {
            'title': title or '',
            'body': body or '',
            'notification_type': notification_type,
            'scope': scope,
            'class_id': class_id or '',
            'partner_ids': partner_ids_raw,
        }
        error = False
        try:
            if notification_type not in ('normal', 'important'):
                notification_type = 'normal'
            vals = {
                'title': (title or '').strip(),
                'body': body or '',
                'notification_type': notification_type,
                'scope': scope,
                'company_id': request.env.user.company_id.id,
            }
            if scope == 'class':
                try:
                    klass = classes.filtered(lambda k: k.id == int(class_id))
                except (TypeError, ValueError):
                    klass = request.env['gsms.class']
                if not klass:
                    error = _('Please choose one of your classes.')
                else:
                    vals['class_id'] = klass.id
            elif scope == 'custom':
                ids = [int(p) for p in partner_ids_raw if str(p).isdigit()]
                if not ids:
                    error = _('Please choose at least one recipient.')
                else:
                    allowed = self._teacher_allowed_partners(classes)
                    if not set(ids) <= set(allowed.ids):
                        error = _('You can only send to students and parents of your own classes.')
                    else:
                        vals['partner_ids'] = [(6, 0, ids)]
            else:
                error = _('Teachers can only send to their own class or to specific students.')
            if not error:
                notif = request.env['gsms.notification'].create(vals)
                if action == 'send':
                    notif.action_send()
                return request.redirect('/gsms/notifications')
        except (AccessError, UserError) as exc:
            error = str(exc)
        return request.render('gsms_portal.gsms_notification_new', {
            'classes': classes,
            'partner_options': self._teacher_allowed_partners(classes),
            'error': error,
            'values': values,
            'active_nav': 'notifications',
        })

    # --- Web Push (Bước 5): tận dụng cơ chế mail.push.device của Odoo,
    # không tự dựng lại (CLAUDE.md mục 3.1). Các route JSON trung gian để
    # client không gọi thẳng service bị giới hạn bởi ir.model.access.

    @http.route('/gsms/notifications/service-worker.js', type='http', auth='public',
                website=False, sitemap=False)
    def notification_service_worker(self):
        # Phục vụ SW Portal riêng (không dùng service_worker.js của mail —
        # bản đó import idbKeyval cho riêng messenger). Path trỏ trực tiếp
        # file trong module để hoạt động cả trong docker volume.
        sw_path = os.path.join(get_module_path('gsms_portal'), 'static', 'src', 'service_worker.js')
        with open(sw_path, 'r', encoding='utf-8') as sw_file:
            content = sw_file.read()
        return request.make_response(
            content,
            headers=[
                ('Content-Type', 'application/javascript; charset=utf-8'),
                ('Service-Worker-Allowed', '/gsms/'),
                ('Cache-Control', 'no-cache'),
            ],
        )

    @http.route('/gsms/notifications/push/vapid', type='jsonrpc', auth='user', website=True)
    def notifications_push_vapid(self):
        return request.env['mail.push.device'].get_web_push_vapid_public_key()

    @http.route('/gsms/notifications/push/register', type='jsonrpc', auth='user', website=True)
    def notifications_push_register(self, **kwargs):
        request.env['mail.push.device'].register_devices(**kwargs)
        return {'ok': True}

    # ====================================================================
    # Giai đoạn 8' — Nhắn tin (xem docs/giai-doan-8-nhan-tin.md)
    # ====================================================================

    def _is_management(self, user):
        return any(user.has_group(g) for g in (
            'gsms_core.group_super_admin', 'gsms_core.group_school_admin',
            'gsms_core.group_cha_xu', 'gsms_core.group_truong_xu_doan',
        ))

    def _teacher_shares_class_with_parent(self, teacher_user, parent_partner):
        # Cùng chain quan hệ đã dùng trong ir_rule.xml (gsms_core).
        return bool(request.env['gsms.class'].sudo().search_count([
            ('class_teacher_ids.teacher_id.user_id', '=', teacher_user.id),
            ('enrollment_ids.active', '=', True),
            ('enrollment_ids.student_id.guardian_ids', '=', parent_partner.id),
        ]))

    def _can_chat_with(self, other_partner):
        # Chính sách an toàn trẻ em (chốt 2026-08-16, xem docs/giai-doan-
        # 8-nhan-tin.md mục 2): chỉ Teacher<->Parent (cùng lớp) và
        # Teacher<->Management (cùng company). Student không bao giờ là
        # 1 bên chat. Parent<->Management ngoài phạm vi (đã có
        # gsms.feedback — Giai đoạn 7').
        user = request.env.user
        if user.has_group('gsms_core.group_student'):
            return False
        other_user = request.env['res.users'].sudo().search(
            [('partner_id', '=', other_partner.id)], limit=1)
        if not other_user or other_user.has_group('gsms_core.group_student'):
            return False
        if user.company_id != other_user.company_id:
            return False  # cách ly giáo xứ — Discuss không tự có company_id.
        my_mgmt, other_mgmt = self._is_management(user), self._is_management(other_user)
        my_teacher = user.has_group('gsms_core.group_teacher') and not my_mgmt
        other_teacher = other_user.has_group('gsms_core.group_teacher') and not other_mgmt
        my_parent, other_parent = (user.has_group('gsms_core.group_parent'),
                                   other_user.has_group('gsms_core.group_parent'))
        if (my_teacher and other_mgmt) or (my_mgmt and other_teacher):
            return True
        if my_teacher and other_parent:
            return self._teacher_shares_class_with_parent(user, other_partner)
        if my_parent and other_teacher:
            return self._teacher_shares_class_with_parent(other_user, user.partner_id)
        return False  # gồm Parent<->Management (ngoài scope) và tổ hợp khác.

    def _teacher_class_guardians(self, klass):
        # CHỈ phụ huynh — KHÔNG tái dùng _teacher_allowed_partners() (cố ý
        # gồm cả partner học sinh, dùng cho gsms.notification) vì sẽ vi
        # phạm thẳng chính sách an toàn trẻ em cốt lõi của tính năng này.
        return klass.enrollment_ids.filtered('active').student_id.sudo().guardian_ids

    def _teacher_chat_targets(self):
        # Phụ huynh của các lớp mình + toàn bộ Ban điều hành cùng company.
        classes = self._teacher_classes()
        guardians = self._teacher_class_guardians(classes)
        mgmt_groups = (
            request.env.ref('gsms_core.group_super_admin')
            | request.env.ref('gsms_core.group_school_admin')
            | request.env.ref('gsms_core.group_cha_xu')
            | request.env.ref('gsms_core.group_truong_xu_doan')
        )
        management_users = request.env['res.users'].sudo().search([
            ('company_id', '=', request.env.user.company_id.id),
            ('group_ids', 'in', mgmt_groups.ids),
        ])
        return guardians | management_users.partner_id

    def _channel_title(self, channel, partner):
        # sudo(): tên hiển thị của phía bên kia (chat 1:1) hoặc nhóm
        # (group) cần đọc res.partner của MEMBER KHÁC — base rule Portal
        # (res_partner_portal_public_rule) chỉ cho đọc res.partner trong
        # nhánh commercial partner của chính mình, chặn đọc thẳng
        # channel.channel_partner_ids của member khác (đã gặp lỗi thật
        # 2026-08-28: "Access Denied ... model: res.partner"). Đã xác
        # nhận quyền xem CHÍNH channel này ở ir.rule discuss.channel
        # trước khi gọi hàm này (search() ở messages_list/message_thread)
        # — sudo ở đây chỉ đọc tên hiển thị, không mở thêm phạm vi truy
        # cập kênh nào khác, cùng lý do đã áp dụng cho
        # _teacher_allowed_partners()/_get_recipient_partners() (Giai
        # đoạn 4').
        channel_su = channel.sudo()
        if channel.channel_type == 'chat':
            other = channel_su.channel_partner_ids - partner
            return other[:1].name if other else channel_su.display_name
        return channel_su.display_name

    def _parent_chat_targets(self):
        # Giáo lý viên đang dạy/chủ nhiệm lớp của (các) con mình.
        user = request.env.user
        children = request.env['gsms.student'].sudo().search([
            ('guardian_ids', '=', user.partner_id.id),
        ])
        classes = children.enrollment_ids.filtered('active').class_id
        return classes.class_teacher_ids.teacher_id.user_id.partner_id

    @http.route('/gsms/messages', type='http', auth='user', website=True, sitemap=False)
    def messages_list(self, **kwargs):
        request.update_context(lang=request.env.user.lang)
        # Không sudo: ir.rule discuss.channel cho member đọc kênh của
        # chính mình (đã verify 2026-08-28, xem docs/giai-doan-8-nhan-tin.md
        # mục 1).
        channels = request.env['discuss.channel'].search([
            ('is_member', '=', True),
        ], order='last_interest_dt desc')
        partner = request.env.user.partner_id
        items = []
        for channel in channels:
            items.append({
                'channel': channel,
                'title': self._channel_title(channel, partner),
                'unread': channel.self_member_id.message_unread_counter,
            })
        user = request.env.user
        can_start_new = not user.has_group('gsms_core.group_student') and not self._is_management(user)
        return request.render('gsms_portal.gsms_messages', {
            'items': items,
            'can_start_new': can_start_new,
            'active_nav': 'messages',
        })

    @http.route('/gsms/messages/new', type='http', auth='user', website=True,
                sitemap=False, methods=['GET'])
    def messages_new(self, **kwargs):
        request.update_context(lang=request.env.user.lang)
        user = request.env.user
        if user.has_group('gsms_core.group_student') or self._is_management(user):
            return request.not_found()
        is_teacher = user.has_group('gsms_core.group_teacher') and not self._is_management(user)
        if is_teacher:
            partner_options = self._teacher_chat_targets()
            classes = self._teacher_classes()
        else:
            partner_options = self._parent_chat_targets()
            classes = request.env['gsms.class']
        return request.render('gsms_portal.gsms_messages_new', {
            'is_teacher': is_teacher,
            'partner_options': partner_options,
            'classes': classes,
            'active_nav': 'messages',
        })

    @http.route('/gsms/messages/new/direct', type='http', auth='user', website=True,
                sitemap=False, methods=['POST'], csrf=True)
    def messages_create_direct(self, partner_id=None, **kwargs):
        request.update_context(lang=request.env.user.lang)
        try:
            partner = request.env['res.partner'].sudo().browse(int(partner_id))
        except (TypeError, ValueError):
            partner = request.env['res.partner']
        if not partner.exists() or not self._can_chat_with(partner):
            return request.not_found()
        # sudo(): ACL Portal create=0 trên discuss.channel — đã check
        # _can_chat_with() bằng Python trước (đúng pattern "check trước,
        # sudo() sau", xem docs/giai-doan-8-nhan-tin.md mục 1/4).
        channel = request.env['discuss.channel'].sudo()._get_or_create_chat([partner.id])
        return request.redirect('/gsms/messages/%s' % channel.id)

    @http.route('/gsms/messages/new/group', type='http', auth='user', website=True,
                sitemap=False, methods=['POST'], csrf=True)
    def messages_create_group(self, class_id=None, **kwargs):
        request.update_context(lang=request.env.user.lang)
        user = request.env.user
        if not (user.has_group('gsms_core.group_teacher') and not self._is_management(user)):
            return request.not_found()
        classes = self._teacher_classes()
        try:
            klass = classes.filtered(lambda k: k.id == int(class_id))
        except (TypeError, ValueError):
            klass = request.env['gsms.class']
        if not klass:
            return request.not_found()
        guardians = self._teacher_class_guardians(klass)
        # sudo(): tương tự messages_create_direct — đã check class_id
        # trong phạm vi Teacher (_teacher_classes()) trước.
        # Dùng nhiều lệnh (4, id) thay vì 1 lệnh (6, 0, ids): override
        # discuss.channel.create() (odoo/addons/mail/models/discuss/
        # discuss_channel.py) xử lý cmd (6, 0, ids) sai — nối thẳng
        # cmd[2] (cả list ids) vào partner_ids thay vì từng phần tử,
        # gây "TypeError: unhashable type: 'list'" khi set() list lồng
        # list (xác minh thực nghiệm 2026-08-28). (4, id) tránh được bug
        # này vì mỗi lệnh chỉ đóng góp 1 int.
        channel = request.env['discuss.channel'].sudo().create({
            'name': _('Class Group: %s') % klass.name,
            'channel_type': 'group',
            'channel_partner_ids': [(4, pid) for pid in guardians.ids],
        })
        return request.redirect('/gsms/messages/%s' % channel.id)

    @http.route('/gsms/messages/<int:channel_id>', type='http', auth='user', website=True, sitemap=False)
    def message_thread(self, channel_id, **kwargs):
        request.update_context(lang=request.env.user.lang)
        # search() thay vì browse().exists(): ir.rule (member mới đọc
        # được) tự chặn truy cập kênh của người khác.
        channel = request.env['discuss.channel'].search([('id', '=', channel_id)])
        if not channel:
            return request.not_found()
        partner = request.env.user.partner_id
        title = self._channel_title(channel, partner)
        if channel.message_ids:
            # Ghi trên dòng thành viên của chính mình — không cần sudo()
            # (đã verify 2026-08-28, mục 5 docs/giai-doan-8-nhan-tin.md).
            channel.self_member_id._mark_as_read(channel.message_ids[0].id)
        return request.render('gsms_portal.gsms_message_thread', {
            'channel': channel,
            'title': title,
            'messages': channel.message_ids.sorted('id'),
            'partner': partner,
            'active_nav': 'messages',
        })

    @http.route('/gsms/messages/<int:channel_id>/send', type='jsonrpc', auth='user', website=True)
    def message_send(self, channel_id, body=None):
        channel = request.env['discuss.channel'].search([('id', '=', channel_id)])
        if not channel:
            return {'ok': False, 'error': 'not_found'}
        body = (body or '').strip()
        if not body:
            return {'ok': False, 'error': 'empty'}
        # Người dùng gõ text thường (không phải HTML) — escape từng dòng
        # rồi nối lại bằng <br/> để giữ xuống dòng mà không bị hiểu nhầm
        # thành thẻ HTML.
        body_html = Markup('<br/>').join(Markup(escape(line)) for line in body.split('\n'))
        # message_type='comment' BẮT BUỘC (mặc định override là
        # 'notification' và sẽ làm push/inbox im lặng không gửi, xem mục
        # 1/10 docs/giai-doan-8-nhan-tin.md) — không cần sudo() theo lý
        # thuyết ACL (_mail_post_access='read'), verify thực nghiệm giữ
        # nguyên không sudo, hoạt động đúng qua test HttpCase.
        message = channel.message_post(
            body=body_html, message_type='comment', subtype_xmlid='mail.mt_comment',
        )
        recipient_users = request.env['res.users'].sudo().search([
            ('partner_id', 'in', channel.channel_member_ids.partner_id.ids),
            ('id', '!=', request.env.user.id),
        ])
        recipient_users._bus_send('gsms.chat/new_message', {
            'channel_id': channel.id, 'message_id': message.id,
            'body': str(message.body), 'author': message.author_id.name,
        })
        return {
            'ok': True, 'id': message.id, 'body': str(message.body),
            'author': message.author_id.name,
        }

    # ====================================================================
    # Giai đoạn 7' — Góp ý / Khiếu nại (xem docs/giai-doan-7-gop-y-phan-anh.md)
    # ====================================================================

    # Whitelist MIME type ảnh đính kèm — chặn upload file khác (vd. SVG có
    # thể chứa script, hay file thực thi đội lốt ảnh qua Content-Type giả).
    _FEEDBACK_IMAGE_MIMETYPES = {'image/jpeg', 'image/png', 'image/webp', 'image/gif'}

    def _save_feedback_images(self, feedback):
        # sudo(): submitter Portal chỉ có perm_create trên gsms.feedback,
        # không có quyền tạo ir.attachment theo ACL chuẩn — record vừa
        # tạo thuộc chính request này (feedback.id không nhận từ input
        # người dùng) nên gắn attachment vào đây là an toàn.
        for image in request.httprequest.files.getlist('images'):
            if not image or not image.filename:
                continue
            if image.mimetype not in self._FEEDBACK_IMAGE_MIMETYPES:
                continue
            request.env['ir.attachment'].sudo().create({
                'name': image.filename,
                'res_model': 'gsms.feedback',
                'res_id': feedback.id,
                'datas': base64.b64encode(image.read()),
                'mimetype': image.mimetype,
            })

    @http.route('/gsms/feedback', type='http', auth='user', website=True, sitemap=False)
    def feedback_list(self, **kwargs):
        request.update_context(lang=request.env.user.lang)
        # ir.rule (gsms_core) đã tự lọc chỉ phản ánh của chính user hiện
        # tại — không lọc tay theo user_id ở đây.
        items = request.env['gsms.feedback'].search([])
        return request.render('gsms_portal.gsms_feedback_list', {
            'items': items,
            'active_nav': 'account',
        })

    @http.route('/gsms/feedback/new', type='http', auth='user', website=True,
                sitemap=False, methods=['GET'])
    def feedback_new(self, **kwargs):
        request.update_context(lang=request.env.user.lang)
        return request.render('gsms_portal.gsms_feedback_new', {
            'error': None,
            'values': {'category': '', 'subject': '', 'description': ''},
            'active_nav': 'account',
        })

    @http.route('/gsms/feedback/new', type='http', auth='user', website=True,
                sitemap=False, methods=['POST'], csrf=True)
    def feedback_create(self, category=None, subject=None, description=None, **kwargs):
        request.update_context(lang=request.env.user.lang)
        values = {
            'category': category or '',
            'subject': subject or '',
            'description': description or '',
        }
        error = False
        categories = dict(request.env['gsms.feedback']._fields['category'].selection)
        if category not in categories:
            error = _('Please choose a category.')
        elif not (subject or '').strip():
            error = _('Please enter a subject.')
        elif not (description or '').strip():
            error = _('Please enter a description.')
        if not error:
            feedback = request.env['gsms.feedback'].create({
                'category': category,
                'subject': subject.strip(),
                'description': description.strip(),
            })
            self._save_feedback_images(feedback)
            return request.redirect('/gsms/feedback')
        return request.render('gsms_portal.gsms_feedback_new', {
            'error': error,
            'values': values,
            'active_nav': 'account',
        })

    @http.route('/gsms/feedback/<int:feedback_id>', type='http', auth='user', website=True, sitemap=False)
    def feedback_detail(self, feedback_id, **kwargs):
        request.update_context(lang=request.env.user.lang)
        # search() thay vì browse().exists(): ir.rule (submitter chỉ thấy
        # phản ánh của chính mình) tự chặn truy cập phản ánh của người khác.
        feedback = request.env['gsms.feedback'].search([('id', '=', feedback_id)])
        if not feedback:
            return request.not_found()
        # sudo(): đã xác nhận quyền xem qua ir.rule ở search() phía trên —
        # đọc attachment liên kết record này không mở thêm phạm vi nào.
        attachments = request.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'gsms.feedback'), ('res_id', '=', feedback.id),
            ('mimetype', 'like', 'image/%'),
        ])
        return request.render('gsms_portal.gsms_feedback_detail', {
            'feedback': feedback,
            'attachments': attachments,
            'active_nav': 'account',
        })
