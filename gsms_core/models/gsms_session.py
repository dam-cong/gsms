# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError

WEEKDAYS = [
    ('mon', 'Monday'),
    ('tue', 'Tuesday'),
    ('wed', 'Wednesday'),
    ('thu', 'Thursday'),
    ('fri', 'Friday'),
    ('sat', 'Saturday'),
    ('sun', 'Sunday'),
]
WEEKDAY_PYTHON_INDEX = {code: index for index, (code, _label) in enumerate(WEEKDAYS)}
WEEKDAY_CODE_BY_INDEX = {index: code for code, index in WEEKDAY_PYTHON_INDEX.items()}


class GsmsSession(models.Model):
    _name = 'gsms.session'
    _inherit = ['mail.thread']
    _description = 'Weekly Session Schedule'
    _order = 'class_id, weekday'
    _rec_name = 'name'

    name = fields.Char(
        string='Session Name', compute='_compute_name', store=False,
    )
    class_id = fields.Many2one(
        'gsms.class', string='Class', required=True, ondelete='cascade', tracking=True,
    )
    subject_id = fields.Many2one('gsms.subject', string='Subject', tracking=True)
    teacher_id = fields.Many2one('gsms.teacher', string='Teacher', tracking=True)
    weekday = fields.Selection(WEEKDAYS, string='Weekday', required=True, tracking=True)
    time_start = fields.Float(string='Start Time')
    time_end = fields.Float(string='End Time')
    term_id = fields.Many2one(
        'gsms.term', string='Term', required=True, ondelete='cascade', tracking=True,
    )
    date_start = fields.Date(string='Effective Start Date', tracking=True)
    company_id = fields.Many2one(
        related='class_id.company_id', store=True, readonly=True,
    )
    session_instance_ids = fields.One2many(
        'gsms.session.instance', 'session_id', string='Session Instances',
    )
    instance_count = fields.Integer(
        string='Instance Count', compute='_compute_instance_count',
    )
    active = fields.Boolean(default=True)

    @api.depends('session_instance_ids')
    def _compute_instance_count(self):
        for session in self:
            session.instance_count = len(session.session_instance_ids)

    @api.depends('class_id.name', 'weekday', 'time_start', 'time_end')
    def _compute_name(self):
        weekday_labels = dict(WEEKDAYS)
        for session in self:
            parts = [session.class_id.name, weekday_labels.get(session.weekday)]
            time_parts = [
                part for part in (
                    self._format_hour(session.time_start),
                    self._format_hour(session.time_end),
                ) if part
            ]
            if time_parts:
                parts.append(' - '.join(time_parts))
            session.name = ' - '.join(part for part in parts if part)

    @staticmethod
    def _format_hour(value):
        if not value:
            return ''
        minutes = round(float(value) * 60)
        return '%02d:%02d' % divmod(int(minutes), 60)

    def action_generate_instances(self):
        Instance = self.env['gsms.session.instance']
        Attendance = self.env['gsms.attendance']
        for session in self:
            if not session.date_start:
                raise UserError(_(
                    "Session for class %s must have an effective start date before generating instances."
                ) % session.class_id.name)
            if not session.term_id.date_start or not session.term_id.date_end:
                raise UserError(_(
                    "Term %s must have a start and end date before generating instances."
                ) % session.term_id.name)
            date_start = max(session.date_start, session.term_id.date_start)
            date_end = session.term_id.date_end
            if date_start > date_end:
                continue
            existing_dates = set(session.session_instance_ids.mapped('date'))
            target_weekday = WEEKDAY_PYTHON_INDEX[session.weekday]
            student_ids = self.env['gsms.enrollment'].search([
                ('class_id', '=', session.class_id.id),
            ]).student_id.ids
            current = date_start
            while current <= date_end:
                if current.weekday() == target_weekday and current not in existing_dates:
                    instance = Instance.create({
                        'session_id': session.id,
                        'date': current,
                        'time_start': session.time_start,
                        'time_end': session.time_end,
                    })
                    Attendance.create([
                        {'session_instance_id': instance.id, 'student_id': student_id}
                        for student_id in student_ids
                    ])
                current += timedelta(days=1)

    def action_view_instances(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Session Instances'),
            'res_model': 'gsms.session.instance',
            'view_mode': 'list,form',
            'domain': [('session_id', '=', self.id)],
            'context': {'default_session_id': self.id},
        }
