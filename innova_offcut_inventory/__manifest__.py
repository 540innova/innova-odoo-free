# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Inventario de Retazos y Sobrantes (Offcuts)',
    'version': '17.0.1.0.0',
    'category': 'Inventory/Inventory',
    'summary': 'Gestión e inventario trazable de retazos 1D (perfiles aluminio/PVC) y 2D (planchas vidrio) con reserva prioritaria, división automática (split) y etiquetas QR.',
    'description': '''
540 Innova Pro - Offcut & Remnant Inventory (Odoo 17-20 CE & EE)
================================================================
* Traceable inventory of reusable 1D linear offcuts (aluminium/PVC/wood profiles by series & color) and 2D glass sheet offcuts (with 90° rotation matching).
* Automatic unique code sequence (`RET-YYYY-XXXXX`) and printable 100x50mm thermal QR/Barcode workshop labels.
* Batch matching & reservation wizard (`innova.offcut.match.wizard`) from Sale Orders and Manufacturing Orders.
* Consumption wizard (`innova.offcut.consume.wizard`) with automatic offcut split (creates child remnant if above threshold, or scraps remainder).
* Proportional valuation, cumulative savings KPIs, and configurable thresholds in Inventory Settings.
    ''',
    'author': '540 Innova',
    'maintainer': '540 Innova',
    'website': 'https://www.540innova.com',
    'support': 'odoo@540innova.com',
    'license': 'OPL-1',
    'depends': [
        'base',
        'mail',
        'stock',
        'mrp',
        'sale_management',
        'innova_pro_enterprise',
        'innova_site_measurement',
    ],
    'data': [
        'security/offcut_security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'report/offcut_label_report.xml',
        'wizard/offcut_consume_wizard_views.xml',
        'wizard/offcut_match_wizard_views.xml',
        'views/innova_offcut_views.xml',
        'views/sale_mrp_inherit_views.xml',
        'views/res_config_settings_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
