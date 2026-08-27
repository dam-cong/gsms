from odoo import fields, models


class GsmsLevel(models.Model):
    _name = 'gsms.level'
    _description = 'Level'
    _order = 'sequence, id'

    name = fields.Char(required=True)
    code = fields.Char(string='Level Code', required=True)
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one(
        'res.company',
        string='School',
        default=lambda self: self.env.company,
        help="Leave empty to share this level across every school (default"
             " template); set a school to let it define its own levels.",
    )
    active = fields.Boolean(default=True)

    _name_company_uniq = models.Constraint(
        'unique(name, company_id)',
        'This level name already exists for this school.',
    )
    _code_company_uniq = models.Constraint(
        'unique(code, company_id)',
        'This level code already exists for this school.',
    )
