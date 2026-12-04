# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaWorkshopLabels(TransactionCase):

    def setUp(self):
        super().setUp()
        self.partner = self.env['res.partner'].create({'name': 'Cliente Taller Etiquetas'})
        self.serie = self.env['product.serie'].create({'name': 'Serie L25 Test'})
        self.color = self.env['innova.color'].create({'name': 'Bronce Anodizado Test'})
        self.prod_window = self.env['product.product'].create({'name': 'Ventana L25 Test', 'type': 'product'})
        self.prod_profile = self.env['product.product'].create({'name': 'Perfil Jamba L25', 'type': 'product'})
        self.prod_glass = self.env['product.product'].create({'name': 'Vidrio Templado 6mm', 'type': 'product'})

        self.scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana Corrediza V-01',
            'code': 'V-01',
            'serie_id': self.serie.id,
            'innova_color_id': self.color.id,
            'width_std': 1500.0,
            'height_std': 1200.0,
        })
        # 2 jambs per window (multiplier=2)
        self.env['product.scheme.line'].create({
            'scheme_id': self.scheme.id,
            'product_id': self.prod_profile.id,
            'component_type': 'perfil',
            'component_name': 'Jamba Lateral',
            'multiplier': 2,
            'joint_type': 'miter_45',
            'cut_width': 1190.0,
        })
        # 1 glass pane per window (multiplier=1)
        self.env['product.scheme.line'].create({
            'scheme_id': self.scheme.id,
            'product_id': self.prod_glass.id,
            'component_type': 'vidrio',
            'component_name': 'Hoja Vidrio 6mm',
            'multiplier': 1,
            'cut_width': 720.0,
            'cut_height': 1110.0,
            'glass_thickness_mm': 6.0,
        })

        self.sale_order = self.env['sale.order'].create({'partner_id': self.partner.id})
        self.env['sale.order.line'].create({
            'order_id': self.sale_order.id,
            'product_id': self.prod_window.id,
            'product_uom_qty': 3.0,  # 3 windows
            'innova_scheme_id': self.scheme.id,
        })

    def test_01_batch_expansion_profiles_glass_units(self):
        # 3 windows: 3*2=6 profile labels + 3*1=3 glass labels + 3 unit labels = 12 labels
        wiz = self.env['innova.label.generate.wizard'].create({
            'sale_order_id': self.sale_order.id,
            'include_profiles': True,
            'include_glass': True,
            'include_units': True,
            'paper_format_type': 'thermal_100x50',
        })
        act = wiz.action_generate_and_open_batch()
        batch = self.env['innova.label.batch'].browse(act['res_id'])
        self.assertTrue(batch.name.startswith('ETQ-'))
        self.assertEqual(batch.total_labels, 12)
        self.assertEqual(batch.profile_count, 6)
        self.assertEqual(batch.glass_count, 3)
        self.assertEqual(batch.unit_count, 3)
        self.assertEqual(self.sale_order.workshop_label_count, 12)

        first_prof = batch.label_ids.filtered(lambda l: l.label_category == 'profile')[0]
        self.assertEqual(first_prof.cut_angle_display, '45° / 45° (Inglete)')
        self.assertEqual(first_prof.dimensions_text, '1190 mm')

    def test_02_selective_reprint_and_station_progression(self):
        wiz = self.env['innova.label.generate.wizard'].create({
            'sale_order_id': self.sale_order.id,
            'include_profiles': False,
            'include_glass': True,
            'include_units': False,
        })
        act = wiz.action_generate_and_open_batch()
        batch = self.env['innova.label.batch'].browse(act['res_id'])
        self.assertEqual(batch.total_labels, 3)

        # Reprint only 1 damaged glass label
        lbl_one = batch.label_ids[0]
        lbl_one.action_reprint_selected()
        self.assertEqual(lbl_one.print_count, 1)
        self.assertEqual(lbl_one.workshop_state, 'printed')
        self.assertEqual(batch.label_ids[1].print_count, 0)

        # Advance workshop stations
        lbl_one.action_mark_cut()
        self.assertEqual(lbl_one.workshop_state, 'cut')
        lbl_one.action_mark_assembled()
        self.assertEqual(lbl_one.workshop_state, 'assembled')
        lbl_one.action_mark_dispatched()
        self.assertEqual(lbl_one.workshop_state, 'dispatched')
