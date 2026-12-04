# -*- coding: utf-8 -*-
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestInnovaExpressUx(TransactionCase):

    def test_01_default_ux_mode_and_switch(self):
        user = self.env.user
        res_initial = self.env['res.users'].get_my_ux_mode()
        self.assertIn(res_initial['mode'], ('express', 'standard', 'expert'))

        res_set = self.env['res.users'].set_my_ux_mode('expert')
        self.assertTrue(res_set['ok'])
        self.assertEqual(user.ux_experience_mode, 'expert')

        res_set_2 = self.env['res.users'].set_my_ux_mode('express')
        self.assertEqual(res_set_2['mode'], 'express')
        self.assertEqual(user.ux_experience_mode, 'express')

    def test_02_invalid_ux_mode_raises(self):
        with self.assertRaises(ValidationError):
            self.env['res.users'].set_my_ux_mode('invalid_mode_xyz')

    def test_03_active_presets_loaded(self):
        presets = self.env['innova.express.preset'].get_active_presets()
        codes = [p['code'] for p in presets]
        self.assertIn('casa_estandar', codes)
        self.assertIn('departamento', codes)
        self.assertIn('local_comercial', codes)

    def test_04_launchpad_payload_all_roles(self):
        for role in ('sales', 'engineering', 'shopfloor', 'management'):
            res_role = self.env['res.users'].set_my_ux_role(role)
            self.assertTrue(res_role['ok'])
            payload = self.env['res.users'].get_launchpad_payload()
            self.assertEqual(payload['role'], role)
            self.assertGreaterEqual(len(payload['cards']), 3)

    def test_05_alert_translator_commercial_messages(self):
        Translator = self.env['innova.express.alert.translator']

        # Caso OK
        ok_res = Translator.translate_technical_alerts({
            'provided_ix_cm4': 18.0,
            'required_ix_cm4': 12.0,
            'glass_thickness_mm': 20.0,
            'glazing_channel_width_mm': 24.0,
            'width_mm': 1500,
            'height_mm': 1200,
        })
        self.assertEqual(ok_res['status'], 'ok')

        # Caso Viento Ix insuficiente + Canaleta Ee incompatible
        fail_res = Translator.translate_technical_alerts({
            'provided_ix_cm4': 8.0,
            'required_ix_cm4': 20.0,
            'glass_thickness_mm': 28.0,
            'glazing_channel_width_mm': 22.0,
            'width_mm': 2400,
            'height_mm': 2200,
        })
        self.assertEqual(fail_res['status'], 'danger')
        codes = [a['code'] for a in fail_res['alerts']]
        self.assertIn('wind_ix_insufficient', codes)
        self.assertIn('glazing_channel_incompatible', codes)

    def test_06_adoption_metrics_logging(self):
        Metric = self.env['innova.express.metric']
        res = Metric.log_ux_event('tour_completed', 42.0, 'Tour inicial')
        self.assertTrue(res['ok'])
        Metric.log_ux_event('quote_timed', 120.0, 'Cotización rápida')
        summary = Metric.get_adoption_summary()
        self.assertGreaterEqual(summary['tours_completed'], 1)
        self.assertGreater(summary['avg_quote_seconds'], 0.0)

    def test_07_commercial_tier_gating_and_instant_upgrade(self):
        company = self.env.user.company_id
        # 1. Configurar como Plan Taller -> solo permite 'express'
        company.sudo().write({'innova_commercial_tier': 'taller'})
        info = self.env['res.users'].get_my_ux_mode()
        self.assertEqual(info['tier'], 'taller')
        self.assertEqual(info['allowed_modes'], ['express'])
        with self.assertRaises(ValidationError):
            self.env['res.users'].set_my_ux_mode('expert')

        # 2. Escalar a Plan Industrial en 1 clic -> desbloquea 'expert' sin migración
        company.sudo().write({'innova_commercial_tier': 'industrial'})
        res = self.env['res.users'].set_my_ux_mode('expert')
        self.assertTrue(res['ok'])
        self.assertEqual(res['tier'], 'industrial')
