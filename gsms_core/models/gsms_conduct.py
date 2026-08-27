# -*- coding: utf-8 -*-
from odoo import api, fields, models


class GsmsConduct(models.Model):
    _name = 'gsms.conduct'
    _description = 'Conduct'
    _order = 'term_id, class_id, student_id'
    _rec_name = 'name'

    name = fields.Char(compute='_compute_name', store=False)
    student_id = fields.Many2one(
        'gsms.student', string='Student', required=True, ondelete='cascade',
    )
    class_id = fields.Many2one(
        'gsms.class', string='Class', required=True, ondelete='cascade',
    )
    term_id = fields.Many2one(
        'gsms.term', string='Term', required=True, ondelete='cascade',
    )
    state = fields.Selection(
        [
            ('good', 'Good'),
            ('fair', 'Fair'),
            ('average', 'Average'),
            ('weak', 'Weak'),
        ],
        string='Conduct', default='good', required=True,
    )
    academic_year_id = fields.Many2one(
        related='term_id.academic_year_id', store=True, readonly=True,
    )
    company_id = fields.Many2one(
        related='class_id.company_id', store=True, readonly=True,
    )
    active = fields.Boolean(default=True)

    _student_class_term_uniq = models.Constraint(
        'unique(student_id, class_id, term_id)',
        'This student already has a conduct record for this term.',
    )

    @api.depends('student_id.name', 'term_id.name')
    def _compute_name(self):
        for conduct in self:
            parts = [conduct.student_id.name, conduct.term_id.name]
            conduct.name = ' - '.join(part for part in parts if part)
