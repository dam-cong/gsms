# -*- coding: utf-8 -*-
"""Portal Teacher — soạn khóa học eLearning (Giai đoạn 11, quyết định
mục 4.5: soạn bài ngay trong Portal, không dùng giao diện Admin gốc của
website_slides). Mọi route: `type='http', auth='user', website=True`.

Mọi create()/write() trên slide.channel/slide.slide/slide.question ở
đây dùng sudo() theo đúng pattern "check trước, sudo() sau" xuyên suốt
gsms_website.py — lý do: website_slides.create() tự động chạm vào field
group-restricted cho `website_slides.group_website_slides_officer`
(channel_partner_ids...) mà Teacher GSMS không thuộc group đó (đã verify
qua lỗi AccessError thật lúc viết test, xem
gsms_elearning/tests/test_giai_doan_11_elearning_core.py). "Check" thực
sự nằm ở _get_own_course()/_get_own_slide() (search() không sudo — bị
ir.rule tự lọc chỉ còn khóa học của chính Teacher) trước khi sudo().
"""
import base64

from odoo import _, http
from odoo.exceptions import UserError
from odoo.http import request

from odoo.addons.gsms_portal.controllers.gsms_common import GsmsPortalTermMixin

YOUTUBE_MARKERS = ('youtube.com', 'youtu.be')


