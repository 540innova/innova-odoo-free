# -*- coding: utf-8 -*-
from odoo import models, fields


class StockMove(models.Model):
    _inherit = 'stock.move'

    innova_brand_id = fields.Many2one(
        related='product_id.product_tmpl_id.innova_brand_id',
        string='Marca', readonly=True)
