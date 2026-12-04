# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Etiquetas Térmicas y QR de Corte para Planta',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Etiquetas térmicas (100x50mm, 70x35mm) y hojas A4 (3x8) con código QR único por pieza de perfil, vidrio y abertura armada para taller.',
    'description': '''
540 Innova Pro - Workshop Cut & Assembly Thermal/QR Labels (Odoo 17-20 CE & EE)
================================================================================
* 1-click Workshop Label Batch generation from Sale Orders, Manufacturing Orders, Work Orders, and Engineering Designs (`product.scheme.design`).
* Automatic unit expansion (`qty x multiplier` -> `Piece 1/N`) with unique scannable QR codes (`ETQ-YYYY-XXXX-001`) per physical piece.
* Separate classification and technical data for Profiles (`cut_length_mm`, `45°/45°` Miter or `90°/90°` Straight angles, series, color), Glass panes (`cut_width x cut_height`, thickness, weight), and Assembled Units.
* Selective reprinting of damaged pieces without wasting full batches, tracking `print_count` and station progression (`pending -> printed -> cut -> assembled -> dispatched`).
* 3 native QWeb PDF formats using `/report/barcode/`: Thermal Standard 100x50mm, Thermal Compact Profiles 70x35mm, and A4 3x8 (24-label) Grid Sheet.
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
        'mrp',
        'stock',
        'innova_pro_enterprise',
        'innova_site_measurement',
    ],
    'data': [
        'security/label_security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'report/workshop_label_reports.xml',
        'wizard/label_generate_wizard_views.xml',
        'views/workshop_label_views.xml',
        'views/inherit_buttons_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
