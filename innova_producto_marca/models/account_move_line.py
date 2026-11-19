# -*- coding: utf-8 -*-
from odoo import models, fields, api


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    innova_brand_id = fields.Many2one(
        'innova.product.brand', string='Marca',
        compute='_compute_innova_brand', store=True, index=True,
        help='Marca del producto al momento de facturar, para reportes.')

    @api.depends('product_id')
    def _compute_innova_brand(self):
        for line in self:
            line.innova_brand_id = (
                line.product_id.product_tmpl_id.innova_brand_id
                if line.product_id else False)
