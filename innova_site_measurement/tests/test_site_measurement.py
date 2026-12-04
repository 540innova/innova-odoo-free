# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaSiteMeasurement(TransactionCase):

    def setUp(self):
        super().setUp()
        self.partner = self.env['res.partner'].create({
            'name': 'Constructora Norte S.R.L.',
            'street': 'Av. Banzer Km 6',
            'city': 'Santa Cruz',
        })
        self.product = self.env['product.product'].create({
            'name': 'Ventana Corrediza Test',
            'type': 'product',
            'list_price': 250.0,
        })
        self.scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana V-01 Living',
            'code': 'V-01',
            'width_std': 1500.0,
            'height_std': 1200.0,
        })
        self.sale_order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
        })
        self.sale_line = self.env['sale.order.line'].create({
            'order_id': self.sale_order.id,
            'product_id': self.product.id,
            'product_uom_qty': 1.0,
            'price_unit': 250.0,
            'innova_scheme_id': self.scheme.id,
            'innova_width': 1500.0,
            'innova_height': 1200.0,
        })

    def test_01_create_from_sale_order_and_3point_math(self):
        action = self.sale_order.action_create_site_measurement()
        meas = self.env['innova.site.measurement'].browse(action['res_id'])
        self.assertTrue(meas.name.startswith('MED-'))
        self.assertEqual(len(meas.line_ids), 1)
        self.assertEqual(self.sale_order.measurement_count, 1)

        line = meas.line_ids[0]
        self.assertEqual(line.quoted_width, 1500.0)
        self.assertEqual(line.quoted_height, 1200.0)

        # Enter 3-point measurements: min_w = 1492, plumb_w = 13; min_h = 1195, plumb_h = 8
        line.write({
            'width_top': 1505.0,
            'width_mid': 1498.0,
            'width_bot': 1492.0,
            'height_left': 1195.0,
            'height_mid': 1200.0,
            'height_right': 1203.0,
            'clearance_w': 10.0,
            'clearance_h': 10.0,
        })
        self.assertEqual(line.min_width, 1492.0)
        self.assertEqual(line.plumb_diff_w, 13.0)
        self.assertEqual(line.final_width, 1482.0)
        self.assertEqual(line.min_height, 1195.0)
        self.assertEqual(line.plumb_diff_h, 8.0)
        self.assertEqual(line.final_height, 1185.0)
        self.assertFalse(line.exceeds_tolerance)
        self.assertFalse(meas.has_tolerance_alert)

    def test_02_tolerance_alert_triggered(self):
        action = self.sale_order.action_create_site_measurement()
        meas = self.env['innova.site.measurement'].browse(action['res_id'])
        meas.tolerance_pct = 5.0
        line = meas.line_ids[0]
        # Much larger opening (~+20% area)
        line.write({
            'width_top': 1700.0, 'width_mid': 1700.0, 'width_bot': 1700.0,
            'height_left': 1300.0, 'height_mid': 1300.0, 'height_right': 1300.0,
            'clearance_w': 10.0, 'clearance_h': 10.0,
        })
        self.assertTrue(line.exceeds_tolerance)
        self.assertTrue(meas.has_tolerance_alert)
        self.assertEqual(meas.tolerance_alert_count, 1)

    def test_03_apply_final_dimensions_to_scheme_and_guardrail(self):
        # Enable optional guardrail
        self.env['ir.config_parameter'].sudo().set_param(
            'innova_site_measurement.require_approved_measurement', 'True'
        )
        with self.assertRaises(UserError):
            self.sale_order.action_confirm()

        action = self.sale_order.action_create_site_measurement()
        meas = self.env['innova.site.measurement'].browse(action['res_id'])
        meas.action_schedule()
        meas.action_start()
        meas.line_ids[0].write({
            'width_top': 1490.0, 'width_mid': 1495.0, 'width_bot': 1492.0,
            'height_left': 1198.0, 'height_mid': 1200.0, 'height_right': 1196.0,
            'clearance_w': 10.0, 'clearance_h': 6.0,
        })
        meas.action_submit_for_approval()
        meas.action_approve()
        meas.action_apply_to_engineering()

        self.assertEqual(meas.state, 'applied')
        self.assertTrue(self.scheme.is_site_measured)
        self.assertEqual(self.scheme.width_std, 1480.0)
        self.assertEqual(self.scheme.height_std, 1190.0)
        self.assertEqual(self.sale_line.innova_width, 1480.0)
        self.assertEqual(self.sale_line.innova_height, 1190.0)
        self.assertEqual(self.sale_order.measurement_state, 'applied')
