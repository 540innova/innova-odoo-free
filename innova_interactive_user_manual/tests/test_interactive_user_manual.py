# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import os
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaInteractiveUserManual(TransactionCase):

    def test_01_ecosystem_sync_builds_8_steps_and_preserves_custom_notes(self):
        Chapter = self.env['innova.manual.chapter']
        Topic = self.env['innova.manual.topic']

        Chapter.action_sync_ecosystem_manual()
        for code in ('STEP-01', 'STEP-02', 'STEP-03', 'STEP-04', 'STEP-05', 'STEP-06', 'STEP-07', 'STEP-08'):
            ch = Chapter.search([('step_code', '=', code)], limit=1)
            self.assertTrue(ch, f"Missing pipeline chapter {code}")
            self.assertTrue(ch.topic_ids)

        # Add a custom user note and verify re-sync preserves it
        step1 = Chapter.search([('step_code', '=', 'STEP-01')], limit=1)
        custom_note = Topic.create({
            'chapter_id': step1.id,
            'title': 'Política Interna de Precios Aluminio Bolivia',
            'how_to_steps_html': '<p>Nota interna de empresa.</p>',
            'is_custom_note': True,
        })
        Chapter.action_sync_ecosystem_manual()
        self.assertTrue(custom_note.exists())

        payload = Chapter.get_interactive_manual_payload()
        self.assertGreaterEqual(payload['installed_modules_count'], 1)
        self.assertGreaterEqual(len(payload['chapters']), 8)

    def test_02_render_pdf_and_offline_local_assets(self):
        self.env['innova.manual.chapter'].action_sync_ecosystem_manual()
        ch = self.env['innova.manual.chapter'].search([], limit=1)
        report = self.env.ref('innova_interactive_user_manual.action_report_innova_ecosystem_manual')
        pdf_bytes, _fmt = report._render_qweb_pdf(report.id, res_ids=ch.ids)
        self.assertTrue(pdf_bytes.startswith(b'%PDF'))

        mod_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for rel_asset in (
            'static/src/js/interactive_manual.js',
            'static/src/xml/interactive_manual.xml',
            'static/src/scss/interactive_manual.scss',
        ):
            full_p = os.path.join(mod_root, rel_asset)
            self.assertTrue(os.path.isfile(full_p))
            content = open(full_p, encoding='utf-8').read()
            self.assertNotIn('https://', content)
            self.assertNotIn('http://', content)
