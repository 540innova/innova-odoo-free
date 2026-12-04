# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Terminal Kiosco MES de Planta (Escaneo QR, Tiempos Reales y Re-Corte Urgente)',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Interfaz táctil OWL de kiosco en planta por estación (Corte, CNC, Armado, Acristalamiento, Embalaje) con escaneo QR, tiempos reales y reposición urgente por rotura.',
    'description': """
540 Innova Pro - Shopfloor MES Touch Kiosk (Odoo 17-20 CE & EE)
=================================================================
* Shopfloor Workstations (`innova.shopfloor.station`): Cutting, CNC Machining, Assembly, Glazing/DVH, and Quality/Packing stations linked to `mrp.workcenter` and `hr.employee`.
* Real-Time QR Scan & Productivity Logging (`innova.shopfloor.scan.log`):
  - Supports `MO:<name>|WO:<id>|ITEM:<code>`, `RET-YYYY-XXXXX`, and direct Manufacturing Order / Scheme codes.
  - Starts/finishes `mrp.workorder` stages and logs actual operator duration.
* Emergency Breakage & Urgent Re-Cut Ticket (`innova.shopfloor.breakage.ticket`):
  - 2-tap touch modal for glass/profile breakage reporting.
  - Automatically generates an urgent replenishment picking / MO alert and inserts a priority glass re-cut job in `innova.glass.nesting.job` when available.
* Touch-First OWL Client Action (`innova_shopfloor_mes_kiosk.ShopfloorKioskAction`) with 100% local assets.
    """,
    'author': '540 Innova',
    'maintainer': '540 Innova',
    'website': 'https://www.540innova.com',
    'support': 'odoo@540innova.com',
    'license': 'OPL-1',
    'depends': [
        'base',
        'mrp',
        'stock',
        'hr',
        'innova_pro_enterprise',
        'innova_glass_nesting_2d',
        'innova_offcut_mrp_bridge',
        'innova_cnc_postprocessor',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/mes_sequences_and_stations.xml',
        'views/shopfloor_mes_views.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'innova_shopfloor_mes_kiosk/static/src/scss/shopfloor_kiosk.scss',
            'innova_shopfloor_mes_kiosk/static/src/js/shopfloor_kiosk.js',
            'innova_shopfloor_mes_kiosk/static/src/xml/shopfloor_kiosk.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
