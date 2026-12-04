# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaOffcutInventory(TransactionCase):

    def setUp(self):
        super().setUp()
        self.color_black = self.env['innova.color'].create({'name': 'Negro Anodizado Test'})
        self.profile_prod = self.env['product.product'].create({
            'name': 'Perfil Marco L25 Test',
            'type': 'product',
            'standard_price': 10.0,
        })
        self.glass_prod = self.env['product.product'].create({
            'name': 'Vidrio Templado 6mm Test',
            'type': 'product',
            'standard_price': 25.0,
        })
        self.partner = self.env['res.partner'].create({'name': 'Cliente Obra Retazos'})
        self.sale_order = self.env['sale.order'].create({'partner_id': self.partner.id})

    def test_01_create_1d_and_2d_offcuts_and_valuation(self):
        oc_1d = self.env['innova.offcut'].create({
            'offcut_type': 'linear_1d',
            'product_id': self.profile_prod.id,
            'color_id': self.color_black.id,
            'length_mm': 2500.0,
            'rack_position': 'Rack A-01',
        })
        self.assertTrue(oc_1d.name.startswith('RET-'))
        self.assertAlmostEqual(oc_1d.qty_uom, 2.5, places=3)
        self.assertAlmostEqual(oc_1d.estimated_value, 25.0, places=2)

        oc_2d = self.env['innova.offcut'].create({
            'offcut_type': 'sheet_2d',
            'product_id': self.glass_prod.id,
            'width_mm': 1000.0,
            'height_mm': 2000.0,
            'rack_position': 'Caballete V-01',
        })
        self.assertAlmostEqual(oc_2d.area_m2, 2.0, places=4)
        self.assertAlmostEqual(oc_2d.estimated_value, 50.0, places=2)
        # Rotation 90° matching check (1800 x 900 fits in 1000 x 2000)
        self.assertTrue(oc_2d.matches_requirement(self.glass_prod.id, 'sheet_2d', req_width=1800.0, req_height=900.0, allow_rotation=True))

    def test_02_reserve_compatible_offcut_for_sale_order(self):
        oc_1d = self.env['innova.offcut'].create({
            'offcut_type': 'linear_1d',
            'product_id': self.profile_prod.id,
            'color_id': self.color_black.id,
            'length_mm': 3000.0,
        })
        oc_1d.action_reserve(sale_order=self.sale_order)
        self.assertEqual(oc_1d.state, 'reserved')
        self.assertEqual(oc_1d.reserved_sale_order_id, self.sale_order)
        self.assertEqual(self.sale_order.offcut_count, 1)

    def test_03_consume_with_automatic_split_above_threshold(self):
        # Threshold default is 1000 mm; 3200 - 1500 - 5(kerf) = 1695 mm >= 1000 -> creates child offcut
        oc_1d = self.env['innova.offcut'].create({
            'offcut_type': 'linear_1d',
            'product_id': self.profile_prod.id,
            'color_id': self.color_black.id,
            'length_mm': 3200.0,
        })
        wiz = self.env['innova.offcut.consume.wizard'].create({
            'offcut_id': oc_1d.id,
            'cut_length_mm': 1500.0,
            'kerf_mm': 5.0,
            'sale_order_id': self.sale_order.id,
            'auto_create_remnant': True,
        })
        wiz.action_confirm_consume()
        self.assertEqual(oc_1d.state, 'consumed')
        self.assertEqual(oc_1d.child_count, 1)
        child = oc_1d.child_offcut_ids[0]
        self.assertEqual(child.state, 'available')
        self.assertAlmostEqual(child.length_mm, 1695.0, places=1)
        self.assertEqual(child.parent_offcut_id, oc_1d)

    def test_04_consume_below_threshold_no_child_created(self):
        # 1800 - 1500 - 5 = 295 mm < 1000 mm -> no child offcut created
        oc_1d = self.env['innova.offcut'].create({
            'offcut_type': 'linear_1d',
            'product_id': self.profile_prod.id,
            'color_id': self.color_black.id,
            'length_mm': 1800.0,
        })
        wiz = self.env['innova.offcut.consume.wizard'].create({
            'offcut_id': oc_1d.id,
            'cut_length_mm': 1500.0,
            'kerf_mm': 5.0,
            'auto_create_remnant': True,
        })
        wiz.action_confirm_consume()
        self.assertEqual(oc_1d.state, 'consumed')
        self.assertEqual(oc_1d.child_count, 0)
