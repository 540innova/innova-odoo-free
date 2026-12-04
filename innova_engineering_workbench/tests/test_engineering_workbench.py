# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import json
import os
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaEngineeringWorkbench(TransactionCase):

    def test_01_role_based_get_view_routing_and_action_switchers(self):
        ProductScheme = self.env['product.scheme.design']
        wb_view_id = self.env.ref('innova_engineering_workbench.view_product_scheme_workbench_form').id
        classic_view_id = self.env.ref('innova_pro_enterprise.view_product_scheme_form').id
        adv_group = self.env.ref('innova_engineering_workbench.group_innova_advanced_engineering')

        # 1. Commercial / standard user (without advanced engineering group) -> lands on 3-Panel Workbench
        sales_user = self.env['res.users'].create({
            'name': 'Vendedor Cotizador Rápido',
            'login': 'sales_wb_test',
            'groups_id': [(6, 0, [self.env.ref('sales_team.group_sale_salesman').id])],
            'innova_default_design_ui': 'auto',
        })
        view_for_sales = ProductScheme.with_user(sales_user).get_view(view_type='form')
        self.assertEqual(view_for_sales['id'], wb_view_id)

        # 2. Advanced Engineering user -> lands on Classic Multi-Tab Sheet
        eng_user = self.env['res.users'].create({
            'name': 'Ingeniero Avanzado Matrices',
            'login': 'eng_wb_test',
            'groups_id': [(6, 0, [self.env.ref('base.group_user').id, adv_group.id])],
            'innova_default_design_ui': 'auto',
        })
        view_for_eng = ProductScheme.with_user(eng_user).get_view(view_type='form')
        self.assertEqual(view_for_eng['id'], classic_view_id)

        # 3. Verify 1-click switcher actions include 'views': [(view_id, 'form')]
        scheme = ProductScheme.create({'name': 'Test Switcher Scheme', 'width_std': 1200.0, 'height_std': 1200.0})
        act_classic = scheme.action_open_classic_scheme_form()
        self.assertEqual(act_classic['views'], [(classic_view_id, 'form')])
        act_wb = scheme.action_open_engineering_workbench()
        self.assertEqual(act_wb['views'], [(wb_view_id, 'form')])

    def test_02_instant_draft_creation_and_patch_recalc(self):
        draft_state = self.env['product.scheme.design'].action_workbench_create_draft_and_recalc({
            'name': 'Borrador Instantáneo Workbench',
            'width_std': 1500.0,
            'height_std': 1300.0,
            'opening_type': 'corrediza',
        })
        self.assertTrue(draft_state['id'])
        self.assertEqual(draft_state['values']['width_std'], 1500.0)

        rec = self.env['product.scheme.design'].browse(draft_state['id'])
        updated = rec.action_workbench_patch_and_recalc({'trim_mode': 'full'})
        self.assertEqual(updated['values']['trim_mode'], 'full')

    def test_03_offline_local_assets_no_cdn(self):
        mod_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for rel_asset in (
            'static/src/js/engineering_workbench.js',
            'static/src/xml/engineering_workbench.xml',
            'static/src/scss/engineering_workbench.scss',
        ):
            full_p = os.path.join(mod_root, rel_asset)
            self.assertTrue(os.path.isfile(full_p))
            content = open(full_p, encoding='utf-8').read()
            self.assertNotIn('https://', content)
            self.assertNotIn('http://', content)
