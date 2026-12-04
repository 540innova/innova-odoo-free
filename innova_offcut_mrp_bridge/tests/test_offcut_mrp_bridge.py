# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaOffcutMrpBridge(TransactionCase):

    def setUp(self):
        super().setUp()
        self.uom_m = self.env['uom.uom'].search([('name', '=', 'm')], limit=1) or self.env.ref('uom.product_uom_meter')
        self.serie = self.env['product.serie'].create({
            'name': 'Serie L25 Retazos Test',
            'code': 'L25-RET',
            'bar_length_mm': 6000.0,
            'saw_kerf_mm': 5.0,
            'bar_end_trim_mm': 10.0,
            'min_usable_scrap_mm': 1000.0,
        })
        self.color = self.env['innova.color'].create({
            'name': 'Bronce Retazos Test',
            'hex_value': '#5c4033',
        })
        self.prod_win = self.env['product.product'].create({
            'name': 'Ventana Retazos Test',
            'type': 'product',
        })
        self.prod_prof = self.env['product.product'].create({
            'name': 'Perfil Marco L25 Retazos',
            'default_code': 'PROF-RET-01',
            'type': 'product',
            'uom_id': self.uom_m.id,
            'uom_po_id': self.uom_m.id,
        })
        # Scheme cutting 2 pieces of 1800 mm = 3600 mm + 10mm kerf + 20mm trim = 3630 mm used -> 2370 mm usable remnant (>= 1000 mm)
        self.scheme = self.env['product.scheme.design'].create({
            'name': 'Ventana 1800mm Remanente',
            'serie_id': self.serie.id,
            'innova_color_id': self.color.id,
            'width_std': 1800.0,
            'height_std': 1000.0,
        })
        self.env['product.scheme.line'].create({
            'scheme_id': self.scheme.id,
            'product_id': self.prod_prof.id,
            'component_type': 'perfil',
            'component_name': 'Cabezal / Umbral',
            'multiplier': 2,
            'cut_width': 1800.0,
        })

    def test_01_offcut_location_and_mo_done_physical_persistence(self):
        Offcut = self.env['innova.offcut']
        loc = Offcut._get_or_create_offcut_location(self.env.company)
        self.assertEqual(loc.name, 'Retazos')
        self.assertEqual(loc.usage, 'internal')

        mo = self.env['mrp.production'].create({
            'product_id': self.prod_win.id,
            'product_qty': 1.0,
            'innova_scheme_id': self.scheme.id,
            'innova_color_id': self.color.id,
        })
        mo.action_confirm()
        mo.qty_producing = 1.0
        mo.button_mark_done()
        self.assertEqual(mo.state, 'done')

        # Must have generated 1 physical offcut of 2370 mm in WH/Stock/Retazos with stock.lot & stock.quant
        self.assertEqual(len(mo.generated_offcut_ids), 1)
        off = mo.generated_offcut_ids[0]
        self.assertAlmostEqual(off.length_mm, 2370.0, places=1)
        self.assertEqual(off.location_id, loc)
        self.assertEqual(off.color_id, self.color)
        self.assertTrue(off.lot_id)
        self.assertEqual(off.lot_id.name, off.name)

        quants = self.env['stock.quant'].search([
            ('product_id', '=', self.prod_prof.id),
            ('location_id', '=', loc.id),
            ('lot_id', '=', off.lot_id.id),
        ])
        self.assertTrue(quants)
        self.assertAlmostEqual(sum(quants.mapped('quantity')), 2.37, places=2)

    def test_02_ffd_prioritizes_available_offcut_before_new_bar(self):
        Offcut = self.env['innova.offcut']
        loc = Offcut._get_or_create_offcut_location(self.env.company)
        off = Offcut.create({
            'product_id': self.prod_prof.id,
            'color_id': self.color.id,
            'serie_id': self.serie.id,
            'length_mm': 2500.0,
            'location_id': loc.id,
            'state': 'available',
        })
        off._sync_physical_quant_to_offcut_location(bar_len_mm=6000.0)

        # Pack 2 cuts of 1100 mm: total 2200 + 5 + 20 = 2225 mm <= 2500 mm offcut -> must consume the offcut, 0 new bars!
        SaleOrder = self.env['sale.order']
        packed = SaleOrder._pack_profiles_1d_with_offcuts(
            [1100.0, 1100.0],
            product=self.prod_prof,
            color=self.color,
            bar_length=6000.0,
            saw_kerf=5.0,
            bar_trim=10.0,
        )
        self.assertEqual(len(packed), 1)
        self.assertEqual(packed[0]['source_type'], 'offcut')
        self.assertEqual(packed[0]['offcut_id'], off.id)

        # Backward-compatible _pack_profiles_1d signature check
        simple_bars = SaleOrder._pack_profiles_1d([1100.0, 1100.0], product=self.prod_prof, color=self.color)
        self.assertEqual(simple_bars, [[1100.0, 1100.0]])