class GsmsTeacherCourses(GsmsPortalTermMixin, http.Controller):

    def _is_teacher(self):
        return request.env.user.has_group('gsms_core.group_teacher')

    def _teacher_subjects(self):
        classes = request.env['gsms.class'].search([])
        return request.env['gsms.subject'].search([
            ('level_id', 'in', classes.level_id.ids),
        ])

    def _get_own_course(self, channel_id):
        # Không sudo(): ir.rule (rule_gsms_elearning_slide_channel_teacher)
        # tự lọc chỉ trả về channel của chính Teacher — đây là "check"
        # thật, không phải rào UI.
        return request.env['slide.channel'].search([('id', '=', channel_id)])

    def _get_own_slide(self, channel, slide_id):
        return channel.slide_ids.filtered(lambda s: s.id == slide_id)

    # ==================================================================
    # Danh sách + tạo khóa học
    # ==================================================================

    @http.route('/gsms/courses', type='http', auth='user', website=True, sitemap=False)
    def courses_list(self, **kwargs):
        if not self._is_teacher():
            return request.not_found()
        courses = request.env['slide.channel'].search([])
        return request.render('gsms_elearning.teacher_courses_list', {
            'courses': courses,
            'page_title': _('My Courses'),
            'active_nav': 'account',
        })

    @http.route('/gsms/courses/new', type='http', auth='user', website=True,
                sitemap=False, methods=['GET'])
    def course_new(self, **kwargs):
        if not self._is_teacher():
            return request.not_found()
        return request.render('gsms_elearning.teacher_course_new', {
            'subjects': self._teacher_subjects(),
            'page_title': _('New Course'),
            'active_nav': 'account',
        })

    @http.route('/gsms/courses/new', type='http', auth='user', website=True,
                sitemap=False, methods=['POST'], csrf=True)
    def course_create(self, name=None, subject_id=None, **kwargs):
        if not self._is_teacher():
            return request.not_found()
        try:
            subject_id = int(subject_id)
        except (TypeError, ValueError):
            subject_id = None
        subject = self._teacher_subjects().filtered(lambda s: s.id == subject_id)
        if not (name or '').strip() or not subject:
            raise UserError(_("Please provide a course name and a valid subject."))
        channel = request.env['slide.channel'].sudo().create({
            'name': name.strip(),
            'subject_id': subject.id,
            'user_id': request.env.user.id,
        })
        return request.redirect('/gsms/courses/%s' % channel.id)

    # ==================================================================
    # Chi tiết khóa học + nộp duyệt
    # ==================================================================

    @http.route('/gsms/courses/<int:channel_id>', type='http', auth='user',
                website=True, sitemap=False)
    def course_detail(self, channel_id, **kwargs):
        if not self._is_teacher():
            return request.not_found()
        channel = self._get_own_course(channel_id)
        if not channel:
            return request.not_found()
        lessons = channel.slide_ids.sorted('sequence')
        return request.render('gsms_elearning.teacher_course_detail', {
            'channel': channel,
            'lessons': lessons,
            'page_title': channel.name,
            'active_nav': 'account',
        })

    @http.route('/gsms/courses/<int:channel_id>/submit', type='http', auth='user',
                website=True, sitemap=False, methods=['POST'], csrf=True)
    def course_submit(self, channel_id, **kwargs):
        if not self._is_teacher():
            return request.not_found()
        channel = self._get_own_course(channel_id)
        if not channel:
            return request.not_found()
        # Không sudo(): action_submit() chỉ ghi state qua context guard
        # riêng của model, Teacher đã có write ACL/ir.rule đầy đủ trên
        # channel của chính mình.
        channel.action_submit()
        return request.redirect('/gsms/courses/%s' % channel.id)

    # ==================================================================
    # Bài học
    # ==================================================================

    @http.route('/gsms/courses/<int:channel_id>/lessons/new', type='http', auth='user',
                website=True, sitemap=False, methods=['GET'])
    def lesson_new(self, channel_id, **kwargs):
        if not self._is_teacher():
            return request.not_found()
        channel = self._get_own_course(channel_id)
        if not channel:
            return request.not_found()
        return request.render('gsms_elearning.teacher_lesson_new', {
            'channel': channel,
            'page_title': _('New Lesson'),
            'active_nav': 'account',
        })

    @http.route('/gsms/courses/<int:channel_id>/lessons/new', type='http', auth='user',
                website=True, sitemap=False, methods=['POST'], csrf=True)
    def lesson_create(self, channel_id, name=None, slide_category=None,
                       youtube_url=None, **kwargs):
        if not self._is_teacher():
            return request.not_found()
        channel = self._get_own_course(channel_id)
        if not channel:
            return request.not_found()
        if not (name or '').strip() or slide_category not in ('video', 'document', 'quiz'):
            raise UserError(_("Please provide a lesson title and a valid type."))

        vals = {
            'name': name.strip(),
            'channel_id': channel.id,
            'slide_category': slide_category,
            'sequence': (max(channel.slide_ids.mapped('sequence')) + 1) if channel.slide_ids else 1,
            # slide.slide có field website_published RIÊNG (không tự theo
            # channel) — _action_set_quiz_done() chặn chấm điểm quiz nếu
            # False. Channel.state='approved' (chưa đạt khi mới tạo bài)
            # mới là lớp chặn hiển thị thật sự (domain tường minh ở
            # gsms_student_courses.py), nên đặt True ngay từ đầu là an
            # toàn — không làm lộ nội dung sớm.
            'is_published': True,
        }
        if slide_category == 'video':
            if not youtube_url or not any(marker in youtube_url for marker in YOUTUBE_MARKERS):
                raise UserError(_("Please provide a valid YouTube URL."))
            vals['source_type'] = 'external'
            vals['url'] = youtube_url
        elif slide_category == 'document':
            upload = request.httprequest.files.get('document_file')
            if not upload or not upload.filename:
                raise UserError(_("Please choose a file to upload."))
            vals['source_type'] = 'local_file'
            vals['binary_content'] = base64.b64encode(upload.read())

        slide = request.env['slide.slide'].sudo().create(vals)
        if slide_category == 'quiz':
            return request.redirect('/gsms/courses/%s/lessons/%s' % (channel.id, slide.id))
        return request.redirect('/gsms/courses/%s' % channel.id)

    @http.route('/gsms/courses/<int:channel_id>/lessons/<int:slide_id>', type='http',
                auth='user', website=True, sitemap=False)
    def lesson_detail(self, channel_id, slide_id, **kwargs):
        if not self._is_teacher():
            return request.not_found()
        channel = self._get_own_course(channel_id)
        if not channel:
            return request.not_found()
        slide = self._get_own_slide(channel, slide_id)
        if not slide:
            return request.not_found()
        return request.render('gsms_elearning.teacher_lesson_detail', {
            'channel': channel,
            'slide': slide,
            'page_title': slide.name,
            'active_nav': 'account',
        })

    @http.route('/gsms/courses/<int:channel_id>/lessons/<int:slide_id>/questions/new',
                type='http', auth='user', website=True, sitemap=False,
                methods=['POST'], csrf=True)
    def question_create(self, channel_id, slide_id, question=None, **kwargs):
        if not self._is_teacher():
            return request.not_found()
        channel = self._get_own_course(channel_id)
        if not channel:
            return request.not_found()
        slide = self._get_own_slide(channel, slide_id)
        if not slide or slide.slide_category != 'quiz':
            return request.not_found()
        if not (question or '').strip():
            raise UserError(_("Please provide a question."))

        # answer_1..answer_4: text; correct_answer: index (1-4) của đáp án
        # đúng duy nhất — quiz đơn giản 1 đáp án đúng, đúng phạm vi MVP
        # (native slide.question hỗ trợ nhiều đáp án đúng nhưng không cần
        # ở đợt này).
        answers = []
        try:
            correct_index = int(kwargs.get('correct_answer') or 0)
        except (TypeError, ValueError):
            correct_index = 0
        for i in range(1, 5):
            text = (kwargs.get('answer_%s' % i) or '').strip()
            if text:
                answers.append((0, 0, {
                    'text_value': text,
                    'is_correct': i == correct_index,
                }))
        if len(answers) < 2 or correct_index not in range(1, 5):
            raise UserError(_("Please provide at least 2 answers and mark the correct one."))

        request.env['slide.question'].sudo().create({
            'slide_id': slide.id,
            'question': question.strip(),
            'answer_ids': answers,
        })
        return request.redirect('/gsms/courses/%s/lessons/%s' % (channel.id, slide.id))
