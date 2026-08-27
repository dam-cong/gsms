# -*- coding: utf-8 -*-
from odoo import api, fields, models


class GsmsStudentSacrament(models.Model):
    _name = 'gsms.student.sacrament'
    _description = 'Student Sacrament'
    _order = 'student_id, sacrament_type'
    _rec_name = 'name'

    name = fields.Char(compute='_compute_name', store=False)
    student_id = fields.Many2one(
        'gsms.student', string='Student', required=True, ondelete='cascade',
    )
    company_id = fields.Many2one(
        related='student_id.company_id', store=True, readonly=True,
    )
    sacrament_type = fields.Selection(
        [
            ('baptism', 'Baptism'),
            ('communion', 'First Communion'),
            ('confirmation', 'Confirmation'),
        ],
        required=True,
    )
    state = fields.Selection(
        [
            ('done', 'Done'),
            ('not_done', 'Not Done'),
            ('unknown', 'Unknown'),
        ],
        required=True, default='unknown',
    )
    date = fields.Date()
    parish = fields.Char(string='Parish')
    diocese = fields.Char(string='Diocese')
    active = fields.Boolean(default=True)

    _student_sacrament_uniq = models.Constraint(
        'unique(student_id, sacrament_type)',
        'This student already has a record for this sacrament type.',
    )

    @api.depends('student_id.name', 'sacrament_type')
    def _compute_name(self):
        labels = dict(self._fields['sacrament_type'].selection)
        for sacrament in self:
            parts = [sacrament.student_id.name, labels.get(sacrament.sacrament_type)]
            sacrament.name = ' - '.join(part for part in parts if part)
