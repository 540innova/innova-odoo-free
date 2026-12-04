# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaQuoteLayoutMulticurrency(TransactionCase):

    def setUp(self):
        super().setUp()
        self.partner = self.env['res.partner'].create({'name': 'Constructora Cliente PDF Test'})
        self.usd = self.env['res.currency'].search([('name', '=', 'USD')], limit=1)
        if not self.usd:
            self.usd = self.env['res.currency'].create({'name': 'USD', 'symbol': '$'})

        self.serie = self.env['product.serie'].create({'name': 'Serie Módena PDF Test', 'code': 'MOD-PDF'})
        self.scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana Corrediza PDF Test',
            'code': 'VC1',
            'serie_id': self.serie.id,
            'opening_type': 'corrediza',
            'width_std': 1500.0,
            'height_std': 1200.0,
            'leaf_count': 2,
        })
        self.scheme.action_enable_for_sales()

        self.so = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'innova_secondary_currency_id': self.usd.id,
            'innova_use_custom_fx': True,
            'innova_secondary_fx_rate': 6.96,
        })
        self.env['sale.order.line'].create({
            'order_id': self.so.id,
            'product_id': self.scheme.product_id.id,
            'product_uom_qty': 2.0,
            'price_unit': 696.0,
            'innova_scheme_id': self.scheme.id,
        })

    def test_01_runtime_multicurrency_footer_calculation(self):
        fx_summary = self.so._get_innova_quote_multicurrency_summary()
        self.assertTrue(fx_summary)
        usd_entry = fx_summary[0]
        self.assertEqual(usd_entry['currency_name'], 'USD')
        self.assertEqual(usd_entry['rate_display'], '6.96')

    def test_02_render_qweb_pdf_for_all_3_layouts(self):
        report = self.env.ref('innova_reporte_cotizacion_pro.action_report_innova_quote_pro')
        for style in ('modern', 'formal', 'traditional'):
            self.so.innova_quote_layout_style = style
            pdf_bytes, _fmt = report._render_qweb_pdf(report.id, res_ids=self.so.ids)
            self.assertTrue(pdf_bytes)
            self.assertTrue(pdf_bytes.startswith(b'%PDF'))
