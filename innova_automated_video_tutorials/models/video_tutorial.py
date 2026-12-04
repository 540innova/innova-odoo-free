# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
import io
import os
import shutil
import subprocess
import tempfile
import zipfile
from odoo import api, fields, models, _
from odoo.exceptions import UserError


def _format_srt_timestamp(seconds):
    ms_total = max(0, int(round(seconds * 1000.0)))
    hours = ms_total // 3600000
    rem = ms_total % 3600000
    minutes = rem // 60000
    rem = rem % 60000
    secs = rem // 1000
    ms = rem % 1000
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


class InnovaVideoTutorial(models.Model):
    _name = 'innova.video.tutorial'
    _description = 'Proyecto de Videotutorial Automatizado 540 Innova'
    _order = 'id desc'

    name = fields.Char(string='Título del Videotutorial', required=True)
    code = fields.Char(
        string='Código',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('Nuevo'),
    )
    process_domain = fields.Selection([
        ('commercial', 'Cotización Comercial y Portal B2B'),
        ('engineering', 'Ingeniería Paramétrica, Viento y Térmico'),
        ('mrp_optimization', 'Explosión MRP, Corte 1D/2D y Retazos'),
        ('shopfloor_mes', 'Kiosco MES de Planta y Logística'),
        ('custom', 'Proceso Personalizado'),
    ], string='Proceso del Sistema', required=True, default='commercial')

    voice_gender = fields.Selection([
        ('female', 'Voz Mujer — Español (Locución Femenina)'),
        ('male', 'Voz Varón — Español (Locución Masculina)'),
        ('dialogue', 'Diálogo Alternado (Mujer Presentadora + Varón Técnico)'),
    ], string='Voz de Narración (Español)', required=True, default='female')

    voice_speed = fields.Float(
        string='Velocidad de Locución',
        default=1.0,
        digits=(4, 2),
        help='Factor de velocidad de voz entre 0.85 (pausado) y 1.25 (dinámico).',
    )
    resolution = fields.Selection([
        ('1280x720', 'HD 720p (1280 × 720)'),
        ('1920x1080', 'Full HD 1080p (1920 × 1080)'),
    ], string='Resolución de Exportación', default='1920x1080', required=True)

    state = fields.Selection([
        ('draft', 'Guion Listo'),
        ('recording', 'Grabando / Renderizando'),
        ('ready', 'Video Guardado y Listo'),
    ], string='Estado', default='draft')

    scene_ids = fields.One2many(
        'innova.video.tutorial.scene',
        'tutorial_id',
        string='Escenas y Guion Paso a Paso',
        copy=True,
    )

    video_file = fields.Binary(string='Archivo de Video Grabado', attachment=True)
    video_filename = fields.Char(string='Nombre Archivo Video')
    video_duration_sec = fields.Float(
        string='Duración Estimada / Real (seg)',
        compute='_compute_estimated_duration',
        store=True,
        readonly=False,
        digits=(10, 1),
    )
    subtitle_srt_file = fields.Binary(string='Subtítulos Sincronizados (.srt)', attachment=True)
    subtitle_srt_filename = fields.Char(string='Nombre Archivo SRT')
    export_bundle_file = fields.Binary(string='Paquete Exportable (.zip)', attachment=True)
    export_bundle_filename = fields.Char(string='Nombre Paquete ZIP')

    server_tts_available = fields.Boolean(
        string='Motor TTS/FFmpeg Servidor Disponible',
        compute='_compute_server_capabilities',
    )

    @api.depends('scene_ids.estimated_duration_sec')
    def _compute_estimated_duration(self):
        for rec in self:
            rec.video_duration_sec = round(sum(rec.scene_ids.mapped('estimated_duration_sec')), 1)

    def _compute_server_capabilities(self):
        has_edge = bool(shutil.which('edge-tts'))
        has_ffmpeg = bool(shutil.which('ffmpeg'))
        for rec in self:
            rec.server_tts_available = has_edge and has_ffmpeg

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('code', _('Nuevo')) == _('Nuevo'):
                vals['code'] = self.env['ir.sequence'].next_by_code('innova.video.tutorial') or _('VID-0001')
        return super().create(vals_list)

    def action_launch_automated_recorder(self):
        """Launch the OWL Automated Screen + Spanish TTS Video Recorder Studio."""
        self.ensure_one()
        if not self.scene_ids:
            raise UserError(_('Agregue al menos una escena con guion antes de iniciar la grabación automatizada.'))
        self.action_generate_srt_subtitles()
        self.write({'state': 'recording'})
        return {
            'type': 'ir.actions.client',
            'tag': 'innova_automated_video_tutorials.AutoVideoRecorderAction',
            'name': _('Estudio Grabación Automatizada — %s') % self.name,
            'params': {
                'tutorial_id': self.id,
            },
        }

    @api.model
    def get_recorder_script_payload(self, tutorial_id):
        tut = self.browse(int(tutorial_id))
        if not tut.exists():
            return {'error': _('Videotutorial no encontrado.')}

        scenes = []
        for idx, sc in enumerate(tut.scene_ids.sorted(key=lambda s: (s.sequence, s.id))):
            role = sc.speaker_role
            if role == 'auto':
                if tut.voice_gender == 'dialogue':
                    role = 'female' if idx % 2 == 0 else 'male'
                else:
                    role = tut.voice_gender
            scenes.append({
                'id': sc.id,
                'sequence': sc.sequence,
                'name': sc.name,
                'target_action_xmlid': sc.target_action_xmlid or '',
                'highlight_selector': sc.highlight_selector or '',
                'speaker_role': role,
                'narration_text': sc.narration_text or '',
                'pause_after_sec': float(sc.pause_after_sec or 1.5),
                'estimated_duration_sec': float(sc.estimated_duration_sec or 5.0),
            })

        return {
            'id': tut.id,
            'code': tut.code,
            'name': tut.name,
            'voice_gender': tut.voice_gender,
            'voice_speed': float(tut.voice_speed or 1.0),
            'resolution': tut.resolution or '1920x1080',
            'scenes': scenes,
        }

    @api.model
    def save_recorded_video(self, tutorial_id, video_base64, filename=False, duration_sec=0.0):
        tut = self.browse(int(tutorial_id))
        if not tut.exists():
            return {'error': _('Videotutorial no encontrado.')}
        if not video_base64:
            return {'error': _('No se recibió flujo de video válido.')}

        # Strip data URL prefix if present (e.g. "data:video/webm;base64,...")
        if ',' in video_base64:
            video_base64 = video_base64.split(',', 1)[1]

        gender_tag = {'female': 'Mujer', 'male': 'Varon', 'dialogue': 'Dialogo'}.get(tut.voice_gender, 'ES')
        safe_code = (tut.code or 'VID').replace('/', '_')
        fname = filename or f"{safe_code}_540Innova_{gender_tag}.webm"

        vals = {
            'video_file': video_base64,
            'video_filename': fname,
            'state': 'ready',
        }
        if duration_sec and float(duration_sec) > 0.0:
            vals['video_duration_sec'] = round(float(duration_sec), 1)
        tut.write(vals)
        tut.action_generate_srt_subtitles()
        return {'ok': True, 'filename': fname}

    def action_generate_srt_subtitles(self):
        """Generate synchronized .srt subtitle file from scenes and estimated speech duration."""
        for rec in self:
            lines = []
            cursor_sec = 0.0
            for idx, sc in enumerate(rec.scene_ids.sorted(key=lambda s: (s.sequence, s.id)), start=1):
                dur = max(2.0, float(sc.estimated_duration_sec or 4.0))
                start_ts = _format_srt_timestamp(cursor_sec)
                end_ts = _format_srt_timestamp(cursor_sec + dur)
                lines.append(f"{idx}\n{start_ts} --> {end_ts}\n[{sc.name}] {sc.narration_text.strip()}\n")
                cursor_sec += dur + float(sc.pause_after_sec or 1.0)

            srt_text = "\n".join(lines).encode('utf-8')
            safe_code = (rec.code or 'VID').replace('/', '_')
            rec.write({
                'subtitle_srt_file': base64.b64encode(srt_text),
                'subtitle_srt_filename': f"{safe_code}_Subtitulos_ES.srt",
            })

    def action_render_server_tts_video(self):
        """Optional server-side synthesis using edge-tts + ffmpeg when installed on Linux host."""
        self.ensure_one()
        if not self.scene_ids:
            raise UserError(_('Agregue escenas antes de sintetizar el video.'))
        edge_bin = shutil.which('edge-tts')
        ffmpeg_bin = shutil.which('ffmpeg')
        if not edge_bin or not ffmpeg_bin:
            raise UserError(_(
                'El servidor Linux no tiene instalados edge-tts y ffmpeg. '
                'Utilice el botón "Grabar Video Automatizado (Navegador)" que funciona sin dependencias externas.'
            ))

        self.action_generate_srt_subtitles()
        w_px, h_px = (self.resolution or '1920x1080').split('x')
        with tempfile.TemporaryDirectory() as tmpdir:
            concat_txt = os.path.join(tmpdir, 'concat.txt')
            seg_files = []
            for idx, sc in enumerate(self.scene_ids.sorted(key=lambda s: (s.sequence, s.id)), start=1):
                role = sc.speaker_role if sc.speaker_role != 'auto' else (
                    ('female' if idx % 2 == 1 else 'male') if self.voice_gender == 'dialogue' else self.voice_gender
                )
                voice_name = 'es-MX-DaliaNeural' if role == 'female' else 'es-MX-JorgeNeural'
                mp3_path = os.path.join(tmpdir, f"seg_{idx:02d}.mp3")
                mp4_path = os.path.join(tmpdir, f"seg_{idx:02d}.mp4")

                subprocess.run([edge_bin, '--voice', voice_name, '--text', sc.narration_text, '--write-media', mp3_path], check=True)
                subprocess.run([
                    ffmpeg_bin, '-y', '-f', 'lavfi', '-i', f"color=c=0x0f172a:s={w_px}x{h_px}:r=25",
                    '-i', mp3_path, '-c:v', 'libx264', '-tune', 'stillimage', '-c:a', 'aac',
                    '-shortest', '-pix_fmt', 'yuv420p', mp4_path,
                ], check=True)
                seg_files.append(mp4_path)

            with open(concat_txt, 'w', encoding='utf-8') as cf:
                for sf in seg_files:
                    cf.write(f"file '{sf}'\n")

            final_mp4 = os.path.join(tmpdir, 'final_tutorial.mp4')
            subprocess.run([ffmpeg_bin, '-y', '-f', 'concat', '-safe', '0', '-i', concat_txt, '-c', 'copy', final_mp4], check=True)
            with open(final_mp4, 'rb') as vf:
                video_b64 = base64.b64encode(vf.read())

        gender_tag = {'female': 'Mujer', 'male': 'Varon', 'dialogue': 'Dialogo'}.get(self.voice_gender, 'ES')
        fname = f"{(self.code or 'VID').replace('/', '_')}_540Innova_{gender_tag}.mp4"
        self.write({
            'video_file': video_b64,
            'video_filename': fname,
            'state': 'ready',
        })

    def action_export_tutorial_bundle(self):
        """Package Video + Synchronized .SRT + HTML Training Script into a downloadable .ZIP."""
        self.ensure_one()
        if not self.subtitle_srt_file:
            self.action_generate_srt_subtitles()

        buf = io.BytesIO()
        safe_code = (self.code or 'VID').replace('/', '_')
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
            if self.video_file:
                v_name = self.video_filename or f"{safe_code}_Video.webm"
                zf.writestr(v_name, base64.b64decode(self.video_file))
            if self.subtitle_srt_file:
                s_name = self.subtitle_srt_filename or f"{safe_code}_Subtitulos_ES.srt"
                zf.writestr(s_name, base64.b64decode(self.subtitle_srt_file))

            # Build self-contained HTML training guide
            rows = []
            for sc in self.scene_ids.sorted(key=lambda s: (s.sequence, s.id)):
                rows.append(f"<tr><td>{sc.sequence}</td><td><b>{sc.name}</b></td><td>{sc.narration_text}</td></tr>")
            html_doc = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>{self.name}</title>
