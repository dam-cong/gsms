from odoo import _, api, fields, models

TERM_NAMES = ['Học kỳ 1', 'Học kỳ 2']


class GsmsAcademicYear(models.Model):
    _name = 'gsms.academic.year'
    _inherit = ['mail.thread']
    _description = 'Academic Year'
    _order = 'date_start desc'

    name = fields.Char(required=True, help="E.g. 2026-2027", tracking=True)
    company_id = fields.Many2one(
        'res.company',
        string='School',
        required=True,
        default=lambda self: self.env.company,
        tracking=True,
    )
    date_start = fields.Date(required=True, tracking=True)
    date_end = fields.Date(required=True, tracking=True)
    is_current = fields.Boolean(string='Current Year', default=False, tracking=True)
    term_ids = fields.One2many('gsms.term', 'academic_year_id', string='Terms')
    class_ids = fields.One2many(
        'gsms.class', 'academic_year_id', string='Classes',
    )
    class_count = fields.Integer(
        string='Class Count', compute='_compute_class_count',
    )
    active = fields.Boolean(default=True)

    _name_company_uniq = models.Constraint(
        'unique(name, company_id)',
        'This academic year already exists for this school.',
    )

    @api.model_create_multi
    def create(self, vals_list):
        years = super().create(vals_list)
        for year in years:
            if not year.term_ids:
                year.term_ids = [
                    (0, 0, {'name': name, 'sequence': index})
                    for index, name in enumerate(TERM_NAMES)
                ]
            if year.is_current:
                year._uncheck_other_current_years()
        return years

    def write(self, vals):
        res = super().write(vals)
        if vals.get('is_current'):
            for year in self:
                year._uncheck_other_current_years()
        return res

    def _uncheck_other_current_years(self):
        self.ensure_one()
        other_years = self.search([
            ('company_id', '=', self.company_id.id),
            ('id', '!=', self.id),
            ('is_current', '=', True),
        ])
        other_years.write({'is_current': False})

    @api.depends('class_ids')
    def _compute_class_count(self):
        for year in self:
            year.class_count = len(year.class_ids)

    def action_view_classes(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Classes'),
            'res_model': 'gsms.class',
            'view_mode': 'list,form',
            'domain': [('academic_year_id', '=', self.id)],
            'context': {'default_academic_year_id': self.id},
        }
