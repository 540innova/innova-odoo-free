# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Generador Inteligente de Plantillas Compuestas Multi-Mercado',
    'version': '17.0.1.1.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Generador a pantalla completa con edición celda por celda, SVG en vivo, validaciones de ingeniería y 60 plantillas estandarizadas multi-mercado (Bolivia, LATAM, Europa EN, USA NFRC y Fachadas).',
    'description': '''
540 Innova Pro - Intelligent Multi-Market Compound Template Generator v1.1.0 (Odoo 17-20 CE & EE)
=================================================================================================
* Full-screen 2-panel UX (`target="current"`) with 1-click quick presets, offline Technical NLP Parser, step-by-step architectural builder, and live bidirectional cell-by-cell grid editing.
* Real-time Live SVG Vector Preview with KPI cards (Glass m², Estimated Glass Weight kg, Frame Perimeter m, Dividers m, Max Leaf Weight kg).
* Constructive Engineering Validations: dimensional limits, minimum manufacturable opening (280mm), ergonomic sash limits (1100x2450mm), casement aspect ratio check, per-leaf glass weight limit (60kg/85kg), low sill safety glass advisory (<900mm), and duplicate code detection.
* 60 standardized multi-market templates (22 Bolivia/LATAM, 14 Europe EN, 12 North America NFRC/AAMA, 12 Global Curtain Walls & Facades) + 29 international cell typologies.
    ''',
    'author': '540 Innova',
    'maintainer': '540 Innova',
    'website': 'https://www.540innova.com',
    'support': 'odoo@540innova.com',
    'license': 'OPL-1',
    'depends': [
        'base',
        'mail',
        'sale_management',
        'innova_pro_enterprise',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/multimarket_cell_types_data.xml',
        'wizard/compound_template_generator_views.xml',
        'wizard/compound_catalog_seed_wizard_views.xml',
        'views/compound_template_inherit_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
