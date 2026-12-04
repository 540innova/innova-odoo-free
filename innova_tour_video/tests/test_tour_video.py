# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaTourVideo(TransactionCase):

    def test_01_e2e_script_flow_and_srt_generation(self):
        preset = self.env['innova.tour.voice.preset'].search([], limit=1)
        self.assertTrue(preset)

        proj = self.env['innova.tour.video.project'].create({
            'name': 'Test Automatizado Flujo Completo 540 Innova',
            'voice_preset_id': preset.id,
            'enable_subtitles': True,
            'subtitle_font_size': 26,
            'subtitle_position': 'bottom',
        })
        self.assertEqual(len(proj.scene_ids), 5)

        proj.action_execute_erp_end_to_end_flow()
        self.assertTrue(proj.scheme_design_id)
        self.assertTrue(proj.sale_order_id)
        self.assertEqual(proj.sale_order_id.state, 'sale')
        self.assertTrue(proj.purchase_order_id)
        self.assertTrue(proj.production_id)

        srt = proj._build_subtitles_srt_content([
            (0.0, 5.0, 'Diseño paramétrico de carpintería en 540 Innova Pro.'),
            (5.0, 10.0, 'Aprobación de cotización, compras y fabricación MRP.'),
        ])
        self.assertIn('00:00:00,000 --> 00:00:04,950', srt)
        self.assertIn('Diseño paramétrico de carpintería', srt)
