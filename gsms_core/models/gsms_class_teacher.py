# -*- coding: utf-8 -*-
from odoo import api, fields, models


class GsmsClassTeacher(models.Model):
    _name = 'gsms.class.teacher'
    _description = 'Class Teacher Assignment'
    _rec_name = 'name'

    name = fields.Char(compute='_compute_name', store=False)
    class_id = fields.Many2one(
        'gsms.class', string='Class', required=True, ondelete='cascade',
    )
    teacher_id = fields.Many2one(
        'gsms.teacher', string='Teacher', required=True, ondelete='cascade',
    )
    company_id = fields.Many2one(
        related='class_id.company_id', store=True, readonly=True,
    )
    role = fields.Selection(
        [('homeroom', 'Homeroom Teacher'), ('assistant', 'Assistant Teacher')],
        required=True, default='assistant',
    )
    active = fields.Boolean(default=True)

    _class_teacher_uniq = models.Constraint(
        'unique(class_id, teacher_id)',
        'This teacher is already assigned to this class.',
    )

    @api.depends('teacher_id.name', 'class_id.name')
    def _compute_name(self):
        for assignment in self:
            parts = [assignment.teacher_id.name, assignment.class_id.name]
            assignment.name = ' - '.join(part for part in parts if part)
