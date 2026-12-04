# -*- coding: utf-8 -*-
from odoo import api, fields, models


class InnovaExpressPreset(models.Model):
    _name = 'innova.express.preset'
    _description = 'Preset de Obra Express (1 Clic)'
    _order = 'sequence, id'

    name = fields.Char(string='Nombre del Preset', required=True)
    code = fields.Char(string='Código', required=True)
    sequence = fields.Integer(string='Orden', default=10)
    active = fields.Boolean(default=True)
    icon = fields.Char(string='Icono FontAwesome', default='fa-home')
    description = fields.Char(string='Descripción Breve')
    default_opening_type = fields.Selection(
        selection=[
            ('corrediza', 'Corrediza'),
            ('batiente', 'Batiente'),
            ('proyectante', 'Proyectante'),
            ('fijo', 'Paño Fijo'),
        ],
        string='Apertura Base',
        default='corrediza',
        required=True,
    )
    default_width_mm = fields.Integer(string='Ancho Base (mm)', default=1500)
    default_height_mm = fields.Integer(string='Alto Base (mm)', default=1200)
    default_leaf_count = fields.Integer(string='Hojas Base', default=2)

    @api.model
    def get_active_presets(self):
        presets = self.search([('active', '=', True)], order='sequence asc, id asc')
        return [
            {
                'id': p.id,
                'name': p.name,
                'code': p.code,
                'icon': p.icon or 'fa-bolt',
                'description': p.description or '',
                'opening_type': p.default_opening_type,
                'width_mm': p.default_width_mm,
                'height_mm': p.default_height_mm,
                'leaf_count': p.default_leaf_count,
            }
            for p in presets
        ]
