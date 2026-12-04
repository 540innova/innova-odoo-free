# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import json
import os
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaInteractive3dViewer(TransactionCase):

    def test_01_3d_geometry_json_serialization_for_sliding_door_and_dvh_compound(self):
        serie = self.env['product.serie'].create({
            'name': 'Serie L25 3D Test',
            'code': 'L25-3D',
            'frame_thickness': 45.0,
            'profile_depth': 75.0,
            'overlap_mm': 25.0,
        })
        color = self.env['innova.color'].create({
            'name': 'Negro Mate 3D',
            'hex_value': '#111827',
        })

        # 1. Sliding 2-leaf window
        win = self.env['product.scheme.design'].create({
            'name': 'Corrediza 3D Test',
            'serie_id': serie.id,
            'innova_color_id': color.id,
            'width_std': 1600.0,
            'height_std': 1300.0,
            'leaf_count': 2,
            'opening_type': 'corrediza',
            'opening_dir': 'slide_all',
            'has_bottom_threshold': True,
        })
        data_win = json.loads(win.geometry_3d_json)
        self.assertEqual(data_win['width_mm'], 1600.0)
        self.assertEqual(data_win['color_hex'], '#111827')
        self.assertEqual(data_win['cells'][0]['opening_type'], 'corrediza')
        self.assertEqual(data_win['cells'][0]['leaf_count'], 2)

        # 2. Compound multi-cell with DVH 3-layer cell
        comp_dvh = self.env['innova.dvh.composition'].search([], limit=1)
        compound = self.env['product.scheme.design'].create({
            'name': 'Multicelda DVH 3D Test',
            'serie_id': serie.id,
            'is_compound_design': True,
            'width_std': 2000.0,
            'height_std': 1800.0,
        })
        self.env['innova.scheme.cell'].create({
            'scheme_design_id': compound.id,
            'row_index': 1,
            'col_index': 1,
            'width_mm': 2000.0,
            'height_mm': 1800.0,
            'cell_type': 'casement_left',
            'sub_leaf_count': 1,
            'is_dvh_composite': True,
            'dvh_composition_id': comp_dvh.id if comp_dvh else False,
            'dvh_outer_thickness_mm': 6.0,
            'dvh_air_gap_mm': 12.0,
            'dvh_inner_thickness_mm': 6.0,
        })
        data_comp = json.loads(compound.geometry_3d_json)
        self.assertTrue(data_comp['cells'][0]['is_dvh'])
        self.assertEqual(data_comp['cells'][0]['glass_gap_mm'], 12.0)

    def test_02_save_3d_snapshot_and_offline_local_assets(self):
        scheme = self.env['product.scheme.design'].create({
            'name': 'Snapshot 3D Test',
            'width_std': 1200.0,
            'height_std': 1200.0,
        })
        # 1x1 transparent PNG base64
        tiny_png_b64 = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
        scheme.action_save_3d_snapshot(tiny_png_b64)
        self.assertTrue(scheme.snapshot_3d_png)

        mod_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for rel_asset in (
            'static/lib/three/innova_cad3d_engine.js',
            'static/src/js/innova_3d_viewer.js',
            'static/src/xml/innova_3d_viewer.xml',
            'static/src/scss/innova_3d_viewer.scss',
        ):
            full_p = os.path.join(mod_root, rel_asset)
            self.assertTrue(os.path.isfile(full_p), f"Missing offline asset {rel_asset}")
            content = open(full_p, encoding='utf-8').read()
            self.assertNotIn('https://', content)
            self.assertNotIn('http://', content)
