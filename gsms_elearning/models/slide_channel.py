# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

# Context key đánh dấu write() đang được gọi từ chính action_submit/
# approve/reject — chặn mọi nơi khác ghi thẳng field 'state' để bypass
# _check_is_approver() (cùng pattern với gsms.report.card, xem
# gsms_core/models/gsms_report_card.py — CLAUDE.md mục 3.2: permission
# hành động đặc biệt phải code tay, không dựa vào access right chung).
ALLOW_STATE_WRITE_KEY = 'gsms_elearning_allow_state_write'


APPROVER_GROUPS = ('gsms_core.group_school_admin', 'gsms_core.group_cha_xu')


class SlideChannel(models.Model):
    _inherit = 'slide.channel'

    subject_id = fields.Many2one(
        'gsms.subject', string='Subject', required=True,
    )
    company_id = fields.Many2one(
        related='subject_id.level_id.company_id', store=True, readonly=True,
    )
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('submitted', 'Submitted'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        default='draft', required=True, tracking=True,
    )

    @api.depends('user_id')
    def _compute_can_publish(self):
        # website_slides gốc chỉ cho can_publish=True với chính user_id
        # (Teacher) hoặc group_website_slides_manager (CRUD toàn company —
        # không muốn cấp cho approver, xem action_approve()). School
        # Admin/Cha xứ đã được _check_is_approver() xác thực riêng ở tầng
        # action, nên hợp lệ để họ publish (approve) khóa học không phải
        # của mình.
        super()._compute_can_publish()
        approver_user = any(
            self.env.user.has_group(group) for group in APPROVER_GROUPS
        )
        if approver_user:
            self.filtered(lambda c: not c.can_publish).can_publish = True

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Ép cả 2 field cùng lúc trong vals — _compute_enroll (compute
            # phụ thuộc visibility) không kịp chạy trước khi Postgres kiểm
            # tra CHECK constraint slide_channel_check_enroll ngay trên
            # câu INSERT đầu tiên (đã verify qua lỗi CheckViolation thật
            # khi chỉ ép mỗi visibility).
            vals['visibility'] = 'members'
            vals['enroll'] = 'invite'
        return super().create(vals_list)

    def write(self, vals):
        if 'state' in vals and not self.env.context.get(ALLOW_STATE_WRITE_KEY):
            raise UserError(_(
                "Use the Submit/Approve/Reject buttons to change the course status."
            ))
        # Không bao giờ cho phép course rời khỏi visibility='members' —
        # đây là điều kiện bắt buộc để base ir.rule của website_slides
        # (rule_slide_channel_visibility_signed_in_user) chỉ cấp quyền
        # đọc qua is_member/is_member_invited do chính ta kiểm soát, thay
        # vì public/connected/link (rò rỉ xuyên company/lớp) — xem
        # docs/giai-doan-11-elearning-gamification.md mục kiến trúc.
        vals.pop('visibility', None)
        return super().write(vals)

    def _get_approvers(self):
        approver_groups = self.env.ref('gsms_core.group_school_admin') | self.env.ref(
            'gsms_core.group_cha_xu',
        )
        return self.env['res.users'].search([
            ('company_ids', 'in', self.company_id.ids),
            ('group_ids', 'in', approver_groups.ids),
        ])

    def _check_is_approver(self):
        if not (self.env.user.has_group('gsms_core.group_school_admin')
                or self.env.user.has_group('gsms_core.group_cha_xu')):
            raise AccessError(_(
                "Only School Admin or Parish Priest can approve or reject courses."
            ))

    def action_submit(self):
        for channel in self:
            if channel.state not in ('draft', 'rejected'):
                raise UserError(_("Only draft or rejected courses can be submitted."))
            channel.with_context(**{ALLOW_STATE_WRITE_KEY: True}).write({
                'state': 'submitted',
            })
            # sudo(): Teacher không có quyền tạo mail.activity cho user
            # khác theo ACL chuẩn của module mail — giao hoạt động duyệt
            # là hệ quả tự động của action_submit, không phải hành động
            # Teacher tự ý thực hiện trên model khác (cùng pattern
            # gsms.report.card.action_submit()).
            for approver in channel._get_approvers():
                channel.sudo().activity_schedule(
                    'mail.mail_activity_data_todo',
                    user_id=approver.id,
                    summary=_('Review course: %s') % channel.name,
                )

    def action_approve(self):
        self._check_is_approver()
        for channel in self:
            if channel.state != 'submitted':
                raise UserError(_("Only submitted courses can be approved."))
            channel.with_context(**{ALLOW_STATE_WRITE_KEY: True}).write({
                'state': 'approved',
                'website_published': True,
            })
            channel.activity_ids.sudo().action_feedback(feedback=_('Approved'))

    def action_reject(self):
        self._check_is_approver()
        for channel in self:
            if channel.state != 'submitted':
                raise UserError(_("Only submitted courses can be rejected."))
            channel.with_context(**{ALLOW_STATE_WRITE_KEY: True}).sudo().write({
                'state': 'rejected',
                'website_published': False,
            })
            channel.activity_ids.sudo().action_feedback(feedback=_('Rejected'))
