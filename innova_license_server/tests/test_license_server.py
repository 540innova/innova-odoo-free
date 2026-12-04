# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import json
from odoo.exceptions import UserError
from odoo.tests.common import HttpCase, tagged
from ..services.crypto_service import verify_license_token


@tagged('post_install', '-at_install')
class TestInnovaLicenseServerV130(HttpCase):

    def test_01_persistent_keypair_and_auto_catalog(self):
        kp = self.env['innova.license.keypair'].action_create_new_keypair(name='Key v130')
        self.assertTrue(kp.is_default)
        self.assertTrue(kp.private_key_file and kp.public_key_file)
        res = self.env['innova.license.catalog'].sync_from_ir_module()
        self.assertGreaterEqual(res['created'] + res['updated'], 1)

    def test_02_multi_db_server_node_and_user_tiers_payload(self):
        partner = self.env['res.partner'].create({'name': 'Grupo Empresarial Multi-DB'})
        node = self.env['innova.license.server.node'].create({
            'name': 'VPS Santa Cruz 01',
            'partner_id': partner.id,
            'server_host': 'vps-scz-01.540innova.com',
            'max_databases': 2,
        })
        plan = self.env.ref('innova_license_server.plan_basic')
        cat_sale = self.env.ref('innova_license_server.cat_sale_management')
        cat_acc = self.env.ref('innova_license_server.cat_account')

        c1 = self.env['innova.license.contract'].create({
            'partner_id': partner.id,
            'server_node_id': node.id,
            'db_name': 'DB_HOLDING',
            'db_uuid': '11111111-aaaa-bbbb-cccc-000000000001',
            'plan_id': plan.id,
            'license_type': 'annual',
            'max_users': 25,
            'max_companies': 3,
            'module_ids': [(6, 0, plan.module_ids.ids)],
            'company_line_ids': [
                (0, 0, {
                    'company_name': 'Industria Alpha',
                    'company_vat': '100100100',
                    'company_type': 'manufacturing',
                    'max_users': 15,
                    'max_portal_users': 20,
                    'module_ids': [(6, 0, [cat_sale.id, cat_acc.id])],
                }),
                (0, 0, {
                    'company_name': 'Servicios Beta',
                    'company_vat': '200200200',
                    'company_type': 'services',
                    'max_users': 10,
                    'max_portal_users': 5,
                    'module_ids': [(6, 0, [cat_acc.id])],
                }),
            ],
            'user_tier_ids': [
                (0, 0, {'user_tier': 'admin', 'max_users': 2}),
                (0, 0, {'user_tier': 'internal_full', 'max_users': 20}),
                (0, 0, {'user_tier': 'portal', 'max_users': 25}),
            ],
        })
        c1.action_issue_license()

        decoded = verify_license_token(c1.signed_key, c1.public_key_pem)
        self.assertEqual(decoded['db_name'], 'DB_HOLDING')
        self.assertEqual(decoded['server_host'], 'vps-scz-01.540innova.com')
        self.assertEqual(decoded['companies'][0]['company_type'], 'manufacturing')
        self.assertEqual(decoded['companies'][0]['max_portal_users'], 20)
        self.assertEqual(len(decoded['user_tiers']), 3)

        # Second DB on same server node succeeds
        c2 = self.env['innova.license.contract'].create({
            'partner_id': partner.id,
            'server_node_id': node.id,
            'db_name': 'DB_RETAIL',
            'db_uuid': '11111111-aaaa-bbbb-cccc-000000000002',
            'license_type': 'annual',
            'max_users': 10,
            'max_companies': 1,
            'module_ids': [(6, 0, plan.module_ids.ids)],
        })
        c2.action_issue_license()
        self.assertEqual(node.active_db_count, 2)
        self.assertEqual(node.total_users_count, 35)
        self.assertEqual(node.total_companies_count, 4)

        # Third DB exceeds server node max_databases=2
        c3 = self.env['innova.license.contract'].create({
            'partner_id': partner.id,
            'server_node_id': node.id,
            'db_name': 'DB_EXTRA',
            'db_uuid': '11111111-aaaa-bbbb-cccc-000000000003',
            'license_type': 'annual',
            'max_users': 5,
            'max_companies': 1,
            'module_ids': [(6, 0, plan.module_ids.ids)],
        })
        with self.assertRaises(UserError):
            c3.action_issue_license()
