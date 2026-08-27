# -*- coding: utf-8 -*-

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    gsms_rank_excellent_min = fields.Float(
        string='Excellent Rank Threshold',
        related='company_id.gsms_rank_excellent_min',
        readonly=False,
    )
    gsms_rank_good_min = fields.Float(
        string='Good Rank Threshold',
        related='company_id.gsms_rank_good_min',
        readonly=False,
    )
    gsms_rank_average_min = fields.Float(
        string='Average Rank Threshold',
        related='company_id.gsms_rank_average_min',
        readonly=False,
    )
