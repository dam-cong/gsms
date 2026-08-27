# -*- coding: utf-8 -*-
from odoo import api, fields, models


class GsmsAttendance(models.Model):
    _name = 'gsms.attendance'
    _description = 'Attendance'
    _order = 'session_instance_id desc, student_id'
    _rec_name = 'name'

    name = fields.Char(compute='_compute_name', store=False)
    session_instance_id = fields.Many2one(
        'gsms.session.instance', string='Session Instance',
        required=True, ondelete='cascade',
    )
    student_id = fields.Many2one(
        'gsms.student', string='Student', required=True, ondelete='cascade',
    )
    state = fields.Selection(
        [
            ('present', 'Present'),
            ('absent', 'Absent'),
            ('excused', 'Excused'),
            ('late', 'Late'),
            ('early_leave', 'Early Leave'),
        ],
        default='present', required=True,
    )
    date = fields.Date(related='session_instance_id.date', store=True, readonly=True)
    class_id = fields.Many2one(
        'gsms.class', related='session_instance_id.session_id.class_id',
        store=True, readonly=True,
    )
    company_id = fields.Many2one(
        related='session_instance_id.company_id', store=True, readonly=True,
    )
    is_present = fields.Integer(
        string='Is Present', compute='_compute_is_present', store=True,
    )
    active = fields.Boolean(default=True)

    _instance_student_uniq = models.Constraint(
        'unique(session_instance_id, student_id)',
        'This student already has an attendance record for this session instance.',
    )

    @api.depends('student_id.name', 'date')
    def _compute_name(self):
        for attendance in self:
            parts = [attendance.student_id.name, str(attendance.date or '') or None]
            attendance.name = ' - '.join(part for part in parts if part)

    @api.depends('state')
    def _compute_is_present(self):
        for attendance in self:
            attendance.is_present = 1 if attendance.state == 'present' else 0
