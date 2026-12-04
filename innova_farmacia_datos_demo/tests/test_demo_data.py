# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestFarmaciaDatosDemo(TransactionCase):

    def test_01_demo_products_in_pos_and_stock(self):
        products = self.env['product.product'].search([
            ('default_code', '=like', 'FAR-%'),
            ('is_pharmaceutical', '=', True),
        ])
        self.assertGreaterEqual(len(products), 16, 'Deben existir los 16 productos farmacéuticos demo.')
        self.assertTrue(all(p.available_in_pos for p in products), 'Todos los productos deben reflejarse en el POS.')
        self.assertTrue(all(p.qty_available > 0 for p in products), 'Todos los productos deben tener inventario cargado.')

    def test_02_demo_invoices_payments_refunds_and_entries(self):
        Move = self.env['account.move']
        self.assertTrue(Move.search([('move_type', '=', 'in_invoice'), ('state', '=', 'posted')], limit=1))
        self.assertTrue(Move.search([('move_type', '=', 'out_invoice'), ('state', '=', 'posted')], limit=1))
        self.assertTrue(Move.search([('move_type', '=', 'out_refund'), ('state', '=', 'posted')], limit=1))
        self.assertTrue(Move.search([('move_type', '=', 'entry'), ('state', '=', 'posted')], limit=1))
        self.assertTrue(self.env['account.payment'].search([('state', '=', 'posted')], limit=1))
