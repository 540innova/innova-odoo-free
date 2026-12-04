# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase, tagged
from odoo.exceptions import ValidationError, UserError
from datetime import date


@tagged('post_install', '-at_install')
class TestProductoMarca(TransactionCase):

    def setUp(self):
        super().setUp()
        self.Brand = self.env['innova.product.brand']
        self.brand = self.Brand.create({
            'name': 'Marca Test', 'code': 'MT',
            'manufacturer': 'Fabricante Test',
            'warranty_months': 24})
        self.brand2 = self.Brand.create({'name': 'Marca Test 2'})
        self.product = self.env['product.product'].create({
            'name': 'Producto Marca', 'type': 'product',
            'list_price': 100.0, 'standard_price': 60.0})
        self.partner = self.env['res.partner'].create({'name': 'Cliente Marca'})
        self.location = self.env['stock.location'].search(
            [('usage', '=', 'internal')], limit=1)

    def test_brand_create_and_code_unique(self):
        self.assertTrue(self.brand.id)
        with self.assertRaises(ValidationError):
            self.Brand.create({'name': 'Otra', 'code': 'MT'})

    def test_name_unique(self):
        with self.assertRaises(ValidationError):
            self.Brand.create({'name': 'Marca Test'})

    def test_product_count(self):
        self.product.product_tmpl_id.innova_brand_id = self.brand.id
        self.brand.invalidate_recordset()
        self.assertEqual(self.brand.product_count, 1)

    def test_assign_brand_to_product(self):
        self.product.product_tmpl_id.innova_brand_id = self.brand.id
        self.assertEqual(self.product.innova_brand_id.id, self.brand.id)

    def test_sale_line_related_brand(self):
        self.product.product_tmpl_id.innova_brand_id = self.brand.id
        so = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {
                'product_id': self.product.id,
                'product_uom_qty': 2, 'price_unit': 100.0})]})
        self.assertEqual(so.order_line.innova_brand_id.id, self.brand.id)

    def test_account_move_line_stored_brand(self):
        self.product.product_tmpl_id.innova_brand_id = self.brand.id
        inv = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.partner.id,
            'invoice_date': date.today(),
            'invoice_line_ids': [(0, 0, {
                'product_id': self.product.id,
                'quantity': 1, 'price_unit': 100.0})]})
        self.assertEqual(
            inv.invoice_line_ids.innova_brand_id.id, self.brand.id)

    def test_stock_move_related_brand(self):
        self.product.product_tmpl_id.innova_brand_id = self.brand.id
        move = self.env['stock.move'].create({
            'name': 'M', 'product_id': self.product.id,
            'product_uom_qty': 3, 'product_uom': self.product.uom_id.id,
            'location_id': self.env.ref('stock.stock_location_suppliers').id,
            'location_dest_id': self.location.id})
        self.assertEqual(move.innova_brand_id.id, self.brand.id)

    def test_purchase_line_related_brand(self):
        self.product.product_tmpl_id.innova_brand_id = self.brand.id
        po = self.env['purchase.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {
                'product_id': self.product.id,
                'product_qty': 5, 'price_unit': 60.0})]})
        self.assertEqual(po.order_line.innova_brand_id.id, self.brand.id)

    def test_assign_wizard_massive(self):
        p2 = self.env['product.product'].create({'name': 'Producto Sin Marca'})
        wiz = self.env['innova.brand.assign.wizard'].create({
            'brand_id': self.brand.id,
            'only_unbranded': True,
            'name_contains': 'Producto'})
        self.assertGreaterEqual(wiz.product_count_preview, 1)
        wiz.action_assign()
        self.assertEqual(p2.product_tmpl_id.innova_brand_id.id, self.brand.id)

    def test_assign_wizard_invalid_domain(self):
        wiz = self.env['innova.brand.assign.wizard'].create({
            'brand_id': self.brand.id,
            'filter_domain': '[((('})
        with self.assertRaises(UserError):
            wiz.action_assign()

    def test_inventory_rows_and_totals(self):
        self.product.product_tmpl_id.innova_brand_id = self.brand.id
        rows = self.brand.get_inventory_rows()
        self.assertEqual(len(rows), 1)
        totals = self.brand.get_inventory_totals()
        self.assertIn('qty', totals)
        self.assertIn('value', totals)

    def test_sales_report_rows(self):
        self.product.product_tmpl_id.innova_brand_id = self.brand.id
        inv = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.partner.id,
            'invoice_date': date.today(),
            'invoice_line_ids': [(0, 0, {
                'product_id': self.product.id,
                'quantity': 4, 'price_unit': 100.0})]})
        inv.action_post()
        wiz = self.env['innova.brand.report.wizard'].create({
            'date_from': date.today(), 'date_to': date.today()})
        rows = wiz.get_rows()
        self.assertTrue(any(r['brand'].id == self.brand.id for r in rows))
        totals = wiz.get_totals()
        self.assertAlmostEqual(totals['untaxed'], 400.0, places=2)

    def test_action_view_products(self):
        action = self.brand.action_view_products()
        self.assertEqual(action['res_model'], 'product.template')
        self.assertEqual(action['domain'], [('innova_brand_id', '=', self.brand.id)])

    def test_chatter_and_company_field(self):
        self.assertTrue(hasattr(self.brand, 'message_ids'))
        self.assertIn('company_id', self.brand._fields)

    def test_hooks_idempotent(self):
        from odoo.addons.innova_producto_marca.hooks import pre_init_hook, post_init_hook
        pre_init_hook(self.env)
        post_init_hook(self.env)
        self.assertTrue(True)

    def test_manifest_lgpl_metadata(self):
        import ast as _ast
        import os as _os
        import odoo.addons.innova_producto_marca as mod
        root = _os.path.dirname(mod.__file__)
        with open(_os.path.join(root, '__manifest__.py'), encoding='utf-8') as fh:
            manifest = _ast.literal_eval(fh.read())
        self.assertEqual(manifest.get('version'), '17.0.2.0.0')
        self.assertEqual(manifest.get('license'), 'LGPL-3')
        self.assertIsInstance(manifest.get('maintainer'), str)
        self.assertNotIn('innova_pro_enterprise', manifest.get('depends', []))
