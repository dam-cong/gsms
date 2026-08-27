from odoo import _, api, fields, models
from odoo.exceptions import UserError


class GsmsClass(models.Model):
    _name = 'gsms.class'
    _inherit = ['mail.thread']
    _description = 'Class'
    _order = 'academic_year_id desc, level_id, name'

    name = fields.Char(required=True, tracking=True)
    ms_lop = fields.Char(
        string='Class Code', readonly=True, copy=False, tracking=True,
        help='Auto-generated: <Company Code>.<Level Code>.<Year>.<Seq> '
             '(e.g. GX01.KT.26.01).',
    )
    company_id = fields.Many2one(
        'res.company',
        string='School',
        required=True,
        default=lambda self: self.env.company,
        tracking=True,
    )
    level_id = fields.Many2one(
        'gsms.level', string='Level', required=True, tracking=True,
    )
    academic_year_id = fields.Many2one(
        'gsms.academic.year', string='Academic Year', required=True, tracking=True,
    )
    class_teacher_ids = fields.One2many(
        'gsms.class.teacher', 'class_id', string='Teachers',
    )
    enrollment_ids = fields.One2many(
        'gsms.enrollment', 'class_id', string='Enrollments',
    )
    session_ids = fields.One2many(
        'gsms.session', 'class_id', string='Sessions',
    )
    student_count = fields.Integer(
        string='Student Count', compute='_compute_student_count',
    )
    teacher_count = fields.Integer(
        string='Teacher Count', compute='_compute_teacher_count',
    )
    session_count = fields.Integer(
        string='Session Count', compute='_compute_session_count',
    )
    grade_count = fields.Integer(
        string='Grade Count', compute='_compute_grade_count',
    )
    conduct_count = fields.Integer(
        string='Conduct Count', compute='_compute_conduct_count',
    )
    report_card_count = fields.Integer(
        string='Report Card Count', compute='_compute_report_card_count',
    )
    active = fields.Boolean(default=True)

    _name_academic_year_uniq = models.Constraint(
        'unique(name, academic_year_id)',
        'This class name already exists for this academic year.',
    )

    @api.model_create_multi
    def create(self, vals_list):
        classes = super().create(vals_list)
        for klass in classes:
            if not klass.ms_lop:
                klass.ms_lop = klass._generate_class_code()
        return classes

    def _generate_class_code(self):
        company = self.company_id
        level = self.level_id
        if not company.code:
            raise UserError(_(
                'Company Code is not set for "%s". Please set it before '
                'creating classes.'
            ) % company.name)
        if not level.code:
            raise UserError(_(
                'Level Code is not set for "%s". Please set it before '
                'creating classes.'
            ) % level.name)
        year = self.academic_year_id
        yy = year.date_start.year % 100
        number = self._get_class_code_sequence(company, level, year).next_by_id()
        return '%s.%s.%02d.%s' % (company.code, level.code, yy, number)

    def _get_class_code_sequence(self, company, level, year):
        code = 'gsms.class.%s.%s' % (level.id, year.date_start.year)
        sequence = self.env['ir.sequence'].sudo().search([
            ('code', '=', code),
            ('company_id', '=', company.id),
        ], limit=1)
        if not sequence:
            sequence = self.env['ir.sequence'].sudo().create({
                'name': '%s - Classes %s %s' % (
                    company.name, level.name, year.name,
                ),
                'code': code,
                'padding': 2,
                'number_increment': 1,
                'number_next': 1,
                'company_id': company.id,
                'implementation': 'no_gap',
            })
        return sequence

    @api.depends('enrollment_ids')
    def _compute_student_count(self):
        for klass in self:
            klass.student_count = len(klass.enrollment_ids)

    @api.depends('class_teacher_ids')
    def _compute_teacher_count(self):
        for klass in self:
            klass.teacher_count = len(klass.class_teacher_ids)

    @api.depends('session_ids')
    def _compute_session_count(self):
        for klass in self:
            klass.session_count = len(klass.session_ids)

    def _compute_grade_count(self):
        counts = {
            klass.id: count
            for klass, count in self.env['gsms.grade']._read_group(
                [('class_id', 'in', self.ids)], ['class_id'], ['__count'],
            )
        }
        for klass in self:
            klass.grade_count = counts.get(klass.id, 0)

    def _compute_conduct_count(self):
        counts = {
            klass.id: count
            for klass, count in self.env['gsms.conduct']._read_group(
                [('class_id', 'in', self.ids)], ['class_id'], ['__count'],
            )
        }
        for klass in self:
            klass.conduct_count = counts.get(klass.id, 0)

    def _compute_report_card_count(self):
        counts = {
            klass.id: count
            for klass, count in self.env['gsms.report.card']._read_group(
                [('class_id', 'in', self.ids)], ['class_id'], ['__count'],
            )
        }
        for klass in self:
            klass.report_card_count = counts.get(klass.id, 0)

    def action_view_sessions(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Sessions'),
            'res_model': 'gsms.session',
            'view_mode': 'list,form',
            'domain': [('class_id', '=', self.id)],
            'context': {'default_class_id': self.id},
        }

    def action_view_students(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Students'),
            'res_model': 'gsms.student',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.enrollment_ids.student_id.ids)],
        }

    def action_view_teachers(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Teachers'),
            'res_model': 'gsms.teacher',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.class_teacher_ids.teacher_id.ids)],
        }

    def action_view_grades(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Grades'),
            'res_model': 'gsms.grade',
            'view_mode': 'list,form',
            'domain': [('class_id', '=', self.id)],
            'context': {'default_class_id': self.id},
        }

    def action_view_conduct(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Conduct'),
            'res_model': 'gsms.conduct',
            'view_mode': 'list,form',
            'domain': [('class_id', '=', self.id)],
            'context': {'default_class_id': self.id},
        }

    def action_view_report_cards(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Report Cards'),
            'res_model': 'gsms.report.card',
            'view_mode': 'list,form',
            'domain': [('class_id', '=', self.id)],
            'context': {'default_class_id': self.id},
        }
