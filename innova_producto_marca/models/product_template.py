# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)

from odoo import models, fields


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    innova_brand_id = fields.Many2one(
        'innova.product.brand', string='Marca Comercial',
        index=True, tracking=True,
        help='Marca o fabricante del producto para clasificación, filtros y reportes.')


class ProductProduct(models.Model):
    _inherit = 'product.product'

    innova_brand_id = fields.Many2one(
        related='product_tmpl_id.innova_brand_id',
        string='Marca Comercial', readonly=True)
