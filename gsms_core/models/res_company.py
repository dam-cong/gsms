# -*- coding: utf-8 -*-

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ResCompany(models.Model):
    _inherit = 'res.company'

    code = fields.Char(string='Company Code', required=True)

    gsms_rank_excellent_min = fields.Float(
        string='Excellent Rank Threshold', default=8.0,
        help='Minimum average score for Excellent rank.',
    )
    gsms_rank_good_min = fields.Float(
        string='Good Rank Threshold', default=6.5,
        help='Minimum average score for Good rank.',
    )
    gsms_rank_average_min = fields.Float(
        string='Average Rank Threshold', default=5.0,
        help='Minimum average score for Average rank. Below this is Weak.',
    )

    _code_unique = models.Constraint(
        'unique(code)',
        'The company code must be unique.',
    )

    @api.constrains('gsms_rank_excellent_min', 'gsms_rank_good_min', 'gsms_rank_average_min')
    def _check_rank_thresholds(self):
        for company in self:
            if not (company.gsms_rank_excellent_min > company.gsms_rank_good_min
                    > company.gsms_rank_average_min > 0):
                raise ValidationError(_(
                    "Rank thresholds must be in descending order: "
                    "Excellent (%(excellent).1f) > Good (%(good).1f) > Average (%(average).1f) > 0.",
                    excellent=company.gsms_rank_excellent_min,
                    good=company.gsms_rank_good_min,
                    average=company.gsms_rank_average_min,
                ))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('code'):
                vals['code'] = vals['code'].strip().upper()
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('code'):
            vals['code'] = vals['code'].strip().upper()
        return super().write(vals)
