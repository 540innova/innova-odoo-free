# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged
from odoo.addons.innova_pro_enterprise.models.product_scheme import _innova_eval_math


@tagged('post_install', '-at_install')
class TestInnovaStructuralWind(TransactionCase):

    def setUp(self):
        super().setUp()
        self.serie = self.env['product.serie'].create({
            'name': 'Serie L25 Estructural Test',
            'code': 'L25',
        })
        self.weak_mullion = self.env['product.product'].create({
            'name': 'Parante Estándar L25 (Ix=18.5)',
            'type': 'product',
            'is_structural_profile': True,
            'structural_serie_id': self.serie.id,
            'moment_of_inertia_ix_cm4': 18.5,
            'moment_of_inertia_iy_cm4': 6.8,
        })
        self.strong_mullion = self.env['product.product'].create({
            'name': 'Montante Reforzado L25 (Ix=145.0)',
            'type': 'product',
            'is_structural_profile': True,
            'structural_serie_id': self.serie.id,
            'moment_of_inertia_ix_cm4': 145.0,
            'moment_of_inertia_iy_cm4': 38.0,
        })

    def test_01_wind_pressure_increases_with_height_and_exposure(self):
        scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana Altura Viento Test',
            'serie_id': self.serie.id,
            'wind_calc_mode': 'by_height',
            'building_height_m': 3.0,
            'basic_wind_speed_kmh': 110.0,
            'terrain_exposure': 'urban',
        })
        q_low = scheme.wind_pressure_pa

        scheme.write({
            'building_height_m': 45.0,
            'terrain_exposure': 'open_coastal',
        })
        q_high = scheme.wind_pressure_pa
        self.assertGreater(q_high, q_low * 1.5)
        self.assertAlmostEqual(scheme.wind_pressure_kgm2, q_high / 9.80665, places=1)

    def test_02_red_traffic_light_on_insufficient_ix_and_green_on_reinforced(self):
        scheme = self.env['product.scheme.design'].create({
            'name': 'Mampara Alta Luz Viento Test',
            'serie_id': self.serie.id,
            'material_type': 'aluminio',
            'width_std': 2400.0,
            'height_std': 2600.0,
            'leaf_count': 2,
            'wind_calc_mode': 'by_height',
            'building_height_m': 35.0,
            'basic_wind_speed_kmh': 120.0,
            'terrain_exposure': 'open_coastal',
            'deflection_limit_ratio': '300',
            'structural_profile_id': self.weak_mullion.id,
        })
        self.assertGreater(scheme.required_ix_cm4, 50.0)
        self.assertEqual(scheme.structural_status, 'fail')
        self.assertGreater(scheme.actual_deflection_mm, scheme.max_allowable_deflection_mm)

        # Auto-suggest reinforced profile -> must switch to green ('ok')
        scheme.action_suggest_structural_profile()
        self.assertEqual(scheme.structural_profile_id, self.strong_mullion)
        self.assertEqual(scheme.structural_status, 'ok')
        self.assertLessEqual(scheme.actual_deflection_mm, scheme.max_allowable_deflection_mm)

    def test_03_sale_order_line_structural_propagation_and_ast_formula(self):
        partner = self.env['res.partner'].create({'name': 'Torre Estructural Test'})
        win_prod = self.env['product.product'].create({'name': 'Ventana Estructural', 'type': 'product'})
        scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana Cotización Viento',
            'serie_id': self.serie.id,
            'width_std': 2000.0,
            'height_std': 2400.0,
            'leaf_count': 2,
            'structural_profile_id': self.weak_mullion.id,
        })
        so = self.env['sale.order'].create({
            'partner_id': partner.id,
            'default_building_height_m': 40.0,
            'default_wind_speed_kmh': 120.0,
            'default_terrain_exposure': 'open_coastal',
            'default_deflection_limit_ratio': '300',
        })
        sol = self.env['sale.order.line'].create({
            'order_id': so.id,
            'product_id': win_prod.id,
            'innova_scheme_id': scheme.id,
            'innova_width': 2000.0,
            'innova_height': 2400.0,
        })
        so.action_apply_wind_to_all_lines()
        self.assertEqual(sol.structural_status, 'fail')
        self.assertEqual(so.structural_fail_count, 1)

        # Verify structural helper inside _innova_eval_math AST
        ireq_ast = _innova_eval_math('innova_ireq(1000, 2500, 1200, 700000, 300)')
        self.assertGreater(ireq_ast, 50.0)
