# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaNicheEngineeringPack(TransactionCase):

    def test_01_curtain_wall_aerator_panic_injection(self):
        ProductScheme = self.env['product.scheme.design']
        scheme = ProductScheme.create({
            'name': 'Fachada Facetada + Aireador + Antipánico',
            'width_std': 2400.0,
            'height_std': 3200.0,
            'opening_type': 'batiente',
            'has_bottom_threshold': False,
            'aerator_mode': 'top_transom_louver',
            'aerator_height_mm': 425.0,
            'louver_blade_pitch_mm': 85.0,
            'panic_hardware_mode': 'double_vertical_rod',
            'facade_slab_joint_ids': [(0, 0, {
                'floor_level_name': 'Losa Nivel 1 → Nivel 2',
                'elevation_mm': 3200.0,
                'facet_angle_deg': 12.5,
            })],
        })
        scheme.action_recalculate()
        self.assertEqual(scheme.louver_blade_qty, 5)
        self.assertTrue(scheme.line_ids.filtered(lambda l: l.niche_origin_tag == 'facade_slab'))
        self.assertTrue(scheme.line_ids.filtered(lambda l: l.niche_origin_tag == 'aerator'))
        self.assertTrue(scheme.line_ids.filtered(lambda l: l.niche_origin_tag == 'panic'))

    def test_02_multilevel_subassembly_wizard_creates_mrp_bom(self):
        Product = self.env['product.product']
        p1 = Product.create({'name': 'Escuadra Inyectada', 'default_code': 'ESC-01', 'standard_price': 10.0, 'list_price': 18.0})
        p2 = Product.create({'name': 'Perno Inox M6', 'default_code': 'PER-06', 'standard_price': 2.0, 'list_price': 4.0})

        scheme = self.env['product.scheme.design'].create({
            'name': 'Diseño con Sub-Ensamble MRP',
            'width_std': 1200.0,
            'height_std': 1200.0,
            'line_ids': [
                (0, 0, {'product_id': p1.id, 'component_type': 'accesorio', 'formula': '1', 'multiplier': 4}),
                (0, 0, {'product_id': p2.id, 'component_type': 'accesorio', 'formula': '1', 'multiplier': 8}),
            ],
        })
        wiz = self.env['innova.subassembly.wizard'].create({
            'scheme_design_id': scheme.id,
            'subassembly_name': 'Kit Escuadra Prearmada',
            'subassembly_code': 'SUB-KIT-ESC',
            'line_ids': [(6, 0, scheme.line_ids.ids)],
            'replace_in_parent_recipe': True,
        })
        act = wiz.action_create_multilevel_subassembly()
        self.assertEqual(act['res_model'], 'mrp.bom')
        bom = self.env['mrp.bom'].browse(act['res_id'])
        self.assertEqual(len(bom.bom_line_ids), 2)
        self.assertTrue(scheme.line_ids.filtered(lambda l: l.is_subassembly_bom))

    def test_03_mass_price_update_wizard(self):
        tmpl = self.env['product.template'].create({
            'name': 'Perfil Prueba Masiva',
            'default_code': '540-TEST-MASS',
            'standard_price': 100.0,
            'list_price': 150.0,
            'weight': 1.5,
        })
        wiz = self.env['innova.mass.price.update.wizard'].create({
            'material_category': 'profiles',
            'update_mode': 'percent_cost',
            'percentage_delta': 10.0,
        })
        wiz.action_apply_mass_price_update()
        self.assertAlmostEqual(tmpl.standard_price, 110.0, places=2)
        self.assertAlmostEqual(tmpl.list_price, 165.0, places=2)

    def test_04_guillotine_spiral_balance_calculation(self):
        scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana Guillotina Compensada',
            'opening_type': 'guillotina',
            'width_std': 1200.0,
            'height_std': 1800.0,
            'leaf_count': 2,
            'guillotine_movable_sashes': 1,
            'effective_glass_thickness_mm': 6.0,
        })
        scheme.action_recalculate()
        self.assertGreater(scheme.guillotine_sash_weight_kg, 10.0)
        self.assertEqual(scheme.spiral_balance_qty, 2)
        self.assertNotEqual(scheme.spiral_balance_color_code, 'none')
        self.assertTrue(scheme.line_ids.filtered(lambda l: l.niche_origin_tag == 'guillotine_balance'))
