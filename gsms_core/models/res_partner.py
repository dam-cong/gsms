# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import AccessError

RELATIONSHIPS = [
    ('father', 'Father'),
    ('mother', 'Mother'),
    ('other', 'Other Guardian'),
]

TEACHER_EDITABLE_FIELDS = {'phone', 'email'}
MANAGEMENT_GROUPS = (
    'gsms_core.group_super_admin', 'gsms_core.group_school_admin',
    'gsms_core.group_cha_xu', 'gsms_core.group_truong_xu_doan',
)


class ResPartner(models.Model):
    _inherit = 'res.partner'

    type = fields.Selection(selection_add=[('parent', 'Parent')])
    relationship = fields.Selection(
        RELATIONSHIPS, string='Relationship',
    )
    is_emergency_contact = fields.Boolean(string='Emergency Contact')
    gsms_student_ids = fields.Many2many(
        'gsms.student',
        'gsms_student_res_partner_rel',
        'res_partner_id',
        'gsms_student_id',
        string='Students',
    )
    student_count = fields.Integer(
        string='Student Count', compute='_compute_student_count',
    )

    @api.depends('gsms_student_ids')
    def _compute_student_count(self):
        for partner in self:
            partner.student_count = len(partner.gsms_student_ids)

    def _is_teacher_only_user(self):
        user = self.env.user
        if not user.has_group('gsms_core.group_teacher'):
            return False
        return not any(user.has_group(group) for group in MANAGEMENT_GROUPS)

    def write(self, vals):
        if self._is_teacher_only_user():
            # Trừ chính bản thân Teacher (tự sửa hồ sơ mình qua
            # /gsms/account/info — không giới hạn field, đây là partner
            # gốc của user chứ không phải guardian) — chỉ giới hạn field
            # khi ghi vào partner KHÁC (guardian).
            guardians = self - self.env.user.partner_id
            extra_fields = set(vals) - TEACHER_EDITABLE_FIELDS
            if guardians and extra_fields:
                raise AccessError(_(
                    'Teachers can only update the phone and email of a '
                    'guardian.'
                ))
        return super().write(vals)

    def action_view_students(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Children'),
            'res_model': 'gsms.student',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.gsms_student_ids.ids)],
        }
