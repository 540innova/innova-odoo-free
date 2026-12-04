# -*- coding: utf-8 -*-
from odoo import api, fields, models

TIER_DEFINITIONS = {
    'taller': {
        'label': 'Plan Taller',
        'badge': 'TALLER',
        'allowed_modes': ['express'],
        'allowed_roles': ['sales', 'management'],
        'features': {
            'mobile_express': True,
            'comparator_3opt': False,
            'site_measurement': False,
            'cad_3d': False,
            'nesting_2d': False,
            'structural_ix': False,
            'cnc_mes': False,
            'b2b_portal': False,
        },
        'upgrade_hint': 'Escala a Plan Fábrica para desbloquear Comparador 3 Opciones, Medición en Obra e Inventario.',
    },
    'fabrica': {
        'label': 'Plan Fábrica',
        'badge': 'FÁBRICA',
        'allowed_modes': ['express', 'standard'],
        'allowed_roles': ['sales', 'shopfloor', 'management'],
        'features': {
            'mobile_express': True,
            'comparator_3opt': True,
            'site_measurement': True,
            'cad_3d': False,
            'nesting_2d': False,
            'structural_ix': False,
            'cnc_mes': False,
            'b2b_portal': False,
        },
        'upgrade_hint': 'Escala a Plan Industrial para desbloquear Workbench 3D, Nesting 2D, Cálculo Ix, CNC y Kiosco MES.',
    },
    'industrial': {
        'label': 'Plan Industrial',
        'badge': 'INDUSTRIAL',
        'allowed_modes': ['express', 'standard', 'expert'],
        'allowed_roles': ['sales', 'engineering', 'shopfloor', 'management'],
        'features': {
            'mobile_express': True,
            'comparator_3opt': True,
            'site_measurement': True,
            'cad_3d': True,
            'nesting_2d': True,
            'structural_ix': True,
            'cnc_mes': True,
            'b2b_portal': True,
        },
        'upgrade_hint': '',
    },
}


class ResCompany(models.Model):
    _inherit = 'res.company'

    innova_commercial_tier = fields.Selection(
        selection=[
            ('taller', 'Nivel 1 — Plan Taller (Solo Express)'),
            ('fabrica', 'Nivel 2 — Plan Fábrica (Express + Estándar)'),
            ('industrial', 'Nivel 3 — Plan Industrial (Suite Completa)'),
        ],
        string='Plan Comercial INNOVA',
        default='industrial',
        required=True,
        help='Habilita o restringe funcionalidades por nivel comercial sin migraciones de base de datos.',
    )

    def get_innova_tier_config(self):
        self.ensure_one()
        tier_key = self.innova_commercial_tier or 'taller'
        cfg = dict(TIER_DEFINITIONS.get(tier_key, TIER_DEFINITIONS['taller']))
        cfg['tier'] = tier_key
        return cfg


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    innova_commercial_tier = fields.Selection(
        related='company_id.innova_commercial_tier',
        readonly=False,
        string='Plan Comercial INNOVA',
    )
