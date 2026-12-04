# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaThermalAcousticLab(TransactionCase):

    def test_01_iso_10077_1_and_iso_717_1_calculations(self):
        serie = self.env['product.serie'].create({
            'name': 'Serie RPT Térmica 60',
            'code': 'RPT-60',
            'uf_frame_w_m2k': 2.10,
            'frame_projected_width_mm': 75.0,
            'frame_rw_db': 36.0,
        })
        scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana LEED 1500x1500',
            'serie_id': serie.id,
            'width_std': 1500.0,
            'height_std': 1500.0,
            'leaf_count': 2,
            'glazing_spec_mode': 'dvh',
            'override_thermal_acoustic': True,
            'effective_uf_w_m2k': 2.10,
            'effective_ug_w_m2k': 1.20,
            'effective_psi_w_mk': 0.040,
            'target_max_uw': 2.00,
            'target_min_rw': 33.0,
        })

        # Verify exact ISO 10077-1 formula
        expected_uw = round(
            (scheme.glass_area_ag_m2 * 1.20 + scheme.frame_area_af_m2 * 2.10 + scheme.glass_edge_perimeter_lg_m * 0.040)
            / (scheme.glass_area_ag_m2 + scheme.frame_area_af_m2),
            2,
        )
        self.assertAlmostEqual(scheme.uw_window_w_m2k, expected_uw, places=2)
        self.assertAlmostEqual(scheme.uw_nfrc_btu, round(expected_uw * 0.17611, 3), places=3)
        self.assertIn(scheme.energy_efficiency_class, ('A+', 'A'))
        self.assertEqual(scheme.thermal_compliance_status, 'pass')
        self.assertGreaterEqual(scheme.rw_window_db, 33.0)
        self.assertEqual(scheme.acoustic_compliance_status, 'pass')
