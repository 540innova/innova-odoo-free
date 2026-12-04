# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaSystemTourRefactor(TransactionCase):

    def test_01_system_tour_overview(self):
        tours = self.env['innova.system.tour.refactor'].search([])
        self.assertTrue(len(tours) >= 6)
        
        overview = self.env['innova.system.tour.refactor'].get_complete_system_architecture_overview()
        self.assertEqual(len(overview), len(tours))

        for t in tours:
            action = t.action_open_module_interface()
            self.assertTrue(action)
