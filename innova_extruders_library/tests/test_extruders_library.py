# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaExtrudersLibrary(TransactionCase):

    def test_01_all_5_extruder_brands_and_die_matrices_loaded(self):
        Brand = self.env['innova.extruder.brand']
        Brand._ensure_extruders_master_data()
        for bcode in ('aluar', 'hydro', 'tecnoperfiles', 'rehau', 'andina_facade'):
            brand = Brand.search([('code', '=', bcode)], limit=1)
            self.assertTrue(brand, f"Missing brand {bcode}")
            self.assertGreaterEqual(brand.profile_count, 7)

    def test_02_selective_country_install_creates_series_products_inertia_and_designs(self):
        wiz = self.env['innova.extruder.install.wizard'].create({
            'country_code': 'BO',
            'install_aluar': True,
            'install_hydro': True,
            'install_tecnoperfiles': True,
            'install_rehau': True,
            'install_andina_facade': True,
            'cost_per_kg_alu': 40.0,
            'cost_per_kg_pvc': 28.0,
            'generate_typologies_and_designs': True,
        })
        wiz.action_install_extruders_library()

        # Verify Aluar Módena, Hydro Rotonda 640, Hydro HA62, Rehau Synego & Andina Piel de Vidrio
        for scode in ('ALUAR-MOD', 'ALUAR-A30', 'HYDRO-R640', 'HYDRO-HA62', 'TECNO-JUMBO', 'REHAU-SYNEGO', 'AND-PV50'):
            s_rec = self.env['product.serie'].search([('code', '=', scode)], limit=1)
            self.assertTrue(s_rec, f"Serie {scode} not created")
            d_rec = self.env['product.scheme.design'].search([('code', '=', f"DSN-{scode}")], limit=1)
            self.assertTrue(d_rec, f"Master design DSN-{scode} not created")
            self.assertTrue(d_rec.is_available_in_sales)

        # Verify Piel de Vidrio column 150mm has Ix = 440.0 cm^4 on product.template
        pv_col = self.env['product.template'].search([('default_code', '=', 'PV50-COL150')], limit=1)
        self.assertTrue(pv_col)
        self.assertTrue(pv_col.is_structural_profile)
        self.assertAlmostEqual(pv_col.moment_of_inertia_ix_cm4, 440.0, places=1)

        # Idempotency check: re-running must not duplicate series or products
        count_series_before = self.env['product.serie'].search_count([])
        count_prods_before = self.env['product.template'].search_count([])
        wiz.action_install_extruders_library()
        self.assertEqual(self.env['product.serie'].search_count([]), count_series_before)
        self.assertEqual(self.env['product.template'].search_count([]), count_prods_before)
