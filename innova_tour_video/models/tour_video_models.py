# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
import os
import shutil
import subprocess
import tempfile
from markupsafe import Markup
from odoo import api, fields, models, _


class InnovaTourVoicePreset(models.Model):
    _name = 'innova.tour.voice.preset'
    _description = 'Perfil de Locución de Voz Humana para Video Tour'
    _order = 'id asc'

    name = fields.Char(string='Nombre del Perfil de Voz', required=True)
    language_code = fields.Selection([
        ('es-BO', 'Español (Bolivia / Latinoamérica)'),
        ('es-MX', 'Español (México / Neutro)'),
        ('es-ES', 'Español (España)'),
        ('en-US', 'English (United States)'),
        ('pt-BR', 'Português (Brasil)'),
    ], string='Idioma / Región', required=True, default='es-BO')
    voice_gender = fields.Selection([
        ('male', 'Voz Humana Masculina'),
        ('female', 'Voz Humana Femenina'),
    ], string='Género de Voz', required=True, default='male')
    tts_engine = fields.Selection([
        ('edge_tts', 'Voz Neuronal HD (Edge-TTS)'),
        ('gtts', 'Voz Natural Estándar (gTTS)'),
        ('pyttsx3_espeak', 'Motor Offline Local (eSpeak-NG)'),
        ('custom_audio', 'Locución Humana Grabada (WAV/MP3 por Escena)'),
    ], string='Motor de Locución', required=True, default='edge_tts')
    voice_identifier = fields.Char(string='Identificador Técnico de Voz', default='es-BO-MarceloNeural')
    speaking_rate = fields.Float(string='Velocidad de Locución', default=1.00, digits=(4, 2))
    pitch_hz = fields.Integer(string='Ajuste Tonal (Hz)', default=0)


class InnovaTourScriptTemplate(models.Model):
    _name = 'innova.tour.script.template'
    _description = 'Plantilla Parametrizable de Guion y Transacciones para Video Tour'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Orden', default=10)
    name = fields.Char(string='Nombre de Plantilla de Guion', required=True)
    active = fields.Boolean(default=True)
    tour_scope = fields.Selection([
        ('innova_e2e', '01. 540 Innova Pro: Flujo Completo E2E (Ingeniería → Venta → Compras → Producción MRP)'),
        ('innova_workbench_3d', '02. Ingeniería: Workbench 3 Paneles, Visor CAD 3D y Ventanas Compuestas'),
        ('innova_structural_thermal', '03. Ingeniería: Cálculo Estructural Viento (Ix), Canaleta (Ee) y Lab Térmico DVH'),
        ('innova_nesting_offcuts', '04. Optimización: Nesting 2D de Vidrio (SVG) y Retazos Físicos 1D (WH/Stock/Retazos)'),
        ('innova_mobile_voice', '05. Ventas en Obra: Cotizador Móvil Offline, Dictado por Voz IA y WhatsApp'),
        ('innova_cnc_mes', '06. Planta y Maquinaria: Kiosco Táctil MES, Etiquetas QR y Postprocesador CNC'),
        ('innova_b2b_portal', '07. Canal Comercial: Portal B2B Distribuidores y Marca Blanca'),
        ('innova_express_tiers', '08. Adopción y Escala: Express UX y Planes Taller → Fábrica → Industrial'),
        ('innova_siat_costing', '09. Finanzas: Costeo Paramétrico, Centros de Costo y Facturación SIAT/SFV'),
        ('odoo_sales_crm', '10. Odoo Nativo: Ciclo Comercial (CRM → Cotización → Pedido → Facturación)'),
        ('odoo_inventory_purchase', '11. Odoo Nativo: Abastecimiento (Inventario → Compras → Recepción)'),
        ('odoo_mrp_accounting', '12. Odoo Nativo: Manufactura MRP y Contabilidad (BoM → Producción → Asientos)'),
        ('custom_module', '13. Módulo / Menú Personalizado (Detección Inteligente por Modelo Odoo)'),
    ], string='Flujo Asociado', required=True, default='custom_module')
    ir_module_id = fields.Many2one(
        'ir.module.module',
        string='Módulo Específico (Opcional)',
        domain="[('state', '=', 'installed')]",
    )
    description = fields.Text(
        string='Variables Disponibles',
        readonly=True,
        default='Variables soportadas en título y narración: {{company_name}}, {{partner_name}}, {{serie_name}}, {{width_mm}}, {{height_mm}}, {{record_name}}',
    )
    line_ids = fields.One2many('innova.tour.script.template.line', 'template_id', string='Escenas Parametrizadas')


