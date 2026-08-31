# -*- coding: utf-8 -*-
"""Portal Student/Parent — xem khóa học + làm quiz (Giai đoạn 11).

Cơ chế phân quyền: KHÔNG có ir.rule riêng cho group_student/group_parent
trên slide.channel/slide.slide (xem
docs/giai-doan-11-elearning-gamification.md — rule mới sẽ bị OR với
rule gốc rule_slide_channel_visibility_signed_in_user của website_slides
một cách không kiểm soát được). Thay vào đó: mọi liệt kê/điều hướng dùng
`sudo()` + domain tường minh tự viết ("check trước, sudo() sau", đúng
pattern dùng xuyên suốt gsms_website.py) — domain đó MỚI là lớp bảo mật
thật. Sau khi lazy-join (`_action_add_members`), việc chấm điểm
(`action_set_viewed`/`_action_set_quiz_done`) bắt buộc gọi KHÔNG sudo —
2 method này tự đọc `self.env.user.partner_id` để xác định người học,
sudo() sẽ ghi nhầm thành OdooBot.
"""
from odoo import _, http
from odoo.exceptions import UserError
from odoo.http import request

from odoo.addons.gsms_portal.controllers.gsms_student_portal import GsmsStudentPortal


class GsmsElearningStudentPortal(GsmsStudentPortal):

    def _eligible_courses_domain(self, student):
        levels = student.enrollment_ids.filtered('active').class_id.level_id
        return [
            ('subject_id.level_id', 'in', levels.ids),
            ('company_id', '=', student.company_id.id),
            ('state', '=', 'approved'),
        ]

    def _get_eligible_course(self, student, channel_id):
        return request.env['slide.channel'].sudo().search(
            self._eligible_courses_domain(student) + [('id', '=', channel_id)],
        )

    def _get_eligible_lesson(self, channel, slide_id):
        return channel.slide_ids.filtered(
            lambda s: s.id == slide_id and not s.is_category,
        )

    # ==================================================================
    # Danh sách khóa học
    # ==================================================================

    @http.route('/student/courses', type='http', auth='user', website=True, sitemap=False)
    def courses_list(self, student_id=None, **kwargs):
        if not self._is_student_parent():
            return request.not_found()
        student = self._get_current_student(student_id)
        if not student:
            return self._render_child_selector(_('Courses'))
        courses = request.env['slide.channel'].sudo().search(
            self._eligible_courses_domain(student),
        )
        return request.render('gsms_elearning.student_courses_list', {
            'student': student,
            'courses': courses,
            'page_title': _('Courses'),
            'active_nav': 'courses',
        })

    # ==================================================================
    # Chi tiết khóa học (+ lazy-join khi Student tự vào xem)
    # ==================================================================

    @http.route('/student/courses/<int:channel_id>', type='http', auth='user',
                website=True, sitemap=False)
    def course_detail(self, channel_id, student_id=None, **kwargs):
        if not self._is_student_parent():
            return request.not_found()
        student = self._get_current_student(student_id)
        if not student:
            return self._render_child_selector(_('Courses'))
        channel_sudo = self._get_eligible_course(student, channel_id)
        if not channel_sudo:
            return request.not_found()
        is_student = request.env.user.has_group('gsms_core.group_student')
        if is_student:
            # Parent chỉ xem, không tự ghi danh hộ con (mục 7 tài liệu).
            channel_sudo._action_add_members(request.env.user.partner_id)
            # Re-fetch KHÔNG sudo: user_has_completed/completion đọc
            # self.env.uid thật để biết tiến độ CỦA AI — recordset sudo()
            # sẽ trả tiến độ của OdooBot (superuser), không phải học
            # sinh thật (xem docstring đầu file). Sau _action_add_members
            # is_member=True, ir.rule/ACL gốc của website_slides đã đủ
            # cho Student đọc không sudo.
            channel = request.env['slide.channel'].browse(channel_sudo.id)
        else:
            # Parent không phải member — ir.rule gốc sẽ chặn đọc không
            # sudo (không leo thang được, đúng ý). Giữ sudo() xuyên suốt
            # cho Parent: chỉ xem nội dung, không hiện tiến độ cá nhân
            # của con (cần partner_id của con, ngoài phạm vi đợt này).
            channel = channel_sudo
        lessons = channel.slide_ids.filtered(lambda s: not s.is_category).sorted('sequence')
        return request.render('gsms_elearning.student_course_detail', {
            'student': student,
            'channel': channel,
            'lessons': lessons,
            'is_student': is_student,
            'page_title': channel.name,
            'active_nav': 'courses',
        })

    # ==================================================================
    # Bài học: video/tài liệu (tự đánh dấu đã xem khi mở trang) + quiz
    # ==================================================================

    @http.route('/student/courses/<int:channel_id>/lessons/<int:slide_id>', type='http',
                auth='user', website=True, sitemap=False)
    def lesson_detail(self, channel_id, slide_id, student_id=None, quiz_result=None, **kwargs):
        if not self._is_student_parent():
            return request.not_found()
        student = self._get_current_student(student_id)
        if not student:
            return self._render_child_selector(_('Courses'))
        channel = self._get_eligible_course(student, channel_id)
        if not channel:
            return request.not_found()
        slide_sudo = self._get_eligible_lesson(channel, slide_id)
        if not slide_sudo:
            return request.not_found()

        is_student = request.env.user.has_group('gsms_core.group_student')
        if is_student:
            channel._action_add_members(request.env.user.partner_id)
            # Re-fetch KHÔNG sudo: action_set_viewed()/is_member đọc
            # self.env.user thật để biết ai đang xem — sudo() sẽ ghi
            # nhầm tiến độ cho OdooBot (xem docstring đầu file).
            slide = request.env['slide.slide'].browse(slide_sudo.id)
            if slide.slide_category in ('video', 'document'):
                slide.action_set_viewed()
        else:
            slide = slide_sudo

        return request.render('gsms_elearning.student_lesson_detail', {
            'student': student,
            'channel': channel,
            'slide': slide,
            'is_student': is_student,
            'quiz_result': quiz_result,
            'page_title': slide.name,
            'active_nav': 'courses',
        })

    @http.route('/student/courses/<int:channel_id>/lessons/<int:slide_id>/quiz/submit',
                type='http', auth='user', website=True, sitemap=False,
                methods=['POST'], csrf=True)
    def quiz_submit(self, channel_id, slide_id, **kwargs):
        if not request.env.user.has_group('gsms_core.group_student'):
            return request.not_found()
        student = self._get_current_student()
        if not student:
            return request.not_found()
        channel = self._get_eligible_course(student, channel_id)
        if not channel:
            return request.not_found()
        slide_sudo = self._get_eligible_lesson(channel, slide_id)
        if not slide_sudo or slide_sudo.slide_category != 'quiz':
            return request.not_found()

        channel._action_add_members(request.env.user.partner_id)
        # Chấm điểm hoàn toàn phía server — không tin dữ liệu "đúng/sai"
        # gửi từ client, chỉ nhận answer_id đã chọn rồi đối chiếu
        # is_correct thật trong DB (mục 6.7 checklist chống gian lận).
        all_correct = bool(slide_sudo.question_ids)
        for question in slide_sudo.question_ids:
            try:
                selected_id = int(kwargs.get('question_%s' % question.id) or 0)
            except (TypeError, ValueError):
                selected_id = 0
            selected = question.answer_ids.filtered(lambda a: a.id == selected_id)
            if not selected or not selected.is_correct:
                all_correct = False

        slide = request.env['slide.slide'].browse(slide_sudo.id)
        slide.action_set_viewed(quiz_attempts_inc=True)
        slide._action_set_quiz_done(completed=all_correct)

        return request.redirect(
            '/student/courses/%s/lessons/%s?quiz_result=%s'
            % (channel.id, slide.id, 'correct' if all_correct else 'incorrect'),
        )

    # ==================================================================
    # Bảng xếp hạng — reset theo Kỳ học, Top 10 + vị trí của chính học
    # sinh (mục 4.3/4.6/4.9 docs/giai-doan-11-elearning-gamification.md).
    # `_get_user_ids_ranked_by_karma`/`_get_tracking_karma_gain_position`
    # là method nội bộ của `gamification`, tính điểm cộng dồn trong
    # khoảng [from_date, to_date] qua SQL trực tiếp trên
    # gamification.karma.tracking — domain nhiều tầng quan hệ
    # (student_id.enrollment_ids...) hoạt động bình thường vì chạy qua
    # `_search()` chuẩn của ORM (đã verify đọc source, không cần field
    # denormalize mới trên res.users như lo ngại ở bản nháp đầu).
    # ==================================================================

    def _leaderboard_rows(self, domain, from_date, to_date):
        Users = request.env['res.users'].sudo()
        top_ids = Users._get_user_ids_ranked_by_karma(domain, from_date, to_date, limit=10)
        top_users = Users.browse(top_ids)
        positions = {
            p['user_id']: p
            for p in top_users._get_tracking_karma_gain_position(domain, from_date, to_date)
        }
        rows = []
        for user in top_users:
            pos = positions.get(user.id, {})
            rows.append({
                'user': user,
                'karma_gain': pos.get('karma_gain_total', 0),
                'position': pos.get('karma_position'),
            })
        return rows

    def _leaderboard_own_position(self, student, domain, from_date, to_date):
        # Học sinh có thể chưa tự đăng ký tài khoản (res.users) — không
        # có gì để tính vị trí trong trường hợp đó.
        student_user = request.env['res.users'].sudo().search([
            ('student_id', '=', student.id),
        ], limit=1)
        if not student_user:
            return None
        positions = student_user._get_tracking_karma_gain_position(domain, from_date, to_date)
        return positions[0] if positions else None

    @http.route('/student/leaderboard', type='http', auth='user', website=True, sitemap=False)
    def leaderboard(self, student_id=None, scope=None, term_id=None, **kwargs):
        if not self._is_student_parent():
            return request.not_found()
        student = self._get_current_student(student_id)
        if not student:
            return self._render_child_selector(_('Leaderboard'))

        classes = student.enrollment_ids.filtered('active').class_id
        term = self._get_class_terms(classes, term_id)
        from_date = term.date_start if term else None
        to_date = term.date_end if term else None

        scope = scope if scope in ('class', 'company') else 'class'
        base_domain = [('student_id', '!=', False)]
        if scope == 'class':
            domain = base_domain + [
                ('student_id.enrollment_ids.active', '=', True),
                ('student_id.enrollment_ids.class_id', 'in', classes.ids),
            ]
        else:
            domain = base_domain + [('company_id', '=', student.company_id.id)]

        rows = self._leaderboard_rows(domain, from_date, to_date)
        own_position = self._leaderboard_own_position(student, domain, from_date, to_date)
        student_user_id = request.env['res.users'].sudo().search(
            [('student_id', '=', student.id)], limit=1,
        ).id
        own_in_top = own_position and any(r['user'].id == student_user_id for r in rows)

        return request.render('gsms_elearning.student_leaderboard', {
            'student': student,
            'scope': scope,
            'term': term,
            'rows': rows,
            'own_position': own_position if not own_in_top else None,
            'student_user_id': student_user_id,
            'page_title': _('Leaderboard'),
            'active_nav': 'courses',
        })
