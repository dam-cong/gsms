# -*- coding: utf-8 -*-
from odoo import _, api, fields, models

RELATIONSHIPS = [
    ('father', 'Father'),
    ('mother', 'Mother'),
    ('other', 'Other Guardian'),
]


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

    def action_view_students(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Children'),
            'res_model': 'gsms.student',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.gsms_student_ids.ids)],
        }