class InnovaTourScriptTemplateLine(models.Model):
    _name = 'innova.tour.script.template.line'
    _description = 'Línea de Escena Parametrizable de Plantilla'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Orden', default=10)
    template_id = fields.Many2one('innova.tour.script.template', required=True, ondelete='cascade')
    stage_code = fields.Selection([
        ('engineering', 'Diseño de Ingeniería'),
        ('quotation', 'Generación de Cotización'),
        ('approval', 'Aprobación / Confirmación'),
        ('purchasing', 'Compras / Abastecimiento'),
        ('manufacturing', 'Producción / Planta MRP'),
        ('native_view', 'Vista / Menú Nativo Odoo'),
        ('custom', 'Escena Personalizada'),
    ], string='Etapa', required=True, default='native_view')
    name = fields.Char(string='Título Escena (acepta {{variables}})', required=True)
    narration_text = fields.Text(string='Guion Locución (acepta {{variables}})', required=True)
    target_model_name = fields.Char(string='Modelo Técnico Odoo (ej. sale.order)', required=True, default='sale.order')
    view_mode = fields.Selection([
        ('form', 'Formulario (Registro)'),
        ('list', 'Lista / Tabla'),
        ('kanban', 'Tablero Kanban'),
    ], string='Tipo de Vista', default='form', required=True)
    auto_create_tx = fields.Boolean(
        string='Crear/Confirmar Transacción Real',
        default=True,
        help='Si está activo, al ejecutar el flujo crea o confirma un registro real en este modelo antes de grabar.',
    )
    default_vals_json = fields.Text(
        string='Valores JSON Opcionales para Crear',
        default='{}',
        help='Diccionario JSON con valores iniciales al crear el registro real, ej: {"name": "Demo Cliente"}',
    )
    min_duration_sec = fields.Float(string='Duración (seg)', default=7.0, digits=(6, 1))
    highlight_selector = fields.Char(string='Selector CSS a Resaltar', default='.o_form_sheet, .o_list_view')
    click_action_selector = fields.Char(string='Clic Opcional en Pantalla')


