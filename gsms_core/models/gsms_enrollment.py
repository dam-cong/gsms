# -*- coding: utf-8 -*-
from odoo import api, fields, models


class GsmsEnrollment(models.Model):
    _name = 'gsms.enrollment'
    _inherit = ['mail.thread']
    _description = 'Enrollment'
    _order = 'class_id'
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
    company_id = fields.Many2one(
        related='class_id.company_id', store=True, readonly=True,
    )
    academic_year_id = fields.Many2one(
        related='class_id.academic_year_id', store=True, readonly=True,
    )
    active = fields.Boolean(default=True, tracking=True)

    _student_class_uniq = models.Constraint(
        'unique(student_id, class_id)',
        'This student is already enrolled in this class.',
    )

    @api.depends('student_id.name', 'class_id.name')
    def _compute_name(self):
        for enrollment in self:
            parts = [enrollment.student_id.name, enrollment.class_id.name]
            enrollment.name = ' - '.join(part for part in parts if part)
