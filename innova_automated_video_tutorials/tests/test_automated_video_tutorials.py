# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestInnovaAutomatedVideoTutorials(TransactionCase):

    def test_01_spanish_voices_srt_and_bundle_export(self):
        tut = self.env['innova.video.tutorial'].create({
            'name': 'Tutorial Prueba Voz Mujer y Varón',
            'process_domain': 'commercial',
            'voice_gender': 'dialogue',
            'voice_speed': 1.0,
            'scene_ids': [
                (0, 0, {
                    'sequence': 10,
                    'name': 'Escena 1 Mujer',
                    'speaker_role': 'female',
                    'narration_text': 'Hola, bienvenidos al sistema 540 Innova Pro.',
                    'pause_after_sec': 1.0,
                }),
                (0, 0, {
                    'sequence': 20,
                    'name': 'Escena 2 Varón',
                    'speaker_role': 'male',
                    'narration_text': 'Aquí configuramos las medidas y perfiles de aluminio.',
                    'pause_after_sec': 1.5,
                }),
            ],
        })
        payload = self.env['innova.video.tutorial'].get_recorder_script_payload(tut.id)
        self.assertEqual(len(payload['scenes']), 2)
        self.assertEqual(payload['scenes'][0]['speaker_role'], 'female')
        self.assertEqual(payload['scenes'][1]['speaker_role'], 'male')

        dummy_video = base64.b64encode(b'WEBM_TEST_STREAM_540INNOVA').decode('ascii')
        res = self.env['innova.video.tutorial'].save_recorded_video(tut.id, dummy_video, duration_sec=14.2)
        self.assertTrue(res.get('ok'))
        self.assertEqual(tut.state, 'ready')
        self.assertTrue(tut.subtitle_srt_file)

        act = tut.action_export_tutorial_bundle()
        self.assertEqual(act['type'], 'ir.actions.act_url')
        self.assertTrue(tut.export_bundle_file)
