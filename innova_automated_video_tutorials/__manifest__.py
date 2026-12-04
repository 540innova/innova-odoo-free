# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Estudio Automatizado de Videotutoriales con Locución en Español (Mujer / Varón)',
    'version': '17.0.1.0.0',
    'category': 'Productivity/Knowledge',
    'summary': 'Grabación automatizada de flujos críticos de Odoo con locución en español (voz femenina, masculina o diálogo alternado), subtítulos .srt y exportación de video.',
    'description': """
540 Innova Pro - Automated Spanish Video Tutorials Studio (Odoo 17-20 CE & EE)
==============================================================================
* Automated Process Scripts & Scenes (`innova.video.tutorial` & `innova.video.tutorial.scene`):
  - Preloaded end-to-end scripts for Commercial Workbench, Structural/Thermal Lab, MRP/CNC/Offcuts, and Shopfloor MES / B2B Dealer Portal.
  - Spanish Voice Selection: Female (`female`), Male (`male`), or Alternating Dialogue (`dialogue`) with adjustable speech speed (`0.85` to `1.25`).
* Hybrid Browser & Server Recording Engine (`innova_automated_video_tutorials.AutoVideoRecorderAction`):
  - Automatically navigates through target actions, displays synchronized Spanish lower-third subtitles, highlights UI elements, speaks via Spanish TTS, and captures HD/Full-HD `.webm`/`.mp4` video via `MediaRecorder` / Offscreen Canvas.
  - Optional server-side neural TTS (`edge-tts` / `gtts`) + `ffmpeg` synthesis when installed on Linux host.
* Export & Sharing:
  - Saves recorded video directly in Odoo (`video_file`), generates synchronized `.srt` subtitles (`action_generate_srt_subtitles`), and exports a complete training `.zip` bundle (`action_export_tutorial_bundle`).
    """,
    'author': '540 Innova',
    'maintainer': '540 Innova',
    'website': 'https://www.540innova.com',
    'support': 'odoo@540innova.com',
    'license': 'OPL-1',
    'depends': [
        'base',
        'web',
        'innova_pro_enterprise',
        'innova_interactive_user_manual',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/video_sequence.xml',
        'data/default_video_tutorials.xml',
        'views/video_tutorial_views.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'innova_automated_video_tutorials/static/src/scss/video_recorder.scss',
            'innova_automated_video_tutorials/static/src/js/video_recorder.js',
            'innova_automated_video_tutorials/static/src/xml/video_recorder.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
