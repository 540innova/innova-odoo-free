# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Recorrido y Demostración Automatizada de Arquitectura de Módulos',
    'version': '17.0.1.0.0',
    'category': 'Productivity/Knowledge',
    'summary': 'Módulo de recorrido guiado y apertura interactiva de cada subsistema de 540 Innova Pro con explicación técnica y funcional en español.',
    'description': """
540 Innova Pro - System Architecture Tour & Refactor Demo (Odoo 17-20 CE & EE)
==============================================================================
* Automated System Tour (`innova.system.tour.refactor`):
  - Interactive walkthrough across all 540 Innova Pro satellite modules.
  - Automatically opens interfaces, displays main components, and details technical and business functionality in Spanish.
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
        'innova_shopfloor_mes_kiosk',
        'innova_automated_video_tutorials',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/system_tour_data.xml',
        'views/system_tour_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
