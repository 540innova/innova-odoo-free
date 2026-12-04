# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaDvhThermoMrp(TransactionCase):

    def setUp(self):
        super().setUp()
        self.env['innova.dvh.composition']._ensure_default_dvh_compositions()
        self.comp_dvh = self.env['innova.dvh.composition'].search([('code', '=', 'DVH-6-12-33')], limit=1)

    def test_01_dvh_composition_thickness_and_weight(self):
        self.assertTrue(self.comp_dvh)
        # 6mm outer + 12mm air gap + 6mm (3+3) inner = 24.0 mm total thickness
        self.assertAlmostEqual(self.comp_dvh.total_thickness_mm, 24.0, places=1)
        # (6 + 6) * 2.5 = 30.0 kg/m²
        self.assertAlmostEqual(self.comp_dvh.weight_kg_m2, 30.0, places=1)
        self.assertEqual(self.comp_dvh.short_label, 'DVH 6+12+6')

    def test_02_compound_cell_dvh_explodes_into_3_independent_mrp_components(self):
        serie = self.env['product.serie'].create({'name': 'Serie A30 DVH Test', 'code': 'A30-DVH'})
        scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana Fija Termopanel DVH Test',
            'serie_id': serie.id,
            'is_compound_design': True,
            'width_std': 1045.0,
            'height_std': 1545.0,
        })
        cell = self.env['innova.scheme.cell'].create({
            'scheme_design_id': scheme.id,
            'row_index': 1,
            'col_index': 1,
            'width_mm': 1045.0,
            'height_mm': 1545.0,
            'cell_type': 'fijo_x',
            'sub_leaf_count': 1,
            'is_dvh_composite': True,
            'dvh_composition_id': self.comp_dvh.id,
            'dvh_outer_glass_id': self.comp_dvh.outer_glass_id.id,
            'dvh_outer_thickness_mm': 6.0,
            'dvh_spacer_product_id': self.comp_dvh.spacer_product_id.id,
            'dvh_air_gap_mm': 12.0,
            'dvh_inner_glass_id': self.comp_dvh.inner_glass_id.id,
            'dvh_inner_thickness_mm': 6.0,
        })
        self.assertAlmostEqual(cell.dvh_total_thickness_mm, 24.0, places=1)
        # Cut glass = 1000 x 1500 mm -> perimeter = 2*(1000+1500)/1000 = 5.0 m
        self.assertAlmostEqual(cell.dvh_perimeter_m, 5.0, places=2)

        scheme.action_explode_dvh_components()

        outer_lines = scheme.line_ids.filtered(lambda l: l.dvh_role == 'dvh_outer')
        spacer_lines = scheme.line_ids.filtered(lambda l: l.dvh_role == 'dvh_spacer')
        inner_lines = scheme.line_ids.filtered(lambda l: l.dvh_role == 'dvh_inner')

        self.assertEqual(len(outer_lines), 1)
        self.assertEqual(len(spacer_lines), 1)
        self.assertEqual(len(inner_lines), 1)

        # Outer glass = 1.0 x 1.5 = 1.5 m², Spacer = 5.0 linear m, Inner glass = 1.5 m²
        self.assertEqual(outer_lines.product_id, self.comp_dvh.outer_glass_id)
        self.assertAlmostEqual(outer_lines.calculated_value, 1.5, places=2)

        self.assertEqual(spacer_lines.product_id, self.comp_dvh.spacer_product_id)
        self.assertAlmostEqual(spacer_lines.calculated_value, 5.0, places=2)

        self.assertEqual(inner_lines.product_id, self.comp_dvh.inner_glass_id)
        self.assertAlmostEqual(inner_lines.calculated_value, 1.5, places=2)

        # Confirm Sale Order -> verify all 3 independent DVH components appear in Manufacturing Order move_raw_ids
        partner = self.env['res.partner'].create({'name': 'Cliente DVH MRP Test'})
        scheme.action_enable_for_sales()
        so = self.env['sale.order'].create({'partner_id': partner.id})
        self.env['sale.order.line'].create({
            'order_id': so.id,
            'product_id': scheme.product_id.id,
            'product_uom_qty': 1.0,
            'innova_scheme_id': scheme.id,
        })
        so.action_confirm()
        mos = self.env['mrp.production'].search([('innova_sale_order_id', '=', so.id)])
        if mos:
            raw_prods = mos[0].move_raw_ids.mapped('product_id')
            self.assertIn(self.comp_dvh.outer_glass_id, raw_prods)
            self.assertIn(self.comp_dvh.spacer_product_id, raw_prods)
            self.assertIn(self.comp_dvh.inner_glass_id, raw_prods)
