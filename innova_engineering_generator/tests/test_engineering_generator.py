# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaEngineeringGenerator(TransactionCase):

    def test_01_seed_multimarket_series_typologies_and_designs(self):
        seeder = self.env['innova.engineering.catalog.seed.wizard'].create({
            'market_region': 'all',
            'enable_designs_in_sales': True,
            'overwrite_existing': True,
        })
        act = seeder.action_seed_engineering_catalog()
        designs = self.env['product.scheme.design'].search(act['domain'])
        self.assertEqual(len(designs), 26)
        self.assertEqual(len(designs.filtered(lambda d: d.market_region == 'bolivia_latam')), 12)
        self.assertEqual(len(designs.filtered(lambda d: d.market_region == 'europe_en')), 6)
        self.assertEqual(len(designs.filtered(lambda d: d.market_region == 'north_america_nfrc')), 4)
        self.assertEqual(len(designs.filtered(lambda d: d.market_region == 'global_facade')), 4)
        self.assertTrue(all(designs.mapped('is_available_in_sales')))

    def test_02_guided_generator_creates_scheme_with_ast_breakdown(self):
        gen = self.env['innova.engineering.design.generator'].create({
            'name': 'Ventana Corrediza L25 Test',
            'width_std': 1600.0,
            'height_std': 1300.0,
            'leaf_count': 2,
            'opening_type': 'corrediza',
            'glass_thickness_mm': 6.0,
            'enable_in_sales': True,
        })
        self.assertIn('<svg', str(gen.live_svg_preview))
        self.assertGreater(gen.kpi_glass_m2, 0.0)
        self.assertGreater(gen.kpi_profile_meters, 0.0)

        act = gen.action_generate_design()
        design = self.env['product.scheme.design'].browse(act['res_id'])
        self.assertTrue(design.exists())
        self.assertTrue(design.is_available_in_sales)
        self.assertEqual(design.width_std, 1600.0)
        self.assertGreaterEqual(len(design.line_ids), 4)

    def test_03_nlp_semantic_parser(self):
        self.env['product.scheme.design']._ensure_multimarket_engineering_catalog()
        gen = self.env['innova.engineering.design.generator'].create({
            'nlp_description': 'Ventana corrediza L25 de 1800x1500 mm de 2 hojas con vidrio templado 6mm',
            'save_to_ai_knowledge': True,
        })
        gen.action_parse_nlp_description()
        self.assertEqual(gen.serie_id.code, 'L25')
        self.assertEqual(gen.width_std, 1800.0)
        self.assertEqual(gen.height_std, 1500.0)
        self.assertEqual(gen.leaf_count, 2)
        self.assertEqual(gen.opening_type, 'corrediza')
        self.assertEqual(gen.glass_thickness_mm, 6.0)

    def test_04_glazing_channel_and_weight_validations(self):
        self.env['product.scheme.design']._ensure_multimarket_engineering_catalog()
        serie_l20 = self.env['product.serie'].search([('code', '=', 'L20')], limit=1)
        # L20 has glazing_channel_depth_mm = 16 mm; 12 mm glass + 2*3 mm gasket = 18 mm > 16 mm
        gen = self.env['innova.engineering.design.generator'].create({
            'name': 'Prueba Canaleta Insuficiente',
            'serie_id': serie_l20.id,
            'width_std': 1500.0,
            'height_std': 2200.0,
            'leaf_count': 1,
            'opening_type': 'batiente',
            'glass_thickness_mm': 12.0,
        })
        self.assertTrue(gen.has_engineering_warnings)
        self.assertIn('canaleta', gen.engineering_warnings.lower())
        self.assertIn('60 kg', gen.engineering_warnings)
