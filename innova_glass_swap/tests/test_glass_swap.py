# -*- coding: utf-8 -*-
import ast
import os
from odoo.tests.common import TransactionCase


class TestInnovaGlassSwap(TransactionCase):

    def setUp(self):
        super().setUp()
        self.Wizard = self.env['innova.glass.swap.wizard']
        self.glass_4mm = self.env['product.product'].create({
            'name': 'Vidrio Float Incoloro 4mm',
            'default_code': 'VID-FLOAT-4',
            'type': 'product',
            'standard_price': 45.0,
        })
        self.glass_6mm = self.env['product.product'].create({
            'name': 'Vidrio Templado Bronce 6mm',
            'default_code': 'VID-TEMP-6',
            'type': 'product',
            'standard_price': 90.0,
        })
        self.glass_dvh = self.env['product.product'].create({
            'name': 'Cristal DVH 4-9-4 Incoloro',
            'default_code': 'VID-DVH-494',
            'type': 'product',
            'standard_price': 150.0,
        })
        self.glass_lam = self.env['product.product'].create({
            'name': 'Vidrio Laminado 3+3 Seguridad',
            'default_code': 'VID-LAM-33',
            'type': 'product',
            'standard_price': 110.0,
        })
        self.profile = self.env['product.product'].create({
            'name': 'Perfil Marco Aluminio L25',
            'default_code': 'PERF-L25-01',
            'type': 'product',
            'standard_price': 30.0,
        })

    def test_01_glass_detection_and_thickness_extraction(self):
        self.assertTrue(self.Wizard._is_glass_product(self.glass_4mm))
        self.assertTrue(self.Wizard._is_glass_product(self.glass_dvh))
        self.assertFalse(self.Wizard._is_glass_product(self.profile))
        self.assertEqual(self.Wizard._extract_thickness_from_product(self.glass_4mm), 4.0)
        self.assertEqual(self.Wizard._extract_thickness_from_product(self.glass_lam), 6.0)
        self.assertEqual(self.Wizard._extract_thickness_from_product(self.glass_dvh), 17.0)

    def test_02_simple_scheme_swap_simulate_and_revert(self):
        scheme = self.env['product.scheme.design'].create({'name': 'Test Simple <script>'})
        self.env['product.scheme.line'].create({
            'scheme_id': scheme.id,
            'product_id': self.glass_4mm.id,
            'component_type': 'vidrio',
            'glass_thickness_mm': 4.0,
            'calculated_value': 2.0,
        })
        wiz = self.Wizard.create({'scheme_ids': [(6, 0, [scheme.id])]})
        wiz.action_load_all_current_glasses()
        wiz.write({'mass_new_glass_id': self.glass_6mm.id, 'mass_thickness_mm': 6.0})
        wiz.action_assign_mass_to_all()
        wiz.action_simulate_impact()
        self.assertIn('&lt;script&gt;', wiz.impact_html or '')
        self.assertNotIn('<script>', wiz.impact_html or '')

        wiz.action_apply_swap()
        self.assertEqual(scheme.line_ids[:1].product_id, self.glass_6mm)
        log = self.env['innova.glass.swap.log'].search([('scheme_id', '=', scheme.id)], limit=1)
        self.assertTrue(log)
        self.assertFalse(log.is_compound_scheme)

        log.action_revert()
        self.assertEqual(scheme.line_ids[:1].product_id, self.glass_4mm)

    def test_03_compound_scheme_swap_and_revert(self):
        if 'is_compound_design' not in self.env['product.scheme.design']._fields:
            return
        scheme = self.env['product.scheme.design'].create({
            'name': 'Test Ventana Compuesta',
            'is_compound_design': True,
            'default_glass_product_id': self.glass_4mm.id,
        })
        if 'innova.scheme.cell' in self.env:
            cell = self.env['innova.scheme.cell'].create({
                'scheme_design_id': scheme.id,
                'glass_product_id': self.glass_4mm.id,
                'width_mm': 1000.0,
                'height_mm': 1000.0,
            })
        else:
            cell = False
        self.env['product.scheme.line'].create({
            'scheme_id': scheme.id,
            'product_id': self.glass_4mm.id,
            'component_type': 'vidrio',
            'glass_thickness_mm': 4.0,
            'calculated_value': 1.0,
        })

        wiz = self.Wizard.create({'scheme_ids': [(6, 0, [scheme.id])]})
        wiz.action_load_all_current_glasses()
        wiz.write({'mass_new_glass_id': self.glass_6mm.id, 'mass_thickness_mm': 6.0})
        wiz.action_assign_mass_to_all()
        wiz.action_apply_swap()

        self.assertEqual(scheme.default_glass_product_id, self.glass_6mm)
        if cell:
            self.assertEqual(cell.glass_product_id, self.glass_6mm)

        log = self.env['innova.glass.swap.log'].search([('scheme_id', '=', scheme.id)], limit=1)
        self.assertTrue(log.is_compound_scheme)
        log.action_revert()
        self.assertEqual(scheme.default_glass_product_id, self.glass_4mm)
        if cell:
            self.assertEqual(cell.glass_product_id, self.glass_4mm)

    def test_04_manifest_metadata_and_license(self):
        import odoo.addons.innova_glass_swap as mod
        root = os.path.dirname(mod.__file__)
        with open(os.path.join(root, '__manifest__.py'), encoding='utf-8') as fh:
            manifest = ast.literal_eval(fh.read())
        self.assertEqual(manifest.get('version'), '17.0.2.0.0')
        self.assertEqual(manifest.get('license'), 'LGPL-3')
