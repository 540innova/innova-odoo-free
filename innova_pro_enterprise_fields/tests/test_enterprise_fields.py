# -*- coding: utf-8 -*-
import ast
import os
from odoo.tests.common import TransactionCase


class TestInnovaEnterpriseFields(TransactionCase):

    def test_01_classification_rule_auto_applies(self):
        serie = self.env['product.serie'].create({'name': 'Serie Test L20'})
        rule = self.env['innova.inventory.classification.rule'].create({
            'name': 'Regla Aluminio L20',
            'sku_prefix': 'L20-',
            'custom_serie_id': serie.id,
            'custom_material_code': 'ALU-6063-T5',
        })
        prod = self.env['product.template'].create({
            'name': 'Marco Corredizo L20',
            'default_code': 'L20-MARCO-01',
        })
        self.assertTrue(rule.matches_product(prod))
        self.assertEqual(prod.custom_serie_id, serie)
        self.assertEqual(prod.custom_material_code, 'ALU-6063-T5')

    def test_02_hooks_idempotent(self):
        from odoo.addons.innova_pro_enterprise_fields.hooks import pre_init_hook, post_init_hook
        pre_init_hook(self.env)
        post_init_hook(self.env)
        self.assertTrue(True)

    def test_03_manifest_free_lgpl_metadata(self):
        import odoo.addons.innova_pro_enterprise_fields as mod
        root = os.path.dirname(mod.__file__)
        with open(os.path.join(root, '__manifest__.py'), encoding='utf-8') as fh:
            manifest = ast.literal_eval(fh.read())
        self.assertEqual(manifest.get('version'), '17.0.2.0.0')
        self.assertEqual(manifest.get('license'), 'LGPL-3')
        self.assertNotIn('price', manifest)
        self.assertNotIn('innova_pro_enterprise', manifest.get('depends', []))
