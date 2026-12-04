# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaParametricMachining(TransactionCase):

    def setUp(self):
        super().setUp()
        self.env['innova.machining.rule']._ensure_default_machining_rules()

    def test_01_default_machining_rules_seeded(self):
        Rule = self.env['innova.machining.rule']
        for code in ('LOCK_BOX', 'DRAIN_SLOTS', 'MEETING_NOTCH', 'HINGE_POCKETS', 'SLIDE_LATCH', 'PROJ_ARM_SLOT'):
            self.assertTrue(Rule.search([('code', '=', code)], limit=1), f"Missing rule {code}")

    def test_02_hinged_door_parametric_coordinates_and_wc_mecanizado_pdf(self):
        serie = self.env['product.serie'].create({'name': 'Serie L30 Mecanizado Test', 'code': 'L30-MEC'})
        prod_door = self.env['product.product'].create({'name': 'Puerta L30 Mecanizado', 'type': 'product'})
        prod_prof = self.env['product.product'].create({
            'name': 'Perfil L30 Mecanizado',
            'default_code': 'ALU-L30-MEC',
            'type': 'product',
        })

        piece_sash = self.env['innova.piece'].create({'name': 'Parante Lateral de Hoja'})
        piece_jamb = self.env['innova.piece'].create({'name': 'Jamba Lateral Marco'})
        piece_bot = self.env['innova.piece'].create({'name': 'Marco Inferior (Riel / Umbral)'})

        scheme = self.env['product.scheme.design'].create({
            'name': 'Puerta Batiente 950x2150 Mecanizado',
            'serie_id': serie.id,
            'opening_type': 'batiente',
            'width_std': 950.0,
            'height_std': 2150.0,
            'leaf_count': 1,
        })
        self.env['product.scheme.line'].create([
            {
                'scheme_id': scheme.id,
                'product_id': prod_prof.id,
                'component_type': 'perfil',
                'piece_id': piece_sash.id,
                'cut_width': 2150.0,
            },
            {
                'scheme_id': scheme.id,
                'product_id': prod_prof.id,
                'component_type': 'perfil',
                'piece_id': piece_jamb.id,
                'cut_width': 2150.0,
            },
            {
                'scheme_id': scheme.id,
                'product_id': prod_prof.id,
                'component_type': 'perfil',
                'piece_id': piece_bot.id,
                'cut_width': 950.0,
            },
        ])

        wc_mec = self.env['mrp.workcenter'].search([('code', '=', 'WC-MECANIZADO')], limit=1)
        if not wc_mec:
            wc_mec = self.env['mrp.workcenter'].create({
                'name': '3. Destaje, Fresado y Mecanizado',
                'code': 'WC-MECANIZADO',
            })

        mo = self.env['mrp.production'].create({
            'product_id': prod_door.id,
            'product_qty': 1.0,
            'innova_scheme_id': scheme.id,
        })
        wo = self.env['mrp.workorder'].create({
            'name': '3. Destaje, Fresado y Mecanizado',
            'production_id': mo.id,
            'workcenter_id': wc_mec.id,
            'product_uom_id': prod_door.uom_id.id,
        })

        wo.action_regenerate_workorder_instructions()

        # Verify resolved coordinates: Lock box at 1050.0 mm, Hinges at 150.0 & 2000.0 mm, Drains at 100.0 & 850.0 mm
        x_coords = sorted(wo.machining_op_ids.mapped('x_position_mm'))
        self.assertIn(1050.0, x_coords)
        self.assertIn(150.0, x_coords)
        self.assertIn(2000.0, x_coords)
        self.assertIn(100.0, x_coords)
        self.assertIn(850.0, x_coords)

        # Verify PDF bytes and HTML instructions contain exact coordinates
        self.assertTrue(wo.innova_worksheet_pdf)
        pdf_raw = base64.b64decode(wo.innova_worksheet_pdf)
        self.assertTrue(pdf_raw.startswith(b'%PDF-1.4'))
        self.assertIn(b'X=1050.0mm', pdf_raw)
        self.assertIn('X = 1050.0 mm', str(wo.innova_instruction_html))
