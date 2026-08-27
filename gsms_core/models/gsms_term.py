from odoo import fields, models


class GsmsTerm(models.Model):
    _name = 'gsms.term'
    _description = 'Term'
    _order = 'academic_year_id, sequence'

    name = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    academic_year_id = fields.Many2one(
        'gsms.academic.year', string='Academic Year',
        required=True, ondelete='cascade',
    )
    company_id = fields.Many2one(
        related='academic_year_id.company_id', store=True, readonly=True,
    )
    date_start = fields.Date()
    date_end = fields.Date()
    active = fields.Boolean(default=True)
