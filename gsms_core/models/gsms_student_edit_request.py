# -*- coding: utf-8 -*-
from markupsafe import escape

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

# Field hồ sơ gsms.student mà phụ huynh được đề xuất sửa. Không bao gồm:
# mshs/state/active (danh tính, trạng thái — do quản lý kiểm soát) và
# guardian_ids/với res.partner (phụ huynh tự quản hồ sơ tài khoản của mình
# qua trang Info). Whitelist BẮT BUỘC vì thay đổi sẽ được áp dụng bằng
# sudo() khi duyệt — không bao giờ tin giá trị ngoài danh sách này.
PARENT_EDITABLE_FIELDS = {
    'name', 'date_of_birth', 'gender', 'place_of_birth', 'identity_number',
    'address', 'health_note', 'special_circumstance_note',
    'origin_parish', 'origin_sub_parish', 'origin_diocese', 'origin_address',
    'referring_priest_name', 'referring_priest_phone',
}

# Thứ tự hiển thị diff khi trình duyệt yêu cầu (trên trang duyệt của GLV/
# Trưởng xứ đoàn và trong thông báo cho phụ huynh).
PRESENTATION_FIELDS = (
    'name', 'date_of_birth', 'gender', 'place_of_birth', 'identity_number',
    'address', 'health_note', 'special_circumstance_note',
    'origin_parish', 'origin_sub_parish', 'origin_diocese', 'origin_address',
    'referring_priest_name', 'referring_priest_phone',
)

SACRAMENT_TYPES = ['baptism', 'communion', 'confirmation']

# Context key đánh dấu write() đang được gọi từ chính action_approve/
# action_reject (pattern gsms.report.card.ALLOW_STATE_WRITE_KEY).
ALLOW_STATE_WRITE_KEY = 'gsms_student_edit_request_allow_state_write'


