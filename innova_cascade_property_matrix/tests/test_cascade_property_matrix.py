# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaCascadePropertyMatrix(TransactionCase):

    def setUp(self):
        super().setUp()
        self.env['innova.property.cascade.rule']._ensure_default_cascade_rules()
        self.env['innova.glazing.bead.rule']._ensure_default_glazing_bead_rules()
        self.serie = self.env['product.serie'].create({
            'name': 'Serie Módena Cascada Test',
            'code': 'MOD-CSC',
            'glazing_channel_depth_mm': 24.0,
            'compressed_gasket_thickness_mm': 3.0,
        })

    def test_01_dvh_mode_cascades_sash_profiles_bead_and_wedge_gasket(self):
        old_zoc = self.env['product.product'].create({'name': 'Zócalo Vidrio Simple', 'type': 'product'})
        piece_zoc = self.env['innova.piece'].create({'name': 'Zócalo / Cabezal de Hoja'})

        scheme = self.env['product.scheme.design'].create({
            'name': 'Corrediza Cascada DVH Test',
            'serie_id': self.serie.id,
            'opening_type': 'corrediza',
            'width_std': 1500.0,
            'height_std': 1200.0,
            'auto_cascade_profiles': True,
            'glazing_spec_mode': 'dvh',
            'effective_glass_thickness_mm': 24.0,
            'auto_glazing_beads': True,
            'line_ids': [
                (0, 0, {
                    'product_id': old_zoc.id,
                    'component_type': 'perfil',
                    'piece_id': piece_zoc.id,
                    'formula': 'W / 2',
                    'multiplier': 4,
                }),
            ],
        })
        scheme.action_apply_property_cascade()

        # Verify subordinate sash profile was automatically replaced with DVH wide-channel profile
        zoc_line = scheme.line_ids.filtered(lambda l: l.piece_id == piece_zoc)
        self.assertEqual(zoc_line.product_id.default_code, 'CSC-ZOC-DVH')
        # Verify glazing bead rule GLZ-23-34-DVH was applied automatically
        self.assertEqual(scheme.applied_glazing_rule_id.code, 'GLZ-23-34-DVH')

    def test_02_door_without_threshold_cascades_lock_and_hinges(self):
        door = self.env['product.scheme.design'].create({
            'name': 'Puerta Batiente Cascada Test',
            'serie_id': self.serie.id,
            'opening_type': 'batiente',
            'has_bottom_threshold': False,
            'width_std': 900.0,
            'height_std': 2100.0,
            'auto_cascade_profiles': True,
        })
        door.action_apply_property_cascade()

        codes = set(door.line_ids.mapped('product_id.default_code'))
        self.assertIn('CSC-ZOC-PTA', codes)
        self.assertIn('CSC-CERR-PTA', codes)
        self.assertIn('CSC-BIS-3P', codes)
