# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import fields, models


class InnovaLicensePlan(models.Model):
    _name = 'innova.license.plan'
    _description = 'Plan / Paquete de Licenciamiento'
    _order = 'sequence, name'

    sequence = fields.Integer(default=10)
    name = fields.Char(string='Nombre del Plan', required=True)
    code = fields.Char(string='Código', required=True, index=True)
    module_ids = fields.Many2many(
        'innova.license.catalog',
        'innova_license_plan_catalog_rel',
        'plan_id',
        'catalog_id',
        string='Módulos Incluidos',
    )
    default_max_users = fields.Integer(string='Usuarios por Defecto', default=10, required=True)
    default_max_companies = fields.Integer(string='Compañías por Defecto', default=1, required=True)
    default_grace_days = fields.Integer(string='Días de Gracia', default=7, required=True)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'El código del plan debe ser único.'),
    ]
