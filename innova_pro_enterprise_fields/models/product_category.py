# -*- coding: utf-8 -*-
from odoo import models, fields


class ProductCategory(models.Model):
    _inherit = 'product.category'

    custom_category_code = fields.Char(
        string='Código de Categoría Único', copy=False, index=True,
        help="Código alfanumérico único para clasificación contable e industrial (ej. CAT-ALU-PER).")

    _sql_constraints = [
        ('custom_category_code_uniq', 'unique(custom_category_code)',
         'El Código de Categoría debe ser único. Ya existe una categoría con este código.')
    ]
