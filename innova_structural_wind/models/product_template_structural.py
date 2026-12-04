# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models
from .structural_physics import SERIE_DEFAULT_INERTIA


class ProductSerieStructuralInherit(models.Model):
    _inherit = 'product.serie'

    default_ix_cm4 = fields.Float(
        string='Inercia Ix Base Serie (cm⁴)',
        default=18.5,
        digits=(10, 2),
        help='Momento de inercia de referencia del montante/parante estándar de esta serie.',
    )
    default_iy_cm4 = fields.Float(
        string='Inercia Iy Base Serie (cm⁴)',
        default=6.8,
        digits=(10, 2),
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            scode = (vals.get('code') or '').upper().strip()
            if scode in SERIE_DEFAULT_INERTIA:
                ix, iy, _wx = SERIE_DEFAULT_INERTIA[scode]
                vals.setdefault('default_ix_cm4', ix)
                vals.setdefault('default_iy_cm4', iy)
        return super().create(vals_list)


class ProductTemplateStructuralInherit(models.Model):
    _inherit = 'product.template'

    is_structural_profile = fields.Boolean(
        string='Es Perfil Estructural (Montante / Parante / Travesaño)',
        default=False,
        help='Habilita este perfil como elemento resistente evaluable frente a cargas de viento (Ix, Iy).',
    )
    structural_serie_id = fields.Many2one(
        'product.serie',
        string='Serie Estructural Asociada',
        help='Serie de carpintería a la que pertenece este perfil montante/parante.',
    )
    moment_of_inertia_ix_cm4 = fields.Float(
        string='Momento de Inercia Ix (cm⁴)',
        default=0.0,
        digits=(10, 2),
        help='Momento de inercia respecto al eje X (perpendicular al plano del cerramiento, resistencia al viento).',
    )
    moment_of_inertia_iy_cm4 = fields.Float(
        string='Momento de Inercia Iy (cm⁴)',
        default=0.0,
        digits=(10, 2),
        help='Momento de inercia respecto al eje Y (en el plano del cerramiento, resistencia a peso propio).',
    )
    section_modulus_wx_cm3 = fields.Float(
        string='Módulo Resistente Wx (cm³)',
        default=0.0,
        digits=(10, 2),
    )

    @api.onchange('structural_serie_id')
    def _onchange_structural_serie_id(self):
        if self.structural_serie_id:
            scode = (self.structural_serie_id.code or '').upper().strip()
            if scode in SERIE_DEFAULT_INERTIA and not self.moment_of_inertia_ix_cm4:
                ix, iy, wx = SERIE_DEFAULT_INERTIA[scode]
                self.moment_of_inertia_ix_cm4 = ix
                self.moment_of_inertia_iy_cm4 = iy
                self.section_modulus_wx_cm3 = wx

    @api.model
    def _ensure_default_series_inertia(self):
        """Idempotently populate default_ix_cm4 / default_iy_cm4 on existing product.serie records."""
        Serie = self.env['product.serie'].sudo()
        for scode, (ix, iy, _wx) in SERIE_DEFAULT_INERTIA.items():
            s_rec = Serie.search([('code', '=', scode)], limit=1)
            if s_rec and (not s_rec.default_ix_cm4 or s_rec.default_ix_cm4 == 18.5):
                s_rec.write({'default_ix_cm4': ix, 'default_iy_cm4': iy})
        return True
