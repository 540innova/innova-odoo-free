# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaMulticompanyIsolation(TransactionCase):

    def test_01_new_company_provisioning_and_strict_record_rule(self):
        comp_a = self.env.company
        comp_b = self.env['res.company'].create({
            'name': 'Empresa B Cerramientos S.R.L.',
            'innova_isolation_mode': 'strict',
        })
        self.assertTrue(comp_b.innova_auto_provision_done)
        self.assertTrue(comp_b.innova_scrap_location_id)
        self.assertEqual(comp_b.innova_scrap_location_id.company_id.id, comp_b.id)

        design_a = self.env['product.scheme.design'].create({
            'name': 'Diseño Exclusivo Empresa A',
            'company_id': comp_a.id,
        })
        design_b = self.env['product.scheme.design'].create({
            'name': 'Diseño Exclusivo Empresa B',
            'company_id': comp_b.id,
        })

        user_b = self.env['res.users'].create({
            'name': 'Usuario Solo Empresa B',
            'login': 'user_only_comp_b_test',
            'company_id': comp_b.id,
            'company_ids': [(6, 0, [comp_b.id])],
            'groups_id': [(6, 0, [self.env.ref('base.group_user').id])],
        })

        visible_for_b = self.env['product.scheme.design'].with_user(user_b).search([])
        self.assertIn(design_b.id, visible_for_b.ids)
        self.assertNotIn(design_a.id, visible_for_b.ids)
