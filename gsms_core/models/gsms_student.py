from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

SACRAMENT_TYPES = ['baptism', 'communion', 'confirmation']
TEACHER_EDITABLE_FIELDS = {
    'address', 'health_note', 'special_circumstance_note', 'guardian_ids',
}
MANAGEMENT_GROUPS = (
    'gsms_core.group_super_admin', 'gsms_core.group_school_admin',
    'gsms_core.group_cha_xu', 'gsms_core.group_truong_xu_doan',
)


class GsmsStudent(models.Model):
    _name = 'gsms.student'
    _inherit = ['mail.thread']
    _description = 'Student'

    name = fields.Char(string='Student Name', required=True, tracking=True)
    company_id = fields.Many2one(
        'res.company',
        string='School',
        required=True,
        default=lambda self: self.env.company,
        tracking=True,
    )
    state = fields.Selection(
        [
            ('new', 'New'),
            ('active', 'Active'),
            ('graduated', 'Graduated'),
            ('dropped', 'Dropped Out'),
            ('transferred_out', 'Transferred Out'),
        ],
        default='new', required=True, tracking=True,
    )
    mshs = fields.Char(
        string='Student ID No.', readonly=True, copy=False, tracking=True,
    )
    date_of_birth = fields.Date(string='Date of Birth', tracking=True)
    gender = fields.Selection(
        [('male', 'Male'), ('female', 'Female'), ('other', 'Other')],
    )
    place_of_birth = fields.Char(string='Place of Birth')
    identity_number = fields.Char(
        string='Birth Certificate / ID No.', tracking=True,
    )
    address = fields.Text(string='Address')
    health_note = fields.Text(string='Health Notes', tracking=True)
    special_circumstance_note = fields.Text(
        string='Special Circumstances', tracking=True,
    )
    origin_parish = fields.Char(string='Parish of Origin')
    origin_sub_parish = fields.Char(string='Sub-parish of Origin')
    origin_diocese = fields.Char(string='Diocese of Origin')
    origin_address = fields.Char(string='Address of Origin')
    referring_priest_name = fields.Char(string='Referring Priest')
    referring_priest_phone = fields.Char(string='Referring Priest Phone')
    active = fields.Boolean(default=True)

    sacrament_ids = fields.One2many(
        'gsms.student.sacrament', 'student_id', string='Sacraments',
    )
    guardian_ids = fields.Many2many(
        'res.partner', string='Guardians',
    )
    enrollment_ids = fields.One2many(
        'gsms.enrollment', 'student_id', string='Enrollments',
    )
    enrollment_count = fields.Integer(
        string='Enrollment Count', compute='_compute_enrollment_count',
    )
    guardian_count = fields.Integer(
        string='Guardian Count', compute='_compute_guardian_count',
    )
    attendance_count = fields.Integer(
        string='Attendance Count', compute='_compute_attendance_count',
    )

    @api.depends('enrollment_ids')
    def _compute_enrollment_count(self):
        for student in self:
            student.enrollment_count = len(student.enrollment_ids)

    @api.depends('guardian_ids')
    def _compute_guardian_count(self):
        for student in self:
            student.guardian_count = len(student.guardian_ids)

    def _compute_attendance_count(self):
        counts = {
            student.id: count
            for student, count in self.env['gsms.attendance']._read_group(
                [('student_id', 'in', self.ids)], ['student_id'], ['__count'],
            )
        }
        for student in self:
            student.attendance_count = counts.get(student.id, 0)

    def action_view_attendance(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Attendance History'),
            'res_model': 'gsms.attendance',
            'view_mode': 'list,form',
            'domain': [('student_id', '=', self.id)],
        }

    def _is_teacher_only_user(self):
        user = self.env.user
        if not user.has_group('gsms_core.group_teacher'):
            return False
        return not any(user.has_group(group) for group in MANAGEMENT_GROUPS)

    def write(self, vals):
        if self._is_teacher_only_user():
            extra_fields = set(vals) - TEACHER_EDITABLE_FIELDS
            if extra_fields:
                raise AccessError(_(
                    'Teachers can only update address, health notes, special '
                    'circumstances and guardian links on a student profile.'
                ))
        return super().write(vals)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('mshs'):
                company_id = vals.get('company_id') or self.env.company.id
                company = self.env['res.company'].browse(company_id)
                if not company.code:
                    raise UserError(_(
                        'Company Code is not set for "%s". Please set it before '
                        'creating students.'
                    ) % company.name)
                year = self.env['gsms.academic.year'].with_company(
                    company_id,
                ).search([
                    ('company_id', '=', company_id),
                    ('is_current', '=', True),
                ], limit=1)
                if not year:
                    raise UserError(_(
                        'No current academic year is set for "%s". Please set '
                        'the current academic year before creating students.'
                    ) % company.name)
                number = self._get_mshs_sequence(company, year).next_by_id()
                vals['mshs'] = '%s%s%s' % (company.code, year.date_start.year, number)
        students = super().create(vals_list)
        for student in students:
            if not student.sacrament_ids:
                student.sacrament_ids = [
                    (0, 0, {'sacrament_type': sacrament_type})
                    for sacrament_type in SACRAMENT_TYPES
                ]
        return students

    def _get_mshs_sequence(self, company, year):
        code = 'gsms.student.%s' % year.date_start.year
        sequence = self.env['ir.sequence'].sudo().search([
            ('code', '=', code),
            ('company_id', '=', company.id),
        ], limit=1)
        if not sequence:
            sequence = self.env['ir.sequence'].sudo().create({
                'name': '%s - Students %s' % (company.name, year.name),
                'code': code,
                'padding': 4,
                'number_increment': 1,
                'number_next': 1,
                'company_id': company.id,
                'implementation': 'no_gap',
            })
        return sequence

    def action_view_enrollments(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Enrollments'),
            'res_model': 'gsms.enrollment',
            'view_mode': 'list,form',
            'domain': [('student_id', '=', self.id)],
            'context': {'default_student_id': self.id},
        }

    def action_view_guardians(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Guardians'),
            'res_model': 'res.partner',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.guardian_ids.ids)],
        }
