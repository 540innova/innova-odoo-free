# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import math
from odoo import api, fields, models


class ProductSchemeGuillotineSpiralBalance(models.Model):
    _inherit = 'product.scheme.design'

    guillotine_movable_sashes = fields.Integer(
        string='Hojas Móviles Guillotina',
        default=1,
        help='Número de hojas deslizantes verticales (1 = inferior móvil, 2 = doble hoja móvil).',
    )
    glass_thickness_mm = fields.Float(string='Espesor Vidrio (mm)', default=4.0, copy=True)
    guillotine_sash_weight_kg = fields.Float(
        string='Peso Calculado por Hoja (kg)',
        compute='_compute_guillotine_spiral_balance',
        store=True,
        digits=(10, 2),
    )
    spiral_balance_tube_length_mm = fields.Float(
        string='Largo Tubo Compensador (mm)',
        compute='_compute_guillotine_spiral_balance',
        store=True,
    )
    spiral_balance_color_code = fields.Selection([
        ('none', 'No Aplica'),
        ('white_4_8', 'Tapa Blanca (4 – 8 kg)'),
        ('red_8_14', 'Tapa Roja (8 – 14 kg)'),
        ('blue_14_22', 'Tapa Azul (14 – 22 kg)'),
        ('black_22_32', 'Tapa Negra (22 – 32 kg)'),
        ('heavy_32_plus', 'Reforzado Doble Resorte (> 32 kg)'),
    ], string='Calibre Compensador Helicoidal', compute='_compute_guillotine_spiral_balance', store=True)
    spiral_balance_qty = fields.Integer(
        string='Cantidad Compensadores',
        compute='_compute_guillotine_spiral_balance',
        store=True,
    )
    spiral_balance_product_id = fields.Many2one(
        'product.product',
        string='Compensador Helicoidal Asignado',
    )

    @api.depends(
        'opening_type', 'width_std', 'height_std', 'leaf_count',
        'guillotine_movable_sashes',
        'line_ids', 'line_ids.product_id', 'line_ids.multiplier', 'glass_thickness_mm',
    )
    def _compute_guillotine_spiral_balance(self):
        for rec in self:
            if rec.opening_type != 'guillotina':
                rec.guillotine_sash_weight_kg = 0.0
                rec.spiral_balance_tube_length_mm = 0.0
                rec.spiral_balance_color_code = 'none'
                rec.spiral_balance_qty = 0
                continue

            w_m = max(0.3, float(rec.width_std or 1000.0) / 1000.0)
            total_h_m = max(0.4, float(rec.height_std or 1400.0) / 1000.0)
            panels = max(2, int(rec.leaf_count or 2))
            sash_h_m = total_h_m / panels
            sash_w_m = max(0.25, w_m - 0.08)

            glass_thick_mm = float(getattr(rec, 'glass_thickness_mm') or 6.0)
            glass_area_m2 = sash_w_m * max(0.2, sash_h_m - 0.08)
            glass_weight_kg = glass_area_m2 * glass_thick_mm * 2.5

            # Linear weight from sash profiles (average 1.15 kg/m if not explicitly weighed)
            sash_perim_m = 2.0 * (sash_w_m + sash_h_m)
            avg_kg_m = 1.15
            prof_lines = rec.line_ids.filtered(lambda l: l.component_type == 'perfil' and l.product_id.weight > 0)
            if prof_lines:
                avg_kg_m = sum(l.product_id.weight for l in prof_lines) / len(prof_lines)
            profile_weight_kg = sash_perim_m * avg_kg_m

            total_sash_kg = round(glass_weight_kg + profile_weight_kg + 0.80, 2)
            rec.guillotine_sash_weight_kg = total_sash_kg
            rec.spiral_balance_tube_length_mm = round(sash_h_m * 1000.0 + 50.0, 0)

            if total_sash_kg <= 8.0:
                rec.spiral_balance_color_code = 'white_4_8'
            elif total_sash_kg <= 14.0:
                rec.spiral_balance_color_code = 'red_8_14'
            elif total_sash_kg <= 22.0:
                rec.spiral_balance_color_code = 'blue_14_22'
            elif total_sash_kg <= 32.0:
                rec.spiral_balance_color_code = 'black_22_32'
            else:
                rec.spiral_balance_color_code = 'heavy_32_plus'

            mov_sashes = max(1, min(panels, int(rec.guillotine_movable_sashes or 1)))
            rec.spiral_balance_qty = mov_sashes * 2

    def _apply_guillotine_spiral_balances(self):
        color_labels = {
            'white_4_8': ('540-BAL-WHITE', 'Compensador Helicoidal Guillotina Tapa Blanca (4-8 kg)', 34.0, 19.0),
            'red_8_14': ('540-BAL-RED', 'Compensador Helicoidal Guillotina Tapa Roja (8-14 kg)', 38.0, 22.0),
            'blue_14_22': ('540-BAL-BLUE', 'Compensador Helicoidal Guillotina Tapa Azul (14-22 kg)', 44.0, 26.0),
            'black_22_32': ('540-BAL-BLACK', 'Compensador Helicoidal Guillotina Tapa Negra (22-32 kg)', 52.0, 31.0),
            'heavy_32_plus': ('540-BAL-HEAVY', 'Compensador Helicoidal Guillotina Reforzado (>32 kg)', 68.0, 41.0),
        }
        for rec in self:
            stale = rec.line_ids.filtered(lambda l: l.niche_origin_tag == 'guillotine_balance')
            if stale:
                stale.unlink()

            if rec.opening_type != 'guillotina' or rec.spiral_balance_qty <= 0:
                continue

            code_key = rec.spiral_balance_color_code
            if code_key not in color_labels:
                continue

            prod = rec.spiral_balance_product_id
            if not prod:
                sku, pname, lp, sp = color_labels[code_key]
                prod = rec._get_or_create_niche_product(sku, pname, list_price=lp, standard_price=sp, weight=0.45)
                rec.spiral_balance_product_id = prod

            rec.write({
                'line_ids': [(0, 0, {
                    'product_id': prod.id,
                    'component_type': 'herraje',
                    'formula': '1',
                    'multiplier': rec.spiral_balance_qty,
                    'niche_origin_tag': 'guillotine_balance',
                })],
            })
