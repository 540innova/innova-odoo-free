# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaOpComplementsGlazing(TransactionCase):

    def setUp(self):
        super().setUp()
        self.env['innova.glazing.bead.rule']._ensure_default_glazing_bead_rules()
        self.serie = self.env['product.serie'].create({
            'name': 'Serie L25 Complementos Test',
            'code': 'L25-COMP',
            'glazing_channel_depth_mm': 20.0,
            'compressed_gasket_thickness_mm': 3.0,
        })

    def test_01_auto_glazing_bead_and_wedge_gasket_by_glass_thickness(self):
        scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana Junquillo Auto Test',
            'serie_id': self.serie.id,
            'width_std': 1200.0,
            'height_std': 1000.0,
            'auto_glazing_beads': True,
            'bead_edge_style': 'recto',
            'effective_glass_thickness_mm': 6.0,
        })
        # 20 - 6 - 3 = 11.0 mm wedge space
        self.assertAlmostEqual(scheme.required_wedge_mm, 11.0, places=1)
        scheme.action_apply_op_complements()
        self.assertEqual(scheme.applied_glazing_rule_id.code, 'GLZ-4-6-R')
        self.assertTrue(scheme.line_ids.filtered(lambda l: l.complement_category == 'glazing_bead'))

    def test_02_trims_subframe_anchor_exclusion_and_mosquito(self):
        scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana Tapajuntas Premarco Mosquitero',
            'serie_id': self.serie.id,
            'width_std': 1500.0,
            'height_std': 1200.0,
            'use_direct_anchors': True,
            'subframe_mode': 'full',
            'trim_mode': 'full',
            'mosquito_mode': 'sliding_1leaf',
        })
        scheme.action_apply_op_complements()
        self.assertFalse(scheme.use_direct_anchors)
        self.assertTrue(scheme.line_ids.filtered(lambda l: l.complement_category == 'trim'))
        self.assertTrue(scheme.line_ids.filtered(lambda l: l.complement_category == 'subframe'))
        self.assertTrue(scheme.line_ids.filtered(lambda l: l.complement_category == 'mosquito'))

    def test_03_trapezoid_divided_light_and_roller_shutter(self):
        scheme = self.env['product.scheme.design'].create({
            'name': 'Paño Trapecio + Cortina + Repartido',
            'serie_id': self.serie.id,
            'width_std': 1200.0,
            'height_std': 1200.0,
            'quadrilateral_shape': 'trapezoid',
            'trapezoid_left_height_mm': 1000.0,
            'trapezoid_right_height_mm': 1400.0,
            'divided_light_mode': 'equal',
            'divided_cols': 2,
            'divided_rows': 3,
            'has_roller_shutter': True,
        })
        # sqrt(1200^2 + 400^2) = 1264.9 mm; area = ((1000+1400)/2)*1200/1e6 = 1.44 m2
        self.assertAlmostEqual(scheme.trapezoid_lintel_length_mm, 1264.9, places=1)
        self.assertAlmostEqual(scheme.trapezoid_glass_area_m2, 1.44, places=2)
        scheme.action_apply_op_complements()
        self.assertTrue(scheme.line_ids.filtered(lambda l: l.complement_category == 'divided_light'))
        self.assertTrue(scheme.line_ids.filtered(lambda l: l.complement_category == 'roller_shutter'))
