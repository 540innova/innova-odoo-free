# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Generador Automatizado de Videos Tour y Tutoriales MP4 (Voz Humana & Subtítulos)',
    'version': '17.0.1.0.0',
    'category': 'Productivity/Media',
    'summary': 'Automatiza la ejecución y grabación en video MP4 del flujo completo (Diseño Ingeniería → Cotización → Aprobación → Compras → Producción MRP) con locución de voz humana seleccionable y subtítulos parametrizables.',
    'description': """
540 Innova Pro - Automated End-to-End Video Tour & Tutorial Generator (Odoo 17-20 CE & EE)
===========================================================================================
* End-to-End ERP Workflow Orchestration & Recording:
  1. Engineering Design (`product.scheme.design` / Workbench)
  2. Commercial Quotation Generation (`sale.order`)
  3. Order Approval & Procurement Trigger (`action_confirm`)
  4. Missing Materials Purchasing (`purchase.order`)
  5. Workshop Manufacturing Execution (`mrp.production` / `mrp.workorder`)
* Human Voice Narration Presets (`innova.tour.voice.preset`):
  - Selectable male/female neural voices (Spanish LatAm/Spain, English, Portuguese), speaking rate, pitch, offline TTS fallback (`espeak-ng`), or custom human voiceover audio files per scene.
* Fully Parameterized Subtitles (`.srt` + FFmpeg ASS burn-in):
  - Configurable font family, size, text HEX color, background box HEX color, opacity, and screen alignment (bottom/top/middle).
* Automated Headless Browser Capture (Playwright/Chromium) + FFmpeg Ken Burns Slide Fallback + HTML5 Video Preview Player inside Odoo.
    """,
    'author': '540 Innova',
    'maintainer': '540 Innova',
    'website': 'https://www.540innova.com',
    'support': 'odoo@540innova.com',
    'license': 'OPL-1',
    'depends': [
        'base',
        'mail',
        'sale_management',
        'purchase',
        'mrp',
        'stock',
        'innova_pro_enterprise',
        'innova_engineering_workbench',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/tour_video_presets_data.xml',
        'views/tour_video_views.xml',
        'views/menu_views.xml',
    ],
    'assets': {'web.assets_backend': ['innova_tour_video/static/src/js/live_tour_player.js', 'innova_tour_video/static/src/xml/live_tour_player.xml']},
    'installable': True,
    'application': False,
    'auto_install': False,
}