class InnovaTourVideoProject(models.Model):
    _name = 'innova.tour.video.project'
    _description = 'Proyecto de Video Tour en Vivo 540 Innova Pro'
    _inherit = ['mail.thread']
    _order = 'id desc'

    name = fields.Char(
        string='Título del Video Tour',
        required=True,
        default='Tour en Vivo 540 Innova Pro & Odoo',
        tracking=True,
    )
    sequence_code = fields.Char(
        string='Código Proyecto',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('Nuevo'),
    )
    tour_scope = fields.Selection([
        ('innova_e2e', '01. 540 Innova Pro: Flujo Completo E2E (Ingeniería → Venta → Compras → Producción MRP)'),
        ('innova_workbench_3d', '02. Ingeniería: Workbench 3 Paneles, Visor CAD 3D y Ventanas Compuestas'),
        ('innova_structural_thermal', '03. Ingeniería: Cálculo Estructural Viento (Ix), Canaleta (Ee) y Lab Térmico DVH'),
        ('innova_nesting_offcuts', '04. Optimización: Nesting 2D de Vidrio (SVG) y Retazos Físicos 1D (WH/Stock/Retazos)'),
        ('innova_mobile_voice', '05. Ventas en Obra: Cotizador Móvil Offline, Dictado por Voz IA y WhatsApp'),
        ('innova_cnc_mes', '06. Planta y Maquinaria: Kiosco Táctil MES, Etiquetas QR y Postprocesador CNC'),
        ('innova_b2b_portal', '07. Canal Comercial: Portal B2B Distribuidores y Marca Blanca'),
        ('innova_express_tiers', '08. Adopción y Escala: Express UX y Planes Taller → Fábrica → Industrial'),
        ('innova_siat_costing', '09. Finanzas: Costeo Paramétrico, Centros de Costo y Facturación SIAT/SFV'),
        ('odoo_sales_crm', '10. Odoo Nativo: Ciclo Comercial (CRM → Cotización → Pedido → Facturación)'),
        ('odoo_inventory_purchase', '11. Odoo Nativo: Abastecimiento (Inventario → Compras → Recepción)'),
        ('odoo_mrp_accounting', '12. Odoo Nativo: Manufactura MRP y Contabilidad (BoM → Producción → Asientos)'),
        ('custom_module', '13. Módulo / Menú Personalizado (Detección Inteligente por Modelo Odoo)'),
    ], string='Flujo / Módulo a Ejecutar y Grabar', required=True, default='innova_e2e', tracking=True)

    script_template_id = fields.Many2one(
        'innova.tour.script.template',
        string='Plantilla de Guion Personalizada',
        help='Selecciona una plantilla de guion reutilizable o crea la tuya propia para recargar escenas con parámetros.',
    )
    target_ir_module_id = fields.Many2one(
        'ir.module.module',
        string='Módulo Específico Instalado (Nativo o 540 Innova)',
        domain="[('state', '=', 'installed')]",
        help='Permite ejecutar transacciones reales y grabar cualquier módulo instalado de Odoo o 540 Innova.',
    )

    # Parámetros de negocio para personalizar los guiones y las transacciones reales
    param_partner_id = fields.Many2one(
        'res.partner',
        string='Cliente / Empresa Demo',
        default=lambda self: self.env['res.partner'].search([('customer_rank', '>', 0)], limit=1),
    )
    param_serie_id = fields.Many2one(
        'product.serie',
        string='Serie / Línea Carpintería',
        default=lambda self: self.env['product.serie'].search([], limit=1) if 'product.serie' in self.env else False,
    )
    param_width_mm = fields.Float(string='Ancho Demo (mm)', default=1500.0)
    param_height_mm = fields.Float(string='Alto Demo (mm)', default=1200.0)
    param_auto_confirm_tx = fields.Boolean(
        string='Confirmar Transacciones Automáticamente',
        default=True,
        help='Confirma pedidos, órdenes de compra, fabricación o facturas generadas durante la ejecución.',
    )

    capture_mode = fields.Selection([
        ('app_only', 'Solo Pantalla de Aplicación Odoo (HTTP y HTTPS)'),
        ('full_screen', 'Pantalla Completa (Monitor Completo — HTTPS/Localhost)'),
        ('window', 'Ventana del Navegador (HTTPS/Localhost)'),
    ], string='Área de Captura', default='app_only', required=True)
    auto_record_on_start = fields.Boolean(string='Grabar Automáticamente al Iniciar Tour', default=True)
    auto_download_local = fields.Boolean(string='Descargar Copia Local al Finalizar', default=False)

    resolution = fields.Selection([
        ('1920x1080', 'Full HD 1080p (1920 × 1080)'),
        ('1280x720', 'HD 720p (1280 × 720)'),
    ], string='Resolución de Salida', default='1920x1080', required=True)
    fps = fields.Integer(string='Cuadros por Segundo (FPS)', default=30)
    video_codec_preference = fields.Selection([
        ('auto', 'Automático Multi-Navegador (Chrome / Edge / Firefox / Safari)'),
        ('mp4_h264', 'MP4 / H.264 (Nativo Safari / Windows / Móvil)'),
        ('vp9', 'WebM / VP9 (Alta Compresión Chrome / Edge)'),
        ('vp8', 'WebM / VP8 (Compatibilidad Universal)'),
    ], string='Códec de Grabación', default='auto', required=True)
    video_bitrate_kbps = fields.Selection([
        ('1500', '1.5 Mbps (Ligero / Red Lenta)'),
        ('2500', '2.5 Mbps (HD Balanceado)'),
        ('4500', '4.5 Mbps (Full HD Alta Nitidez)'),
        ('8000', '8.0 Mbps (Calidad Estudio)'),
    ], string='Bitrate de Video', default='4500', required=True)
    audio_capture_source = fields.Selection([
        ('tts_only', 'Solo Locución TTS Limpia (Sin Eco — Recomendado)'),
        ('system_and_tts', 'Audio Sistema + Locución TTS (Con Filtro Anti-Eco)'),
        ('mute', 'Silencioso (Solo Video)'),
    ], string='Fuente de Audio', default='tts_only', required=True)
    audio_sample_rate = fields.Selection([
        ('auto', 'Nativa del Navegador / Dispositivo (Recomendado)'),
        ('48000', '48 kHz (Estudio / Opus)'),
        ('44100', '44.1 kHz (Estándar / AAC)'),
    ], string='Frecuencia de Muestreo', default='auto', required=True)
    audio_bitrate_kbps = fields.Selection([
        ('96', '96 kbps (Voz Compacta)'),
        ('128', '128 kbps (Voz Estándar HD)'),
        ('192', '192 kbps (Estudio Cristalino)'),
        ('256', '256 kbps (Máxima Fidelidad)'),
    ], string='Bitrate de Audio', default='192', required=True)
    audio_gain = fields.Float(string='Ganancia / Volumen Voz (0.5 - 1.5)', default=0.85, digits=(3, 2))
    enable_echo_cancellation = fields.Boolean(string='Filtro Anti-Eco y Limitador de Picos', default=True)

    voice_preset_id = fields.Many2one(
        'innova.tour.voice.preset',
        string='Selección de Voz Humana',
        required=True,
        default=lambda self: self.env['innova.tour.voice.preset'].search([], limit=1),
        tracking=True,
    )

    # Subtítulos parametrizables
    enable_subtitles = fields.Boolean(string='Habilitar Subtítulos Sincronizados', default=True)
    subtitle_burn_in = fields.Boolean(string='Incrustar Subtítulos en el MP4 Final', default=True)
    subtitle_font_name = fields.Selection([
        ('DejaVu Sans', 'DejaVu Sans (Recomendado Linux/Odoo)'),
        ('Liberation Sans', 'Liberation Sans'),
        ('Ubuntu', 'Ubuntu Modern'),
        ('Arial', 'Arial'),
    ], string='Tipografía Subtítulos', default='DejaVu Sans')
    subtitle_font_size = fields.Integer(string='Tamaño de Fuente (px)', default=24)
    subtitle_primary_color = fields.Char(string='Color Texto (HEX)', default='#FFFFFF')
    subtitle_box_color = fields.Char(string='Color Fondo / Caja (HEX)', default='#0F172A')
    subtitle_box_opacity = fields.Float(string='Opacidad Caja (0.0 - 1.0)', default=0.75, digits=(3, 2))
    subtitle_position = fields.Selection([
        ('bottom', 'Inferior Cinemático'),
        ('top', 'Superior'),
        ('middle', 'Central'),
    ], string='Posición en Pantalla', default='bottom')

    # Registros E2E vinculados
    scheme_design_id = fields.Many2one('product.scheme.design', string='Diseño de Ingeniería')
    sale_order_id = fields.Many2one('sale.order', string='Cotización / Pedido Venta')
    purchase_order_id = fields.Many2one('purchase.order', string='Orden de Compra')
    production_id = fields.Many2one('mrp.production', string='Orden de Producción MRP')
    invoice_move_id = fields.Many2one('account.move', string='Factura / Asiento Contable')
    generated_records_summary = fields.Html(string='Resumen de Transacciones Generadas', readonly=True, sanitize=False)

    scene_ids = fields.One2many('innova.tour.video.scene', 'project_id', string='Guion y Escenas del Tour')
    state = fields.Selection([
        ('draft', 'Guion Configurado'),
        ('simulating', 'Flujo ERP Ejecutado'),
        ('rendering', 'Grabando Tour en Vivo'),
        ('done', 'Video Grabado y Listo'),
        ('error', 'Error'),
    ], string='Estado', default='draft', tracking=True)

    output_video_attachment_id = fields.Many2one('ir.attachment', string='Archivo Video Grabado', readonly=True)
    output_srt_attachment_id = fields.Many2one('ir.attachment', string='Archivo Subtítulos .SRT', readonly=True)
    video_disk_path = fields.Char(string='Ruta Física en Servidor', readonly=True)
    export_format = fields.Selection([
        ('mp4', 'MP4 Universal (H.264 + AAC — Web / WhatsApp / Móvil)'),
        ('webm', 'WebM Alta Compresión (VP9 + Opus)'),
        ('mov', 'MOV QuickTime (macOS / Edición Profesional)'),
        ('mkv', 'MKV Matroska (Contenedor Maestro H.264)'),
        ('avi', 'AVI Clásico (Compatibilidad Windows Legacy)'),
        ('gif', 'GIF Animado (Previsualización sin Audio · 12 FPS)'),
    ], string='Formato de Exportación', default='mp4', required=True)
    export_attachment_id = fields.Many2one('ir.attachment', string='Archivo Exportado en Formato Elegido', readonly=True)
    export_disk_path = fields.Char(string='Ruta Exportación en Disco', readonly=True)
    total_duration_sec = fields.Float(string='Duración Total (seg)', compute='_compute_total_duration', store=True)
    video_preview_html = fields.Html(string='Reproductor del Tour Grabado', compute='_compute_video_preview_html', sanitize=False)
    render_log = fields.Text(string='Bitácora de Ejecución y Grabación', readonly=True)

    @api.depends('scene_ids.min_duration_sec', 'scene_ids.actual_duration_sec')
    def _compute_total_duration(self):
        for rec in self:
            rec.total_duration_sec = round(sum((s.actual_duration_sec or s.min_duration_sec) for s in rec.scene_ids), 1)

    @api.depends('output_video_attachment_id', 'output_srt_attachment_id', 'video_disk_path', 'export_attachment_id', 'export_format')
    def _compute_video_preview_html(self):
        for rec in self:
            att = rec.output_video_attachment_id
            if not att:
                rec.video_preview_html = Markup(
                    "<div class='p-4 text-center border rounded bg-light text-muted'>"
                    "<i class='fa fa-video-camera fa-2x mb-2 d-block text-primary'/>"
                    "1) Configura parámetros y pulsa <b>Ejecutar Transacciones Reales</b>.<br/>"
                    "2) Pulsa <b>▶ Ver Tour en Vivo y Grabar</b> para capturar la pantalla en tiempo real y cargarla aquí automáticamente."
                    "</div>"
                )
                continue
            mime = att.mimetype or 'video/mp4'
            ext_label = 'MP4' if 'mp4' in mime else 'WEBM'
            vid_url = f"/web/content/{att.id}?download=false"
            dl_url = f"/web/content/{att.id}?download=true"
            track_html = ""
            srt_btn = ""
            extra_export_btn = ""
            if rec.export_attachment_id and rec.export_attachment_id.id != att.id:
                exp_url = f"/web/content/{rec.export_attachment_id.id}?download=true"
                exp_ext = (rec.export_format or 'export').upper()
                extra_export_btn = f'<a href="{exp_url}" class="btn btn-sm btn-warning fw-bold"><i class="fa fa-file-video-o me-1"/>Descargar Exportado (.{exp_ext})</a>'
            if rec.output_srt_attachment_id:
                srt_url = f"/web/content/{rec.output_srt_attachment_id.id}?download=true"
                track_html = f'<track label="Subtítulos" kind="subtitles" srclang="es" src="/web/content/{rec.output_srt_attachment_id.id}" default="default"/>'
                srt_btn = f'<a href="{srt_url}" class="btn btn-sm btn-outline-light ms-2"><i class="fa fa-cc me-1"/>Descargar .SRT</a>'

            rec.video_preview_html = Markup(f"""
                <div class="p-3 border rounded bg-dark text-white">
                    <video controls="controls" preload="metadata" style="width:100%; max-height:500px; border-radius:8px; background:#000;">
                        <source src="{vid_url}" type="{mime}"/>
                        {track_html}
                    </video>
                    <div class="mt-2 d-flex justify-content-between align-items-center flex-wrap gap-2">
                        <div>
                            <span class="small text-info d-block"><i class="fa fa-check-circle me-1"/>Grabación cargada en Odoo ({ext_label} · {rec.resolution})</span>
                            <small class="text-light opacity-75">Archivo en servidor: <code>{rec.video_disk_path or 'Filestore Odoo'}</code></small>
                        </div>
                        <div class="d-flex flex-wrap gap-2">
                            <a href="{dl_url}" class="btn btn-sm btn-success"><i class="fa fa-download me-1"/>Descargar Principal ({ext_label})</a>
                            {extra_export_btn}
                            {srt_btn}
                        </div>
                    </div>
                </div>
            """)

    @api.onchange('tour_scope', 'script_template_id', 'target_ir_module_id', 'param_partner_id', 'param_serie_id', 'param_width_mm', 'param_height_mm')
    def _onchange_tour_scope_auto_build_script(self):
        for rec in self:
            if not rec.tour_scope:
                continue
            lines_vals = rec._build_smart_scenes_vals()
            rec.scene_ids = [(5, 0, 0)] + [(0, 0, v) for v in lines_vals]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('sequence_code', _('Nuevo')) == _('Nuevo'):
                vals['sequence_code'] = self.env['ir.sequence'].next_by_code('innova.tour.video.project') or _('VID-0001')
        records = super().create(vals_list)
        for rec in records:
            if not rec.scene_ids:
                rec.action_load_default_e2e_script()
        return records

    def _background_transcode_to_mp4(self, db_name, project_id, in_webm_path, srt_text):
        import odoo
        from odoo.tools import config
        try:
            registry = odoo.registry(db_name)
            with registry.cursor() as cr:
                env = api.Environment(cr, odoo.SUPERUSER_ID, {})
                proj = env['innova.tour.video.project'].browse(project_id).exists()
                if not proj or not os.path.isfile(in_webm_path):
                    return

                data_dir = config.get('data_dir') or '/var/lib/odoo'
                export_dir = os.path.join(data_dir, 'tour_videos')
                os.makedirs(export_dir, exist_ok=True)
                mp4_filename = f"Tour_540_Innova_{proj.sequence_code}.mp4"
                out_mp4 = os.path.join(export_dir, mp4_filename)
                tmp_dir = os.path.dirname(in_webm_path)

                w_str, h_str = (proj.resolution or '1920x1080').split('x')
                width_px, height_px = int(w_str), int(h_str)
                vf_parts = [
                    f"scale={width_px}:{height_px}:force_original_aspect_ratio=decrease",
                    f"pad={width_px}:{height_px}:(ow-iw)/2:(oh-ih)/2",
                    "format=yuv420p",
                ]
                if proj.enable_subtitles and proj.subtitle_burn_in and srt_text.strip():
                    srt_path = os.path.join(tmp_dir, 'subs.srt')
                    with open(srt_path, 'w', encoding='utf-8') as sf:
                        sf.write(srt_text)
                    align_code = 2 if proj.subtitle_position == 'bottom' else (8 if proj.subtitle_position == 'top' else 5)
                    prim_col = proj._ass_color_helper(proj.subtitle_primary_color, 1.0)
                    back_col = proj._ass_color_helper(proj.subtitle_box_color, proj.subtitle_box_opacity)
                    style_str = (
                        f"FontName={proj.subtitle_font_name},FontSize={proj.subtitle_font_size},"
                        f"PrimaryColour={prim_col},BackColour={back_col},BorderStyle=4,Outline=1,Shadow=0,Alignment={align_code}"
                    )
                    escaped_srt = srt_path.replace(':', '\\:')
                    vf_parts.append(f"subtitles='{escaped_srt}':force_style='{style_str}'")

                cmd = [
                    'ffmpeg', '-y', '-threads', '0', '-i', in_webm_path,
                    '-vf', ','.join(vf_parts),
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '23', '-movflags', '+faststart',
                    '-c:a', 'aac', '-b:a', '128k',
                    out_mp4,
                ]
                subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

                if os.path.isfile(out_mp4) and os.path.getsize(out_mp4) > 0:
                    with open(out_mp4, 'rb') as mf:
                        mp4_bytes = mf.read()
                    vid_att = env['ir.attachment'].create({
                        'name': mp4_filename,
                        'type': 'binary',
                        'datas': base64.b64encode(mp4_bytes),
                        'res_model': proj._name,
                        'res_id': proj.id,
                        'mimetype': 'video/mp4',
                    })
                    proj.write({
                        'output_video_attachment_id': vid_att.id,
                        'video_disk_path': out_mp4,
                        'render_log': (proj.render_log or '') + f"\n[OK] MP4 HD listo en segundo plano: {out_mp4}",
                    })
                shutil.rmtree(tmp_dir, ignore_errors=True)
        except Exception:
            pass

    @api.model
    def upload_live_recorded_video_fast(self, project_id, raw_bytes, mime_type='video/webm'):
        import threading
        from odoo.tools import config

        proj = self.browse(int(project_id)).exists()
        if not proj or not raw_bytes:
            return {'ok': False, 'error': 'Proyecto o video inválido.'}

        scene_timings = []
        cursor = 0.0
        for sc in proj.scene_ids:
            dur = float(sc.actual_duration_sec or sc.min_duration_sec or 7.0)
            scene_timings.append((cursor, cursor + dur, sc.narration_text))
            cursor += dur
        srt_text = proj._build_subtitles_srt_content(scene_timings)
        srt_att = self.env['ir.attachment'].create({
            'name': f"Subtitulos_{proj.sequence_code}.srt",
            'type': 'binary',
            'datas': base64.b64encode(srt_text.encode('utf-8')),
            'res_model': proj._name,
            'res_id': proj.id,
            'mimetype': 'application/x-subrip',
        })
        proj.output_srt_attachment_id = srt_att.id

        data_dir = config.get('data_dir') or '/var/lib/odoo'
        export_dir = os.path.join(data_dir, 'tour_videos')
        os.makedirs(export_dir, exist_ok=True)
        is_mp4 = 'mp4' in (mime_type or '')
        ext = 'mp4' if is_mp4 else 'webm'
        filename = f"Tour_540_Innova_{proj.sequence_code}.{ext}"
        disk_path = os.path.join(export_dir, filename)
        with open(disk_path, 'wb') as df:
            df.write(raw_bytes)

        vid_att = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(raw_bytes),
            'res_model': proj._name,
            'res_id': proj.id,
            'mimetype': mime_type or f'video/{ext}',
        })
        proj.write({
            'output_video_attachment_id': vid_att.id,
            'video_disk_path': disk_path,
            'state': 'done',
            'render_log': ((proj.render_log or '') + f"\n[{fields.Datetime.now()}] Grabación guardada al instante: {disk_path} ({len(raw_bytes) // 1024} KB).").strip(),
        })

        if not is_mp4 and shutil.which('ffmpeg'):
            tmp_dir = tempfile.mkdtemp(prefix='innova_bg_mp4_')
            tmp_in = os.path.join(tmp_dir, 'source.webm')
            with open(tmp_in, 'wb') as tf:
                tf.write(raw_bytes)
            t = threading.Thread(
                target=self._background_transcode_to_mp4,
                args=(self.env.cr.dbname, proj.id, tmp_in, srt_text),
                daemon=True,
            )
            t.start()

        return {
            'ok': True,
            'attachment_id': vid_att.id,
            'filename': filename,
        }



    def action_export_video_format(self):
        """Convierte y exporta el video grabado al formato seleccionado (MP4, WebM, MOV, MKV, AVI o GIF)."""
        from odoo.tools import config
        from odoo.exceptions import UserError

        self.ensure_one()
        src_att = self.output_video_attachment_id
        if not src_att or not src_att.datas:
            raise UserError(_("Primero debes grabar un video con '▶ Ver Tour en Vivo y Grabar' antes de exportarlo a otro formato."))
        if not shutil.which('ffmpeg'):
            raise UserError(_("FFmpeg no está instalado en el servidor."))

        fmt = (self.export_format or 'mp4').lower()
        fmt_specs = {
            'mp4':  ('mp4',  'video/mp4',        ['-c:v', 'libx264', '-preset', 'fast', '-crf', '22', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-c:a', 'aac', '-b:a', '192k']),
            'webm': ('webm', 'video/webm',       ['-c:v', 'libvpx-vp9', '-crf', '30', '-b:v', '0', '-c:a', 'libopus', '-b:a', '128k']),
            'mov':  ('mov',  'video/quicktime',  ['-c:v', 'libx264', '-preset', 'fast', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k']),
            'mkv':  ('mkv',  'video/x-matroska', ['-c:v', 'libx264', '-preset', 'fast', '-crf', '22', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k']),
            'avi':  ('avi',  'video/x-msvideo',  ['-c:v', 'mpeg4', '-q:v', '4', '-c:a', 'libmp3lame', '-b:a', '192k']),
            'gif':  ('gif',  'image/gif',        ['-vf', 'fps=12,scale=960:-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse', '-loop', '0']),
        }
        ext, mime, codec_args = fmt_specs.get(fmt, fmt_specs['mp4'])

        tmp_dir = tempfile.mkdtemp(prefix='innova_export_fmt_')
        try:
            in_path = os.path.join(tmp_dir, 'input_source.bin')
            with open(in_path, 'wb') as inf:
                inf.write(base64.b64decode(src_att.datas))

            data_dir = config.get('data_dir') or '/var/lib/odoo'
            export_dir = os.path.join(data_dir, 'tour_videos')
            os.makedirs(export_dir, exist_ok=True)
            out_filename = f"Tour_540_Innova_{self.sequence_code}_export.{ext}"
            out_disk_path = os.path.join(export_dir, out_filename)

            cmd = ['ffmpeg', '-y', '-threads', '0', '-i', in_path] + codec_args + [out_disk_path]
            subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            if not os.path.isfile(out_disk_path) or os.path.getsize(out_disk_path) == 0:
                raise UserError(_("No se pudo convertir el video al formato %s. Verifica el archivo de origen.") % ext.upper())

            with open(out_disk_path, 'rb') as outf:
                out_bytes = outf.read()

            exp_att = self.env['ir.attachment'].create({
                'name': out_filename,
                'type': 'binary',
                'datas': base64.b64encode(out_bytes),
                'res_model': self._name,
                'res_id': self.id,
                'mimetype': mime,
            })
            self.write({
                'export_attachment_id': exp_att.id,
                'export_disk_path': out_disk_path,
                'render_log': ((self.render_log or '') + f"\n[{fields.Datetime.now()}] Exportado a .{ext.upper()}: {out_disk_path} ({len(out_bytes) // 1024} KB)").strip(),
            })

            return {
                'type': 'ir.actions.act_url',
                'url': f"/web/content/{exp_att.id}?download=true",
                'target': 'self',
            }
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)


class InnovaTourVideoScene(models.Model):
    _name = 'innova.tour.video.scene'
    _description = 'Escena de Guion Automatizado de Video Tour'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Orden', default=10)
    project_id = fields.Many2one('innova.tour.video.project', string='Proyecto Video', required=True, ondelete='cascade')
    stage_code = fields.Selection([
        ('engineering', 'Diseño de Ingeniería'),
        ('quotation', 'Generación de Cotización'),
        ('approval', 'Aprobación / Confirmación'),
        ('purchasing', 'Compras / Abastecimiento'),
        ('manufacturing', 'Producción / Planta MRP'),
        ('native_view', 'Vista / Menú Nativo Odoo'),
        ('custom', 'Escena Personalizada'),
    ], string='Etapa del Flujo', required=True, default='engineering')
    name = fields.Char(string='Título Escena', required=True)
    narration_text = fields.Text(string='Guion de Locución y Subtítulos', required=True)
    custom_audio_file = fields.Binary(string='Audio Locutor Opcional (WAV/MP3)', attachment=True)
    custom_audio_filename = fields.Char(string='Nombre Archivo Audio')
    target_menu_or_url = fields.Char(string='Ruta Web Odoo Inteligente', default='/web')
    target_model_name = fields.Char(string='Modelo Técnico Odoo')
    target_res_id = fields.Integer(string='ID Registro Objetivo')
    view_mode = fields.Selection([
        ('form', 'Formulario'),
        ('list', 'Lista'),
        ('kanban', 'Kanban'),
    ], string='Vista', default='form')
    auto_create_tx = fields.Boolean(string='Transacción Real', default=True)
    default_vals_json = fields.Text(string='JSON Valores', default='{}')
    min_duration_sec = fields.Float(string='Duración Mínima (seg)', default=7.0, digits=(6, 1))
    actual_duration_sec = fields.Float(string='Duración Real (seg)', default=7.0, digits=(6, 1))
    highlight_selector = fields.Char(string='Selector CSS a Resaltar')
    click_action_selector = fields.Char(string='Acción Clic Opcional')
    captured_screenshot = fields.Binary(string='Captura / Fotograma Clave', attachment=True)
