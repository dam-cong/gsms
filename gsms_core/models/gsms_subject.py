from odoo import fields, models


class GsmsSubject(models.Model):
    _name = 'gsms.subject'
    _description = 'Subject'
    _order = 'level_id, name'

    name = fields.Char(required=True)
    level_id = fields.Many2one('gsms.level', string='Level', required=True)
    company_id = fields.Many2one(
        related='level_id.company_id', store=True, readonly=True,
    )
    active = fields.Boolean(default=True)

    _name_level_uniq = models.Constraint(
        'unique(name, level_id)',
        'This subject already exists for this level.',
    )
