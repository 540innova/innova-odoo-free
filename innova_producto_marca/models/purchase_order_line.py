# -*- coding: utf-8 -*-
from odoo import models, fields


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    innova_brand_id = fields.Many2one(
        related='product_id.product_tmpl_id.innova_brand_id',
        string='Marca', readonly=True)
