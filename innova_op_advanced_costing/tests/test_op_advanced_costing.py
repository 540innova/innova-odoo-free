# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged
from ..models.scheme_costing_oversize import split_oversized_profile_cuts


@tagged('post_install', '-at_install')
class TestInnovaOpAdvancedCosting(TransactionCase):

    def setUp(self):
        super().setUp()
        self.env['innova.labor.task.rate']._ensure_default_labor_tasks()
        self.serie = self.env['product.serie'].create({
            'name': 'Serie L25 Costeo Test',
            'code': 'L25-COST',
            'bar_length_mm': 6000.0,
            'bar_end_trim_mm': 10.0,
        })
        self.prod_prof = self.env['product.product'].create({
            'name': 'Perfil L25 Costeo',
            'default_code': 'PROF-COST-01',
            'type': 'product',
            'weight': 0.65,
            'standard_price': 20.0,
        })

    def test_01_labor_modes_fixed_plus_m2_and_tasks_minutes(self):
        # 1000 x 2000 mm = 2.0 m2
        scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana Mano de Obra OP 2.1',
            'serie_id': self.serie.id,
            'width_std': 1000.0,
            'height_std': 2000.0,
            'quotation_qty': 1,
            'labor_calculation_mode': 'fixed_plus_m2',
            'labor_fixed_per_unit': 70.0,
            'labor_cost_m2': 30.0,
        })
        self.env['product.scheme.line'].create({
            'scheme_id': scheme.id,
            'product_id': self.prod_prof.id,
            'component_type': 'perfil',
            'multiplier': 2,
            'joint_type': 'miter_45',
            'cut_width': 1000.0,
        })
        scheme.action_recalculate()
        # 70 + 30 * 2.0 = 130.0
        self.assertAlmostEqual(scheme.labor_cost, 130.0, places=2)

        # Switch to by_tasks_minutes (P1-P10)
        scheme.labor_calculation_mode = 'by_tasks_minutes'
        scheme.action_recalculate()
        self.assertGreater(scheme.labor_total_minutes, 25.0)
        self.assertGreater(scheme.labor_cost, 15.0)

    def test_02_coupled_assembly_merges_two_openings_and_coupler(self):
        s1 = self.env['product.scheme.design'].create({
            'name': 'Puerta Acoplada A',
            'serie_id': self.serie.id,
            'width_std': 900.0,
            'height_std': 2100.0,
        })
        s2 = self.env['product.scheme.design'].create({
            'name': 'Ventana Acoplada B',
            'serie_id': self.serie.id,
            'width_std': 1200.0,
            'height_std': 1400.0,
        })
        coupler = self.env['product.product'].create({
            'name': 'Tubo Acople 50x50',
            'type': 'product',
            'standard_price': 25.0,
        })
        asm = self.env['innova.coupled.assembly'].create({
            'name': 'Conjunto Puerta + Ventana',
            'code': 'RB1',
            'serie_id': self.serie.id,
            'line_ids': [
                (0, 0, {'subtitle_code': 'a', 'item_role': 'opening', 'scheme_id': s1.id, 'margin_left_mm': 0.0, 'floor_lintel_mm': 2100.0, 'width_mm': 900.0, 'height_mm': 2100.0}),
                (0, 0, {'subtitle_code': 'b', 'item_role': 'coupler', 'coupler_product_id': coupler.id, 'margin_left_mm': 900.0, 'floor_lintel_mm': 2100.0, 'width_mm': 50.0, 'height_mm': 2100.0}),
                (0, 0, {'subtitle_code': 'c', 'item_role': 'opening', 'scheme_id': s2.id, 'margin_left_mm': 950.0, 'floor_lintel_mm': 2100.0, 'width_mm': 1200.0, 'height_mm': 1400.0}),
            ],
        })
        self.assertAlmostEqual(asm.total_width_mm, 2150.0, places=1)
        act = asm.action_generate_consolidated_scheme()
        merged = self.env['product.scheme.design'].browse(act['res_id'])
        self.assertTrue(merged.exists())
        self.assertTrue(merged.is_available_in_sales)

    def test_03_oversized_cut_splitting_and_purchase_consolidation(self):
        # 7400 mm cut on 6000 mm bar with 10 mm end trim (usable = 5980 mm) -> [5980.0, 1420.0]
        parts = split_oversized_profile_cuts([7400.0], bar_length=6000.0, bar_trim=10.0)
        self.assertEqual(parts, [5980.0, 1420.0])

        partner = self.env['res.partner'].create({'name': 'Cliente Compras Consolidadas'})
        win_prod = self.env['product.product'].create({'name': 'Ventana Compras', 'type': 'product'})
        scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana Compras Test',
            'serie_id': self.serie.id,
            'width_std': 1500.0,
            'height_std': 1200.0,
        })
        self.env['product.scheme.line'].create({
            'scheme_id': scheme.id,
            'product_id': self.prod_prof.id,
            'component_type': 'perfil',
            'multiplier': 2,
            'cut_width': 1500.0,
        })
        so = self.env['sale.order'].create({'partner_id': partner.id})
        self.env['sale.order.line'].create({
            'order_id': so.id,
            'product_id': win_prod.id,
            'product_uom_qty': 1.0,
            'innova_scheme_id': scheme.id,
        })
        wiz = self.env['innova.purchase.consolidation.wizard'].create({
            'sale_order_id': so.id,
            'deduct_available_stock': False,
        })
        self.assertTrue(wiz.line_ids)
        po_act = wiz.action_create_purchase_orders()
        pos = self.env['purchase.order'].search(po_act['domain'])
        self.assertTrue(pos)
