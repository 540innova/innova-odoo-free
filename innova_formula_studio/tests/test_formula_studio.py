# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase


class TestInnovaFormulaStudio(TransactionCase):
    def test_parametric_eval_and_simulator(self):
        wiz = self.env['innova.formula.studio.wizard'].create({
            'formula_name': 'Hoja Corrediza Prueba',
            'component_type': 'perfil',
            'expression': '(W + O) / 2',
            'width_mm': 1600.0,
            'height_mm': 1300.0,
            'overlap_mm': 25.0,
            'multiplier': 4,
            'discount_mm': 2.5,
        })
        self.assertEqual(wiz.sim_status, 'ok')
        self.assertIn('810.0', wiz.sim_result_summary)

        wiz_glass = self.env['innova.formula.studio.wizard'].create({
            'formula_name': 'Vidrio Corrediza Prueba',
            'component_type': 'vidrio',
            'expression': 'Av=((W + O) / 2) - 2*GP - 2*PC | Hv=H - 65 - 2*GP - 2*PC',
            'width_mm': 1600.0,
            'height_mm': 1300.0,
            'overlap_mm': 25.0,
            'gp_mm': 12.0,
            'pc_mm': 4.0,
            'multiplier': 2,
        })
        self.assertEqual(wiz_glass.sim_status, 'ok')
        self.assertIn('780.5 x 1203.0 mm', wiz_glass.sim_result_summary)
