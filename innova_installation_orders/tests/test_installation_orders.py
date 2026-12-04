# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
from odoo import fields
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase, tagged

DUMMY_SIG = base64.b64encode(
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


@tagged('post_install', '-at_install')
class TestInnovaInstallationOrders(TransactionCase):

    def setUp(self):
        super().setUp()
        self.partner = self.env['res.partner'].create({
            'name': 'Edificio Torre Sur S.A.',
            'street': 'Av. Cristo Redentor',
            'city': 'Santa Cruz',
        })
        self.team = self.env['innova.installation.team'].create({
            'name': 'Cuadrilla Alfa',
            'code': 'EQ-ALFA',
            'leader_id': self.env.user.id,
        })
        self.product = self.env['product.product'].create({
            'name': 'Ventana Proyectante Test',
            'type': 'product',
            'list_price': 300.0,
        })
        self.scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana V-101',
            'code': 'V-101',
            'width_std': 1200.0,
            'height_std': 1000.0,
        })
        self.sale_order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
        })
        self.sale_line = self.env['sale.order.line'].create({
            'order_id': self.sale_order.id,
            'product_id': self.product.id,
            'product_uom_qty': 4.0,
            'price_unit': 300.0,
            'innova_scheme_id': self.scheme.id,
            'innova_width': 1200.0,
            'innova_height': 1000.0,
        })
        self.sale_order.action_confirm()

    def test_01_create_from_sale_order_with_measured_dimensions(self):
        # Create and apply a site measurement first
        m_act = self.sale_order.action_create_site_measurement()
        meas = self.env['innova.site.measurement'].browse(m_act['res_id'])
        meas.action_schedule()
        meas.action_start()
        meas.line_ids[0].write({
            'width_top': 1190.0, 'width_mid': 1190.0, 'width_bot': 1190.0,
            'height_left': 990.0, 'height_mid': 990.0, 'height_right': 990.0,
            'clearance_w': 10.0, 'clearance_h': 10.0,
        })
        meas.action_submit_for_approval()
        meas.action_approve()
        meas.action_apply_to_engineering()

        # Now create installation order -> must inherit 1180 x 980 mm
        i_act = self.sale_order.action_create_installation_order()
        inst = self.env['innova.installation.order'].browse(i_act['res_id'])
        self.assertTrue(inst.name.startswith('INST-'))
        self.assertEqual(len(inst.line_ids), 1)
        self.assertEqual(inst.line_ids[0].width_mm, 1180.0)
        self.assertEqual(inst.line_ids[0].height_mm, 980.0)
        self.assertEqual(inst.total_qty, 4.0)

    def test_02_partial_progress_and_checklist(self):
        i_act = self.sale_order.action_create_installation_order()
        inst = self.env['innova.installation.order'].browse(i_act['res_id'])
        inst.team_id = self.team
        inst.action_schedule()
        inst.action_start()

        line = inst.line_ids[0]
        line.qty_installed = 2.0
        self.assertEqual(line.qty_pending, 2.0)
        self.assertEqual(line.line_state, 'partial')
        self.assertEqual(inst.progress_pct, 50.0)

        inst.action_register_partial_delivery()
        self.assertEqual(inst.state, 'partial')
        self.assertEqual(self.sale_order.installation_progress, 50.0)

    def test_03_blocking_incident_guardrail_and_signed_certificate(self):
        i_act = self.sale_order.action_create_installation_order()
        inst = self.env['innova.installation.order'].browse(i_act['res_id'])
        inst.team_id = self.team
        inst.action_schedule()
        inst.action_start()
        inst.action_mark_all_installed()
        inst.action_complete_installation()
        self.assertEqual(inst.state, 'completed')

        # Report a critical broken glass incident -> must block signing
        inc = self.env['innova.installation.incident'].create({
            'installation_id': inst.id,
            'installation_line_id': inst.line_ids[0].id,
            'incident_type': 'broken_glass',
            'severity': 'critical',
            'description': 'Vidrio fisurado durante izaje.',
        })
        self.assertTrue(inc.name.startswith('INC-'))
        self.assertEqual(inst.blocking_incident_count, 1)

        inst.write({'signed_by': 'Arq. Carlos Méndez', 'client_signature': DUMMY_SIG})
        with self.assertRaises(UserError):
            inst.action_sign_and_close()

        # Resolve incident -> signing succeeds
        inc.action_start_progress()
        inc.resolution_notes = 'Vidrio templado repuesto e instalado.'
        inc.action_resolve()
        self.assertEqual(inst.blocking_incident_count, 0)

        inst.action_sign_and_close()
        self.assertEqual(inst.state, 'signed')
        self.assertTrue(inst.signed_on)
