# -*- coding: utf-8 -*-
from odoo import models, fields


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    innova_brand_id = fields.Many2one(
        related='product_id.product_tmpl_id.innova_brand_id',
        string='Marca', readonly=True)