class GsmsStudentEditRequest(models.Model):
    """Yêu cầu phụ huynh đề xuất chỉnh sửa hồ sơ thiếu nhi, chờ GLV (đúng
    lớp, theo ir.rule) hoặc Trưởng xứ đoàn phê duyệt. Khi approve, áp dụng
    requested_changes lên gsms.student bằng sudo() — chủ ý vượt giới hạn
    TEACHER_EDITABLE_FIELDS của gsms.student.write() vì đây là luồng duyệt
    có quy trình (audit: approver_id/approval_date), không phải teacher tự
    ghi thẳng. Mọi input từ portal đều được _validate_requested_changes()
    kiểm tra theo whitelist."""
    _name = 'gsms.student.edit.request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Student Edit Request'
    _order = 'create_date desc, id desc'
    _rec_name = 'name'

    name = fields.Char(compute='_compute_name', store=False)
    student_id = fields.Many2one(
        'gsms.student', string='Student', required=True, ondelete='cascade',
        index=True,
    )
    company_id = fields.Many2one(
        related='student_id.company_id', store=True, readonly=True,
        index=True,
    )
    state = fields.Selection(
        [
            ('submitted', 'Submitted'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        default='submitted', required=True, tracking=True,
    )
    requested_by_id = fields.Many2one(
        'res.partner', string='Requested By', required=True, tracking=True,
    )
    # {field: new_value} với field thuộc PARENT_EDITABLE_FIELDS (+ khoá đặc
    # biệt 'sacraments'). Ngày lưu dạng chuỗi ISO. Khoá chỉ của trường có
    # giá trị mới khác giá trị hiện tại (không cho phép xoá rỗng).
    requested_changes = fields.Json(string='Requested Changes')
    note = fields.Text(string='Note')
    approver_id = fields.Many2one(
        'res.users', string='Approver', readonly=True,
    )
    approval_date = fields.Datetime(string='Approved On', readonly=True)
    rejected_date = fields.Datetime(string='Rejected On', readonly=True)
    feedback = fields.Text(string='Feedback', readonly=True)
    active = fields.Boolean(default=True)

    @api.depends('student_id.name', 'state')
    def _compute_name(self):
        for req in self:
            req.name = '%s (%s)' % (req.student_id.name or '', req.state or '')

    # ------------------------------------------------------------------
    # Validate requested_changes — gọi khi create (và re-validate khi approve
    # trước khi áp dụng bằng sudo()).
    # ------------------------------------------------------------------

    @api.model
    def _validate_requested_changes(self, student, changes):
        if not isinstance(changes, dict) or not changes:
            raise UserError(_("No changes were submitted."))
        fields_cfg = student._fields
        cleaned = {}
        for field, value in changes.items():
            if field == 'sacraments':
                continue
            if field not in PARENT_EDITABLE_FIELDS:
                raise UserError(_("Field '%s' cannot be edited.") % field)
            f = fields_cfg[field]
            if f.type == 'date':
                date_str = (value.strip() if isinstance(value, str) and value.strip() else False)
                if not date_str:
                    raise UserError(_("Invalid date for %s.") % f.string)
                try:
                    date_val = fields.Date.to_date(date_str)
                except (ValueError, TypeError):
                    date_val = False
                if not date_val:
                    raise UserError(_("Invalid date for %s.") % f.string)
                cleaned[field] = fields.Date.to_string(date_val)
            elif f.type == 'selection':
                if value not in {v for v, _l in f.get_values(self.env)}:
                    raise UserError(_("Invalid value for %s.") % f.string)
                cleaned[field] = value
            elif f.type in ('char', 'text'):
                text = value.strip() if isinstance(value, str) else ''
                if not text:
                    raise UserError(_("%s cannot be empty.") % f.string)
                cleaned[field] = text
            else:
                raise UserError(_("Field '%s' is not supported for edits.") % field)
        sacraments = changes.get('sacraments')
        if sacraments:
            if not isinstance(sacraments, list):
                raise UserError(_("Invalid sacraments data."))
            sac_labels = dict(
                student.sacrament_ids._fields['sacrament_type']._description_selection(self.env),
            )
            cleaned_sacs = []
            for sac in sacraments:
                if not isinstance(sac, dict):
                    raise UserError(_("Invalid sacraments data."))
                st = sac.get('sacrament_type')
                if st not in SACRAMENT_TYPES:
                    raise UserError(_("Invalid sacrament type."))
                entry = {'sacrament_type': st}
                state_val = sac.get('state')
                if state_val not in ('done', 'not_done', 'unknown'):
                    raise UserError(_("Invalid state for %s.") % (sac_labels.get(st) or st))
                entry['state'] = state_val
                date_str = (sac.get('date') or '').strip()
                if date_str:
                    try:
                        date_val = fields.Date.to_date(date_str)
                    except (ValueError, TypeError):
                        date_val = False
                    if not date_val:
                        raise UserError(_("Invalid date for %s.") % (sac_labels.get(st) or st))
                    entry['date'] = fields.Date.to_string(date_val)
                else:
                    entry['date'] = False
                entry['parish'] = (sac.get('parish') or '').strip() or False
                entry['diocese'] = (sac.get('diocese') or '').strip() or False
                cleaned_sacs.append(entry)
            cleaned['sacraments'] = cleaned_sacs
        if not cleaned:
            raise UserError(_("No valid changes were detected."))
        return cleaned

    # ------------------------------------------------------------------
    # write guard — nhánh report card: trạng thái + nội dung chỉ đổi qua
    # action chuẩn, không cho portal ghi lại sau khi tạo.
    # ------------------------------------------------------------------

    def write(self, vals):
        if not self.env.context.get(ALLOW_STATE_WRITE_KEY):
            locked = {'student_id', 'requested_changes', 'requested_by_id'} & set(vals)
            if locked:
                raise UserError(_(
                    "A student edit request cannot be modified after submission."
                ))
            if 'state' in vals:
                raise UserError(_(
                    "Use the Approve/Reject actions to change the request status."
                ))
        return super().write(vals)

    @api.model_create_multi
    def create(self, vals_list):
        # Phụ huynh chỉ được tạo cho con của mình: kiểm tra qua bộ học sinh
        # đọc được theo ir.rule (search([]) đã bị lọc theo guardian).
        for vals in vals_list:
            student = self.env['gsms.student'].browse(vals.get('student_id'))
            if not student or student.id not in self.env['gsms.student'].search([]).ids:
                raise AccessError(_("You can only request edits for your own children."))
            vals['requested_changes'] = self._validate_requested_changes(
                student, vals.get('requested_changes') or {},
            )
            if not vals.get('requested_by_id'):
                vals['requested_by_id'] = self.env.user.partner_id.id
        requests = super().create(vals_list)
        requests._schedule_approval_activities()
        return requests

    # ------------------------------------------------------------------
    # Approvers + duyệt
    # ------------------------------------------------------------------

    def _class_teacher_users(self):
        # sudo(): chỉ dùng để xác định người cần thông báo (không phải
        # quyết định duyệt) — Phụ huynh tạo request không có quyền đọc
        # res.users, nhưng vẫn cần tính được GLV chủ nhiệm để giao activity.
        self.ensure_one()
        return self.sudo().student_id.enrollment_ids.filtered('active').class_id.mapped(
            'class_teacher_ids.teacher_id.user_id',
        ).filtered(lambda u: u.active)

    def _get_approvers(self):
        self.ensure_one()
        teacher_users = self._class_teacher_users()
        manage_group = self.env.ref('gsms_core.group_truong_xu_doan')
        manage_users = self.env['res.users'].sudo().search([
            ('company_ids', 'in', self.company_id.ids),
            ('group_ids', 'in', manage_group.id),
        ])
        return teacher_users | manage_users

    def _schedule_approval_activities(self):
        for req in self:
            for approver in req._get_approvers():
                req.sudo().activity_schedule(
                    'mail.mail_activity_data_todo',
                    user_id=approver.id,
                    summary=_('Review profile edit request: %s') % req.student_id.name,
                )

    def _check_is_approver(self):
        user = self.env.user
        if not (user.has_group('gsms_core.group_truong_xu_doan')
                or user.has_group('gsms_core.group_teacher')):
            raise AccessError(_(
                "Only a class teacher or the Youth Group Leader can approve "
                "or reject student edit requests."
            ))
        # GLV chỉ duyệt cho học sinh còn trong phạm vi lớp mình được giao
        # (ir.rule lọc trên gsms.student) — kiểm tra lại tại thời điểm duyệt.
        for req in self:
            if not user.has_group('gsms_core.group_truong_xu_doan'):
                if req.student_id.id not in req.env['gsms.student'].search([]).ids:
                    raise AccessError(_(
                        "You can only review requests for students in your own classes."
                    ))

    def action_approve(self):
        self._check_is_approver()
        for req in self:
            if req.state != 'submitted':
                raise UserError(_("Only submitted requests can be approved."))
            changes = req._validate_requested_changes(
                req.student_id, req.requested_changes or {},
            )
            basic = {k: v for k, v in changes.items() if k != 'sacraments'}
            if basic:
                # sudo(): luồng duyệt được phép ghi mọi field (không bị giới
                # hạn TEACHER_EDITABLE_FIELDS của gsms.student.write()).
                req.student_id.sudo().write(basic)
            for sac in changes.get('sacraments') or []:
                line = req.student_id.sacrament_ids.filtered(
                    lambda s: s.sacrament_type == sac['sacrament_type'],
                )
                vals = {k: v for k, v in sac.items() if k != 'sacrament_type'}
                if line:
                    line.sudo().write(vals)
                else:
                    req.student_id.sudo().write({
                        'sacrament_ids': [(0, 0, dict(vals, sacrament_type=sac['sacrament_type']))],
                    })
            req.with_context(**{ALLOW_STATE_WRITE_KEY: True}).write({
                'state': 'approved',
                'approver_id': req.env.user.id,
                'approval_date': fields.Datetime.now(),
            })
            req._notify_result('approved')
            req.activity_ids.sudo().action_feedback(feedback=_('Approved'))

    def action_reject(self, feedback=False):
        self._check_is_approver()
        if not feedback or not (feedback.strip() if isinstance(feedback, str) else ''):
            raise UserError(_("A rejection reason (feedback) is required."))
        for req in self:
            if req.state != 'submitted':
                raise UserError(_("Only submitted requests can be rejected."))
            req.with_context(**{ALLOW_STATE_WRITE_KEY: True}).write({
                'state': 'rejected',
                'approver_id': req.env.user.id,
                'rejected_date': fields.Datetime.now(),
                'feedback': feedback.strip(),
            })
            req._notify_result('rejected')
            req.activity_ids.sudo().action_feedback(feedback=_('Rejected: %s') % feedback.strip())

    def _notify_result(self, state):
        # Thông báo PHỤ HUYNH tái dùng cơ chế chuẩn gsms.notification
        # (action_send — hiển thị đúng tab "Thông báo" của Portal nhờ
        # mail.notification + bus realtime), không tự message_post lẻ.
        # sudo() vì chạy trong env Portal/approver.
        self.ensure_one()
        state_label = _('approved') if state == 'approved' else _('rejected')
        title = _('Profile edit request %s') % self.student_id.name
        msg = _('Your request to update the profile of %s has been %s.') % (
            self.student_id.name, state_label,
        )
        if state == 'rejected' and self.feedback:
            msg += ' %s: %s' % (_('Reason'), self.feedback)
        self.env['gsms.notification'].sudo().create({
            'company_id': self.company_id.id,
            'title': title,
            'body': '<p>%s</p>' % escape(msg),
            'scope': 'custom',
            'partner_ids': [(6, 0, [self.requested_by_id.id])],
        }).action_send()

    # ------------------------------------------------------------------
    # Hiển thị diff "old → new" cho trang duyệt.
    # ------------------------------------------------------------------

    def _changes_rows(self):
        self.ensure_one()
        student = self.student_id
        changes = self.requested_changes or {}
        rows = []
        # fields_get() trả field_description đã dịch theo lang hiện tại;
        # f.string (thuộc tính field) luôn là chuỗi nguồn tiếng Anh.
        field_labels = student.fields_get(list(PRESENTATION_FIELDS))
        for field in PRESENTATION_FIELDS:
            if field not in changes:
                continue
            new = changes[field]
            if new in (None, False, ''):
                continue
            f = student._fields[field]
            old = student[field] or '—'
            if field == 'date_of_birth':
                old = fields.Date.to_string(old) if old != '—' else '—'
            if f.type == 'selection':
                labels = dict(f._description_selection(self.env))
                old = labels.get(old) or old
                new = labels.get(new) or new
            rows.append({
                'label': field_labels[field]['string'],
                'old': old,
                'new': new,
            })
        sac_labels = dict(
            student.sacrament_ids._fields['sacrament_type']._description_selection(self.env),
        )
        for sac in changes.get('sacraments') or []:
            label = sac_labels.get(sac.get('sacrament_type'), sac.get('sacrament_type'))
            parts = []
            for key, key_label in (
                ('state', _('State')), ('date', _('Date')),
                ('parish', _('Parish')), ('diocese', _('Diocese')),
            ):
                val = sac.get(key)
                if val:
                    parts.append('%s: %s' % (key_label, val))
            rows.append({'label': label, 'old': '—', 'new': ', '.join(parts)})
        return rows