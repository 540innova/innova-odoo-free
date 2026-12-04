# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaB2bDealerPortal(TransactionCase):

    def test_01_dealer_pricing_and_factory_order_conversion(self):
        dealer = self.env['res.partner'].create({
            'name': 'Aluminios del Sur SRL',
            'is_company': True,
            'is_innova_b2b_dealer': True,
            'dealer_discount_percent': 20.0,
            'dealer_retail_markup_percent': 30.0,
            'dealer_brand_name': 'AluSur Arquitectónica',
        })
        scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana Corrediza B2B Test',
            'is_sale_variant': True,
            'width_std': 1500.0,
            'height_std': 1200.0,
            'suggested_price': 1000.0,
        })
        quote = self.env['innova.dealer.quote'].create({
            'dealer_partner_id': dealer.id,
            'end_customer_name': 'Constructora Horizonte',
            'project_reference': 'Torre Sur Piso 4',
        })
        line = self.env['innova.dealer.quote.line'].create({
            'dealer_quote_id': quote.id,
            'item_code': 'V-01',
            'scheme_design_id': scheme.id,
            'quantity': 2,
        })

        # Base = 1000 -> 20% discount = 800 net factory -> +30% markup = 1040 retail
        self.assertAlmostEqual(line.factory_net_unit_price, 800.0, places=2)
        self.assertAlmostEqual(line.factory_net_subtotal, 1600.0, places=2)
        self.assertAlmostEqual(line.end_customer_unit_price, 1040.0, places=2)
        self.assertAlmostEqual(line.end_customer_subtotal, 2080.0, places=2)

        so = quote.action_submit_to_factory_order()
        self.assertEqual(quote.state, 'ordered')
        self.assertEqual(so.partner_id, dealer)
        self.assertAlmostEqual(so.order_line[0].price_unit, 800.0, places=2)
