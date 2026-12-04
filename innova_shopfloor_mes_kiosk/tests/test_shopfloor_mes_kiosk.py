# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaShopfloorMesKiosk(TransactionCase):

    def test_01_qr_scan_and_urgent_breakage_recut(self):
        station = self.env['innova.shopfloor.station'].search([], limit=1)
        self.assertTrue(station)

        prod_window = self.env['product.product'].create({
            'name': 'Ventana Corrediza MES Test',
            'type': 'product',
        })
        prod_glass = self.env['product.product'].create({
            'name': 'Vidrio Templado 6mm Incoloro',
            'type': 'product',
        })
        mo = self.env['mrp.production'].create({
            'product_id': prod_window.id,
            'product_qty': 1.0,
        })

        scan_res = self.env['innova.shopfloor.station'].kiosk_scan_qr_and_resolve(
            station.id, f"MO:{mo.name}"
        )
        self.assertTrue(scan_res.get('ok'))
        self.assertEqual(scan_res.get('mo_id'), mo.id)

        act_res = self.env['innova.shopfloor.station'].kiosk_register_action(
            station.id, 'done', f"MO:{mo.name}", mo_id=mo.id, duration_minutes=12.5
        )
        self.assertTrue(act_res.get('ok'))

        br_res = self.env['innova.shopfloor.breakage.ticket'].kiosk_create_urgent_breakage({
            'station_id': station.id,
            'production_id': mo.id,
            'breakage_category': 'glass',
            'product_id': prod_glass.id,
            'width_mm': 720.0,
            'height_mm': 1140.0,
            'quantity': 1.0,
            'cause': 'handling',
        })
        self.assertTrue(br_res.get('ok'))
        ticket = self.env['innova.shopfloor.breakage.ticket'].search([('name', '=', br_res['ticket_name'])], limit=1)
        self.assertEqual(ticket.state, 'urgent_recut')
