# -*- coding: utf-8 -*-
from odoo import api, fields, models


class GsmsGrade(models.Model):
    _name = 'gsms.grade'
    _description = 'Grade'
    _order = 'term_id, subject_id, student_id'
    _rec_name = 'name'

    name = fields.Char(compute='_compute_name', store=False)
    student_id = fields.Many2one(
        'gsms.student', string='Student', required=True, ondelete='cascade',
    )
    class_id = fields.Many2one(
        'gsms.class', string='Class', required=True, ondelete='cascade',
    )
    subject_id = fields.Many2one(
        'gsms.subject', string='Subject', required=True, ondelete='cascade',
    )
    term_id = fields.Many2one(
        'gsms.term', string='Term', required=True, ondelete='cascade',
    )
    score = fields.Float(string='Score', required=True)
    academic_year_id = fields.Many2one(
        related='term_id.academic_year_id', store=True, readonly=True,
    )
    company_id = fields.Many2one(
        related='class_id.company_id', store=True, readonly=True,
    )
    active = fields.Boolean(default=True)

    _student_subject_term_uniq = models.Constraint(
        'unique(student_id, class_id, subject_id, term_id)',
        'This student already has a grade for this subject in this term.',
    )

    @api.depends('student_id.name', 'subject_id.name', 'term_id.name')
    def _compute_name(self):
        for grade in self:
            parts = [grade.student_id.name, grade.subject_id.name, grade.term_id.name]
            grade.name = ' - '.join(part for part in parts if part)
