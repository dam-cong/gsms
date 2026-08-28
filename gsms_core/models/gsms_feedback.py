# -*- coding: utf-8 -*-
from odoo import SUPERUSER_ID, _, api, fields, models
from odoo.exceptions import UserError

# Phân loại quyết định vai trò xử lý — danh sách category cố định, không
# phải model cấu hình mới (theo quyết định đã chốt với người dùng
# 2026-08-16, xem docs/giai-doan-7-gop-y-phan-anh.md mục 3).
CATEGORY_RESPONSIBLE_GROUP = {
    'academic': 'gsms_core.group_school_admin',
    'pastoral': 'gsms_core.group_cha_xu',
    'youth_group': 'gsms_core.group_truong_xu_doan',
    'technical': 'gsms_core.group_school_admin',
    'other': 'gsms_core.group_school_admin',
}


class GsmsFeedback(models.Model):
    _name = 'gsms.feedback'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Feedback'
    _order = 'create_date desc'
    _rec_name = 'name'

    name = fields.Char(compute='_compute_name', store=False)
    code = fields.Char(string='Ticket No.', readonly=True, copy=False, tracking=True)
    subject = fields.Char(required=True, tracking=True)
    description = fields.Text(required=True)
    category = fields.Selection(
        [
            ('academic', 'Academic'),
            ('pastoral', 'Pastoral'),
            ('youth_group', 'Youth Group Activities'),
            ('technical', 'Technical'),
            ('other', 'Other'),
        ],
        required=True, tracking=True,
    )
    state = fields.Selection(
        [
            ('new', 'New'),
            ('in_progress', 'In Progress'),
            ('resolved', 'Resolved'),
            ('closed', 'Closed'),
        ],
        default='new', required=True, tracking=True,
    )
    user_id = fields.Many2one(
        'res.users', string='Submitted by', default=lambda self: self.env.user,
        readonly=True,
    )
    assigned_user_id = fields.Many2one('res.users', string='Assigned to', tracking=True)
    company_id = fields.Many2one(
        'res.company', string='School', required=True,
        default=lambda self: self.env.company,
    )
    # Ảnh đính kèm gửi từ Portal lúc tạo (gsms_portal — ir.attachment,
    # res_model/res_id trỏ thẳng record này, không qua chatter message).
    # Chỉ hiển thị (readonly trong view) — chưa có nhu cầu Admin tự thêm/
    # xoá ảnh từ đây, tránh over-engineer.
    image_ids = fields.Many2many(
        'ir.attachment', string='Photos', compute='_compute_image_ids',
    )

    @api.depends('subject', 'category')
    def _compute_name(self):
        category_labels = dict(self._fields['category'].selection)
        for feedback in self:
            label = category_labels.get(feedback.category)
            feedback.name = (
                '[%s] %s' % (label, feedback.subject)
                if label and feedback.subject else (feedback.subject or '')
            )

    def _compute_image_ids(self):
        for feedback in self:
            feedback.image_ids = self.env['ir.attachment'].search([
                ('res_model', '=', 'gsms.feedback'), ('res_id', '=', feedback.id),
                ('mimetype', 'like', 'image/%'),
            ])

    def action_start(self):
        for feedback in self:
            if feedback.state != 'new':
                raise UserError(_("Only new feedback can be started."))
            feedback.write({
                'state': 'in_progress',
                'assigned_user_id': self.env.user.id,
            })

    def action_resolve(self):
        for feedback in self:
            if feedback.state != 'in_progress':
                raise UserError(_("Only feedback in progress can be resolved."))
            feedback.state = 'resolved'

    def action_close(self):
        for feedback in self:
            if feedback.state != 'resolved':
                raise UserError(_("Only resolved feedback can be closed."))
            feedback.state = 'closed'

    def action_reopen(self):
        for feedback in self:
            if feedback.state not in ('resolved', 'closed'):
                raise UserError(_("Only resolved or closed feedback can be reopened."))
            feedback.state = 'in_progress'

    def _get_responsible_users(self):
        self.ensure_one()
        group_xmlid = CATEGORY_RESPONSIBLE_GROUP.get(self.category)
        group = self.env.ref(group_xmlid, raise_if_not_found=False) if group_xmlid else False
        if not group:
            return self.env['res.users']
        return self.env['res.users'].search([
            ('company_ids', 'in', self.company_id.ids),
            ('group_ids', 'in', group.ids),
        ])

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('code'):
                company_id = vals.get('company_id') or self.env.company.id
                # sudo(): ir.sequence chỉ có ACL cho base.group_user (nội
                # bộ) — submitter Portal (base.group_portal) không đọc/gọi
                # next_by_code() được nếu không sudo; sinh mã phiếu là hệ
                # quả tự động của create(), không phải hành động Portal
                # user tự ý thao tác trên model khác.
                vals['code'] = self.env['ir.sequence'].sudo().with_company(
                    company_id,
                ).next_by_code('gsms.feedback')
        records = super().create(vals_list)
        for record in records:
            record._notify_responsible()
        return records

    def _notify_responsible(self):
        self.ensure_one()
        # sudo(): Portal user (Teacher/Student/Parent, chỉ base.group_portal)
        # không có quyền tạo mail.activity theo ACL chuẩn của module mail
        # (yêu cầu base.group_user) — báo cho nhóm phụ trách là hệ quả tự
        # động của việc gửi feedback, không phải hành động Portal user tự ý
        # thực hiện trên model khác (cùng tinh thần action_submit của
        # gsms.report.card).
        users = self.sudo()._get_responsible_users()
        if not users:
            return
        for user in users:
            self.sudo().activity_schedule(
                'mail.mail_activity_data_todo',
                user_id=user.id,
                summary=_('New feedback: %s') % self.subject,
            )
        # with_user(SUPERUSER_ID): tránh gsms.notification._check_teacher_scope()
        # hiểu nhầm đây là thông báo do chính Teacher (khi Teacher là người
        # gửi feedback) tự soạn cho lớp mình — notif này là hệ quả tự động
        # báo cho nhóm phụ trách (School Admin/Cha xứ/Trưởng xứ đoàn), không
        # liên quan tới lớp học/học sinh của người gửi.
        notif = self.env['gsms.notification'].with_user(SUPERUSER_ID).create({
            'title': _('New feedback: %s') % self.subject,
            'body': self.description,
            'notification_type': 'normal',
            'scope': 'custom',
            'company_id': self.company_id.id,
            'partner_ids': [(6, 0, users.partner_id.ids)],
        })
        notif.action_send()
