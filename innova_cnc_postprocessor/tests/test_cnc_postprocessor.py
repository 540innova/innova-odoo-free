# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
import xml.etree.ElementTree as ET
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaCncPostprocessor(TransactionCase):

    def setUp(self):
        super().setUp()
        self.env['innova.cnc.machine.profile']._ensure_default_cnc_machines()
        self.partner = self.env['res.partner'].create({'name': 'Constructora CNC Test'})
        self.serie = self.env['product.serie'].create({
            'name': 'Serie L25 CNC Test',
            'code': 'L25-CNC',
            'bar_length_mm': 6000.0,
            'saw_kerf_mm': 5.0,
            'bar_end_trim_mm': 10.0,
            'min_usable_scrap_mm': 1000.0,
        })
        self.color = self.env['innova.color'].create({'name': 'Negro Anodizado CNC', 'hex_value': '#111111'})
        self.prod_win = self.env['product.product'].create({'name': 'Ventana CNC L25', 'type': 'product'})
        self.prod_prof = self.env['product.product'].create({
            'name': 'Perfil Marco L25',
            'default_code': 'ALU-L25-001',
            'type': 'product',
        })
        self.scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana V-01 CNC',
            'code': 'V-01',
            'serie_id': self.serie.id,
            'innova_color_id': self.color.id,
            'width_std': 1500.0,
            'height_std': 1200.0,
        })
        self.env['product.scheme.line'].create({
            'scheme_id': self.scheme.id,
            'product_id': self.prod_prof.id,
            'component_type': 'perfil',
            'component_name': 'Marco Horizontal',
            'multiplier': 2,
            'joint_type': 'miter_45',
            'cut_width': 1500.0,
        })
        self.env['product.scheme.line'].create({
            'scheme_id': self.scheme.id,
            'product_id': self.prod_prof.id,
            'component_type': 'perfil',
            'component_name': 'Jamba Vertical',
            'multiplier': 2,
            'joint_type': 'straight_90',
            'cut_width': 1200.0,
        })
        self.sale_order = self.env['sale.order'].create({'partner_id': self.partner.id})
        self.env['sale.order.line'].create({
            'order_id': self.sale_order.id,
            'product_id': self.prod_win.id,
            'product_uom_qty': 2.0,
            'innova_scheme_id': self.scheme.id,
            'innova_location': 'Sala Piso 1',
        })

    def test_01_default_cnc_machines_seeded(self):
        Machine = self.env['innova.cnc.machine.profile']
        for code in ('ELUCAD_XML', 'YILMAZ_CSV', 'EMMEGI_XML', 'FOM_TXT', 'HAFFNER_CSV'):
            self.assertTrue(Machine.search([('code', '=', code)], limit=1), f"Missing machine {code}")

    def test_02_elucad_and_emmegi_xml_export_with_qr_labels(self):
        for m_code, root_tag in (('ELUCAD_XML', 'Job'), ('EMMEGI_XML', 'CuttingList')):
            machine = self.env['innova.cnc.machine.profile'].search([('code', '=', m_code)], limit=1)
            job = self.env['innova.cnc.export.job'].create({
                'machine_id': machine.id,
                'sale_order_id': self.sale_order.id,
            })
            job.action_generate_cnc_export()
            self.assertEqual(job.state, 'exported')
            self.assertEqual(job.cut_count, 8)  # 2 windows * (2 + 2) profiles = 8 cuts
            self.assertTrue(all(job.line_ids.mapped('barcode_qr')))

            xml_str = base64.b64decode(job.output_file).decode('utf-8')
            root = ET.fromstring(xml_str)
            self.assertEqual(root.tag, root_tag)
            self.assertIn('ALU-L25-001', xml_str)
            self.assertIn('45.0', xml_str)
            self.assertIn('90.0', xml_str)
            self.assertIn('ETQ-', xml_str)

    def test_03_yilmaz_fom_haffner_tabular_exports_and_multi_mo(self):
        mo1 = self.env['mrp.production'].create({
            'product_id': self.prod_win.id,
            'product_qty': 1.0,
            'innova_sale_order_id': self.sale_order.id,
            'innova_scheme_id': self.scheme.id,
            'innova_color_id': self.color.id,
            'innova_item_ref': 'V-01',
            'innova_location': 'Dormitorio 1',
        })
        mo2 = self.env['mrp.production'].create({
            'product_id': self.prod_win.id,
            'product_qty': 1.0,
            'innova_sale_order_id': self.sale_order.id,
            'innova_scheme_id': self.scheme.id,
            'innova_color_id': self.color.id,
            'innova_item_ref': 'V-02',
            'innova_location': 'Dormitorio 2',
        })

        for m_code in ('YILMAZ_CSV', 'FOM_TXT', 'HAFFNER_CSV'):
            machine = self.env['innova.cnc.machine.profile'].search([('code', '=', m_code)], limit=1)
            job = self.env['innova.cnc.export.job'].create({
                'machine_id': machine.id,
                'production_ids': [(6, 0, [mo1.id, mo2.id])],
            })
            job.action_generate_cnc_export()
            self.assertEqual(job.cut_count, 8)
            txt = base64.b64decode(job.output_file).decode('utf-8')
            self.assertIn('ALU-L25-001', txt)
            self.assertIn('ETQ-', txt)
