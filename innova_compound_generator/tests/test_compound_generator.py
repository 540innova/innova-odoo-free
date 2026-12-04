# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaCompoundGenerator(TransactionCase):

    def test_01_seed_all_60_multimarket_templates(self):
        seeder = self.env['innova.compound.catalog.seed.wizard'].create({
            'market_region': 'all',
            'overwrite_existing': True,
        })
        act = seeder.action_seed_market_templates()
        tpls = self.env['innova.compound.template'].search(act['domain'])
        self.assertEqual(len(tpls), 60)
        self.assertEqual(len(tpls.filtered(lambda t: t.market_region == 'bolivia_latam')), 22)
        self.assertEqual(len(tpls.filtered(lambda t: t.market_region == 'europe_en')), 14)
        self.assertEqual(len(tpls.filtered(lambda t: t.market_region == 'north_america_nfrc')), 12)
        self.assertEqual(len(tpls.filtered(lambda t: t.market_region == 'global_facade')), 12)

    def test_02_bidirectional_line_editing_and_normalization(self):
        gen = self.env['innova.compound.template.generator'].create({
            'name': 'Ventana Editable Test',
            'total_width_mm': 2400.0,
            'total_height_mm': 1800.0,
            'num_columns': 3,
            'has_top_transom': True,
        })
        self.assertEqual(len(gen.line_ids), 6)
        self.assertIn('<svg', str(gen.live_svg_preview))
        self.assertGreater(gen.kpi_glass_m2, 0.0)

        # Modify a single cell's width_ratio manually -> triggers warning, then normalize back to 100%
        row1_line = gen.line_ids.filtered(lambda l: l.row_index == 1)[0]
        row1_line.width_ratio = 70.0
        self.assertTrue(gen.has_engineering_warnings)
        gen.action_normalize_generator_ratios()

        rows = {}
        for l in gen.line_ids:
            rows.setdefault(l.row_index, []).append(l)
        for rk, lines in rows.items():
            self.assertAlmostEqual(sum(lines.mapped('width_ratio')), 100.0, places=2)

    def test_03_constructive_engineering_validations(self):
        # 1. Dimensional range constraint
        with self.assertRaises(ValidationError):
            self.env['innova.compound.template.generator'].create({
                'name': 'Invalida Muy Pequeña',
                'total_width_mm': 150.0,
                'total_height_mm': 1200.0,
            })

        # 2. Heavy glass leaf (> 60 kg hinged) & aspect ratio warning
        heavy_glass = self.env['product.product'].create({
            'name': 'Vidrio Laminado 5+5 10mm Test',
            'default_code': 'VID-5+5',
            'type': 'product',
        })
        ct_bat = self.env['innova.scheme.cell.type'].search([('code', '=', 'batiente_izq')], limit=1)
        gen = self.env['innova.compound.template.generator'].create({
            'name': 'Hoja Pesada Batiente Test',
            'total_width_mm': 1800.0,
            'total_height_mm': 1600.0,
            'num_columns': 1,
            'has_top_transom': False,
            'main_cell_type_id': ct_bat.id,
            'default_glass_product_id': heavy_glass.id,
        })
        self.assertTrue(gen.has_engineering_warnings)
        self.assertIn('60 kg', gen.engineering_warnings)

    def test_04_nlp_parser_and_scheme_instantiation(self):
        gen = self.env['innova.compound.template.generator'].create({
            'nlp_description': 'Mampara corrediza de 4 hojas de 3600x2400 mm con banderola superior de 450 mm y centro amplio',
            'save_to_ai_knowledge': True,
        })
        gen.action_parse_nlp_description()
        self.assertEqual(gen.total_width_mm, 3600.0)
        self.assertEqual(gen.total_height_mm, 2400.0)
        self.assertEqual(gen.main_cell_type_id.code, 'corrediza_4h')

        s_act = gen.action_generate_template_and_design()
        scheme = self.env['product.scheme.design'].browse(s_act['res_id'])
        self.assertTrue(scheme.is_compound_design)
        self.assertGreaterEqual(len(scheme.cell_ids), 1)
