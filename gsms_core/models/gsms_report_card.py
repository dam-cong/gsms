# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

# Field nghiệp vụ bị khoá sau khi học bạ đã duyệt (approved) — chỉ 'state'
# (qua action_submit/approve/reject) mới được phép đổi sau mốc này.
PROTECTED_FIELDS = {'student_id', 'class_id', 'academic_year_id', 'conclusion'}

# Context key đánh dấu write() đang được gọi từ chính action_submit/
# approve/reject — chặn mọi nơi khác (kể cả group có quyền write theo
# ir.model.access.csv, ví dụ teacher) ghi thẳng field 'state' để bypass
# _check_is_approver() (theo CLAUDE.md mục 3.2: permission hành động đặc
# biệt phải code tay, không dựa vào access right chung của model).
ALLOW_STATE_WRITE_KEY = 'gsms_report_card_allow_state_write'


class GsmsReportCard(models.Model):
    _name = 'gsms.report.card'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Report Card'
    _order = 'academic_year_id desc, class_id, student_id'
    _rec_name = 'name'

    name = fields.Char(compute='_compute_name', store=False)
    student_id = fields.Many2one(
        'gsms.student', string='Student', required=True, ondelete='cascade',
        tracking=True,
    )
    class_id = fields.Many2one(
        'gsms.class', string='Class', required=True, ondelete='cascade',
        tracking=True,
    )
    academic_year_id = fields.Many2one(
        'gsms.academic.year', string='Academic Year', required=True,
        ondelete='cascade', tracking=True,
    )
    company_id = fields.Many2one(
        related='class_id.company_id', store=True, readonly=True,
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
    conclusion = fields.Selection(
        [
            ('promoted', 'Promoted'),
            ('reconsider', 'Reconsider'),
            ('held_back', 'Held Back'),
        ],
        string='Conclusion', tracking=True,
    )
    grade_ids = fields.Many2many(
        'gsms.grade', string='Grades', compute='_compute_grade_ids',
    )
    conduct_ids = fields.Many2many(
        'gsms.conduct', string='Conducts', compute='_compute_grade_ids',
    )
    average_score = fields.Float(string='Average Score', compute='_compute_grade_ids')
    academic_rank = fields.Selection(
        [
            ('excellent', 'Excellent'),
            ('good', 'Good'),
            ('average', 'Average'),
            ('weak', 'Weak'),
        ],
        string='Academic Rank', compute='_compute_academic_rank', store=True,
    )
    active = fields.Boolean(default=True)
    submitted_date = fields.Datetime(string='Submitted On', readonly=True)
    approved_date = fields.Datetime(string='Approved On', readonly=True)

    _student_academic_year_uniq = models.Constraint(
        'unique(student_id, academic_year_id)',
        'This student already has a report card for this academic year.',
    )

    @api.depends('student_id.name', 'academic_year_id.name')
    def _compute_name(self):
        for card in self:
            parts = [card.student_id.name, card.academic_year_id.name]
            card.name = ' - '.join(part for part in parts if part)

    @api.depends('student_id', 'academic_year_id')
    def _compute_grade_ids(self):
        for card in self:
            if card.student_id and card.academic_year_id:
                card.grade_ids = self.env['gsms.grade'].search([
                    ('student_id', '=', card.student_id.id),
                    ('academic_year_id', '=', card.academic_year_id.id),
                ])
                card.conduct_ids = self.env['gsms.conduct'].search([
                    ('student_id', '=', card.student_id.id),
                    ('academic_year_id', '=', card.academic_year_id.id),
                ])
            else:
                card.grade_ids = False
                card.conduct_ids = False
            card.average_score = (
                sum(card.grade_ids.mapped('score')) / len(card.grade_ids)
                if card.grade_ids else 0.0
            )

    @api.depends('average_score', 'company_id')
    def _compute_academic_rank(self):
        for card in self:
            company = card.company_id
            if not company or not card.average_score:
                card.academic_rank = False
            elif card.average_score >= company.gsms_rank_excellent_min:
                card.academic_rank = 'excellent'
            elif card.average_score >= company.gsms_rank_good_min:
                card.academic_rank = 'good'
            elif card.average_score >= company.gsms_rank_average_min:
                card.academic_rank = 'average'
            else:
                card.academic_rank = 'weak'

    def write(self, vals):
        if 'state' in vals and not self.env.context.get(ALLOW_STATE_WRITE_KEY):
            raise UserError(_(
                "Use the Submit/Approve/Reject buttons to change the report card status."
            ))
        if PROTECTED_FIELDS & set(vals) and self.filtered(lambda r: r.state == 'approved'):
            raise UserError(_(
                "This report card has been approved and can no longer be edited."
            ))
        return super().write(vals)

    def _get_approvers(self):
        approver_groups = self.env.ref('gsms_core.group_cha_xu') | self.env.ref(
            'gsms_core.group_truong_xu_doan',
        )
        return self.env['res.users'].search([
            ('company_ids', 'in', self.company_id.ids),
            ('group_ids', 'in', approver_groups.ids),
        ])

    def _check_is_approver(self):
        if not (self.env.user.has_group('gsms_core.group_cha_xu')
                or self.env.user.has_group('gsms_core.group_truong_xu_doan')):
            raise AccessError(_(
                "Only Parish Priest or Youth Group Leader can approve or reject report cards."
            ))

    def action_submit(self):
        for card in self:
            if card.state not in ('draft', 'rejected'):
                raise UserError(_("Only draft or rejected report cards can be submitted."))
            card.with_context(**{ALLOW_STATE_WRITE_KEY: True}).write({
                'state': 'submitted',
                'submitted_date': fields.Datetime.now(),
            })
            card._recompute_academic_rank()
            # sudo() vì Teacher (Portal, chỉ có base.group_portal) không
            # có quyền tạo mail.activity theo ACL chuẩn của module mail
            # (yêu cầu base.group_user) — việc giao hoạt động duyệt cho
            # Cha xứ/Trưởng xứ đoàn là hệ quả tự động của action_submit,
            # không phải hành động Teacher tự ý thực hiện trên model khác.
            for approver in card._get_approvers():
                card.sudo().activity_schedule(
                    'mail.mail_activity_data_todo',
                    user_id=approver.id,
                    summary=_('Review report card: %s') % card.student_id.name,
                )

    def action_approve(self):
        self._check_is_approver()
        for card in self:
            if card.state != 'submitted':
                raise UserError(_("Only submitted report cards can be approved."))
            card.with_context(**{ALLOW_STATE_WRITE_KEY: True}).write({
                'state': 'approved',
                'approved_date': fields.Datetime.now(),
            })
            card._recompute_academic_rank()
            card.activity_ids.sudo().action_feedback(feedback=_('Approved'))

    def action_reject(self):
        self._check_is_approver()
        for card in self:
            if card.state != 'submitted':
                raise UserError(_("Only submitted report cards can be rejected."))
            card.with_context(**{ALLOW_STATE_WRITE_KEY: True}).state = 'rejected'
            card.activity_ids.sudo().action_feedback(feedback=_('Rejected'))

    @api.model
    def get_or_create(self, student_id, class_id, academic_year_id):
        # search bằng sudo() để tránh tạo trùng (vi phạm unique
        # student_id+academic_year_id) khi học sinh đã có report card từ
        # một lớp khác (chuyển lớp giữa năm) mà ir.rule của user hiện tại
        # không nhìn thấy được.
        card = self.sudo().search([
            ('student_id', '=', student_id),
            ('academic_year_id', '=', academic_year_id),
        ], limit=1)
        if not card:
            card = self.create({
                'student_id': student_id,
                'class_id': class_id,
                'academic_year_id': academic_year_id,
            })
            card._recompute_academic_rank()
        else:
            if card.class_id.id != class_id:
                try:
                    card.sudo().write({'class_id': class_id})
                except UserError:
                    pass
            card._recompute_academic_rank()
        return self.browse(card.id)

    def _recompute_academic_rank(self):
        """Recompute and persist academic_rank for these cards."""
        for card in self:
            company = card.company_id
            if not company or not card.average_score:
                rank = False
            elif card.average_score >= company.gsms_rank_excellent_min:
                rank = 'excellent'
            elif card.average_score >= company.gsms_rank_good_min:
                rank = 'good'
            elif card.average_score >= company.gsms_rank_average_min:
                rank = 'average'
            else:
                rank = 'weak'
            if card.academic_rank != rank:
                card.with_context(**{ALLOW_STATE_WRITE_KEY: True}).write({
                    'academic_rank': rank,
                })

    def action_recompute_rank(self):
        """Manual recompute — Admin button after changing thresholds."""
        self._recompute_academic_rank()
