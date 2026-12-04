# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
import json
from datetime import timedelta
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests.common import TransactionCase, tagged


def _sign_test_token(payload):
    priv = Ed25519PrivateKey.generate()
    pub_pem = priv.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode('ascii')
    canonical = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode('utf-8')
    sig = priv.sign(canonical)
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b'=').decode('ascii')
    return f"INNOVA-LIC-V1.{b64(canonical)}.{b64(sig)}", pub_pem


@tagged('post_install', '-at_install')
class TestInnovaLicenseClientV130(TransactionCase):

    def test_01_live_dashboard_db_name_and_host(self):
        lic = self.env['innova.license.state'].get_singleton()
        self.assertTrue(lic.db_uuid)
        self.assertEqual(lic.db_name, self.env.cr.dbname)
        snap = json.loads(lic.instance_snapshot_json)
        self.assertEqual(snap['db_name'], self.env.cr.dbname)
        self.assertIn('user_breakdown', snap)
        self.assertIn('Usuarios por Tipo y Empresa', lic.companies_users_html)

    def test_02_company_type_differentiated_modules(self):
        lic = self.env['innova.license.state'].get_singleton()
        today = fields.Date.today()
        c_mfg = self.env['res.company'].create({'name': 'Planta Industrial', 'vat': '111222333'})
        c_srv = self.env['res.company'].create({'name': 'Consultora Servicios', 'vat': '444555666'})

        payload = {
            'v': 1, 'lic_id': 'LIC-PROFILE-01', 'key_ver': 1,
            'customer': 'Holding Perfiles', 'db_uuid': lic._get_db_uuid(),
            'type': 'annual',
            'expires_at': fields.Date.to_string(today + timedelta(days=180)),
            'grace_days': 7,
            'limits': {'max_users': 100, 'max_companies': 10},
            'companies': [
                {'name': 'Planta Industrial', 'vat': '111222333', 'company_type': 'manufacturing', 'max_users': 20, 'max_portal_users': 0, 'modules': ['mrp', 'innova_pro_enterprise']},
                {'name': 'Consultora Servicios', 'vat': '444555666', 'company_type': 'services', 'max_users': 10, 'max_portal_users': 0, 'modules': ['sale_management', 'account']},
            ],
            'modules': {'native': ['sale_management', 'account', 'mrp'], 'ecosystem': ['innova_pro_enterprise']},
        }
        token, pub_pem = _sign_test_token(payload)
        lic.write({'lic_file': False, 'signed_key': token, 'public_key_pem': pub_pem})
        lic.action_activate_license()

        self.assertTrue(lic.check_module_licensed('innova_pro_enterprise', company=c_mfg))
        with self.assertRaises(AccessError):
            lic.check_module_licensed('innova_pro_enterprise', company=c_srv)
        self.assertTrue(lic.check_module_licensed('account', company=c_srv))

    def test_03_user_tier_quotas_admin_internal_portal_custom(self):
        lic = self.env['innova.license.state'].get_singleton()
        today = fields.Date.today()
        cur_admins = lic._count_users_for_tier('admin')
        cur_internal = lic._count_users_for_tier('internal_full')
        cur_portal = lic._count_users_for_tier('portal')

        payload = {
            'v': 1, 'lic_id': 'LIC-TIER-01', 'key_ver': 1,
            'customer': 'Cliente Tiers', 'db_uuid': lic._get_db_uuid(),
            'type': 'annual',
            'expires_at': fields.Date.to_string(today + timedelta(days=90)),
            'grace_days': 5,
            'limits': {'max_users': 100, 'max_companies': 10},
            'user_tiers': [
                {'tier': 'admin', 'group_xml_id': '', 'company_name': '', 'company_vat': '', 'max_users': cur_admins},
                {'tier': 'internal_full', 'group_xml_id': '', 'company_name': '', 'company_vat': '', 'max_users': cur_internal + 1},
                {'tier': 'portal', 'group_xml_id': '', 'company_name': '', 'company_vat': '', 'max_users': cur_portal},
                {'tier': 'custom_group', 'group_xml_id': 'base.group_partner_manager', 'company_name': '', 'company_vat': '', 'max_users': lic._count_users_for_tier('custom_group', 'base.group_partner_manager')},
            ],
            'modules': {'native': ['base'], 'ecosystem': []},
        }
        token, pub_pem = _sign_test_token(payload)
        lic.write({'lic_file': False, 'signed_key': token, 'public_key_pem': pub_pem})
        lic.action_activate_license()

        grp_user = self.env.ref('base.group_user').id
        grp_sys = self.env.ref('base.group_system').id
        grp_portal = self.env.ref('base.group_portal').id
        grp_custom = self.env.ref('base.group_partner_manager').id

        # 1. Creating an extra admin must fail
        with self.assertRaises(UserError):
            self.env['res.users'].create({
                'name': 'Admin Extra', 'login': 'admin_extra_v130',
                'groups_id': [(6, 0, [grp_user, grp_sys])],
            })

        # 2. Creating 1 internal_full succeeds, 2nd fails
        self.env['res.users'].create({
            'name': 'Internal OK', 'login': 'internal_ok_v130',
            'groups_id': [(6, 0, [grp_user])],
        })
        with self.assertRaises(UserError):
            self.env['res.users'].create({
                'name': 'Internal Extra', 'login': 'internal_extra_v130',
                'groups_id': [(6, 0, [grp_user])],
            })

        # 3. Creating an extra portal user must fail
        with self.assertRaises(UserError):
            self.env['res.users'].create({
                'name': 'Portal Extra', 'login': 'portal_extra_v130',
                'groups_id': [(6, 0, [grp_portal])],
            })

        # 4. Creating an extra custom_group user must fail
        with self.assertRaises(UserError):
            self.env['res.users'].create({
                'name': 'Custom Grp Extra', 'login': 'custom_grp_extra_v130',
                'groups_id': [(6, 0, [grp_user, grp_custom])],
            })

    def test_04_backwards_compatibility_with_v120_token(self):
        lic = self.env['innova.license.state'].get_singleton()
        today = fields.Date.today()
        # Strictly v1.2.0 format (no user_tiers, no company_type, no db_name, no server_host)
        payload_v120 = {
            'v': 1, 'lic_id': 'LIC-V120-LEGACY', 'key_ver': 1,
            'customer': 'Cliente Legacy v1.2.0', 'db_uuid': lic._get_db_uuid(),
            'type': 'annual',
            'expires_at': fields.Date.to_string(today + timedelta(days=60)),
            'grace_days': 5,
            'limits': {'max_users': 50, 'max_companies': 5},
            'companies': [{'name': 'Empresa Legacy', 'vat': '12345', 'max_users': 10, 'modules': []}],
            'modules': {'native': ['sale_management'], 'ecosystem': ['innova_login_studio']},
        }
        token, pub_pem = _sign_test_token(payload_v120)
        lic.write({'lic_file': False, 'signed_key': token, 'public_key_pem': pub_pem})
        lic.action_activate_license()
        self.assertEqual(lic.status, 'valid')
        self.assertTrue(lic.check_module_licensed('innova_login_studio'))