<style>body{{font-family:sans-serif;padding:24px;color:#1e293b}}table{{width:100%;border-collapse:collapse}}th,td{{border:1px solid #cbd5e1;padding:8px;text-align:left}}th{{background:#0f172a;color:#fff}}</style>
</head><body><h1>{self.code} — {self.name}</h1><p>Voz: <b>{self.voice_gender}</b> | Resolución: <b>{self.resolution}</b></p>
<table><thead><tr><th>Paso</th><th>Escena</th><th>Guion Locutado (Español)</th></tr></thead><tbody>{''.join(rows)}</tbody></table></body></html>"""
            zf.writestr(f"{safe_code}_Guion_Capacitacion.html", html_doc.encode('utf-8'))

        zip_b64 = base64.b64encode(buf.getvalue())
        zip_name = f"{safe_code}_Pack_Videotutorial_540Innova.zip"
        self.write({
            'export_bundle_file': zip_b64,
            'export_bundle_filename': zip_name,
        })
        return {
            'type': 'ir.actions.act_url',
            'url': f"/web/content?model=innova.video.tutorial&id={self.id}&field=export_bundle_file&filename_field=export_bundle_filename&download=true",
            'target': 'self',
        }


class InnovaVideoTutorialScene(models.Model):
    _name = 'innova.video.tutorial.scene'
    _description = 'Escena de Videotutorial Automatizado'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Paso', default=10)
    tutorial_id = fields.Many2one(
        'innova.video.tutorial',
        string='Videotutorial',
        required=True,
        ondelete='cascade',
    )
    name = fields.Char(string='Título Escena / Rótulo', required=True)
    target_action_xmlid = fields.Char(
        string='Acción Odoo a Abrir (XML ID)',
        help='Ej: innova_pro_enterprise.action_product_scheme_design',
    )
    highlight_selector = fields.Char(
        string='Selector CSS a Resaltar',
        help='Selector CSS opcional para señalar un botón o pestaña en pantalla.',
    )
    speaker_role = fields.Selection([
        ('auto', 'Automático (Según Proyecto)'),
        ('female', 'Voz Mujer (Español)'),
        ('male', 'Voz Varón (Español)'),
    ], string='Locutor Escena', default='auto', required=True)
    narration_text = fields.Text(string='Guion de Locución (Español)', required=True)
    pause_after_sec = fields.Float(string='Pausa Post-Locución (seg)', default=1.5)
    estimated_duration_sec = fields.Float(
        string='Duración Escena (seg)',
        compute='_compute_scene_duration',
        store=True,
    )
    captured_frame = fields.Binary(string='Captura de Escena', attachment=True)

    @api.depends('narration_text', 'pause_after_sec', 'tutorial_id.voice_speed')
    def _compute_scene_duration(self):
        for sc in self:
            words = len((sc.narration_text or '').split())
            speed = max(0.5, float(sc.tutorial_id.voice_speed or 1.0))
            speech_sec = (words / 2.3) / speed
            sc.estimated_duration_sec = round(max(2.5, speech_sec) + float(sc.pause_after_sec or 1.5), 1)
