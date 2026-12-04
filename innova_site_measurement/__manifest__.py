# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Órdenes de Medición Previa en Obra',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Órdenes de medición en obra en 3 puntos, cálculo de desplome y holguras, alerta de tolerancia y actualización directa a ingeniería antes de fabricar.',
    'description': '''
540 Innova Pro - Site Measurement Orders (Odoo 17-20 CE & EE)
=============================================================
* Generates Site Measurement Orders in 1 click from Sale Orders with parametric designs (`product.scheme.design`).
* 3-point opening measurement (Top/Mid/Bottom width & Left/Mid/Right height), automatic minimum effective opening, plumb deviation, and installation clearance deductions.
* Automatic variation/tolerance check vs. quoted dimensions with commercial re-quote alerts.
* Controlled approval workflow that injects final manufacturing dimensions directly into `product.scheme.design` and `sale.order.line`, recalculating engineering automatically.
* Optional MRP guardrail preventing confirmation/production without approved site measurements.
* Printable Field Measurement Sheet & Signed Final Dimensions Certificate (QWeb PDF).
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
        'innova_pro_enterprise',
    ],
    'data': [
        'security/measurement_security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'report/site_measurement_report.xml',
        'views/site_measurement_views.xml',
        'views/sale_order_scheme_views.xml',
        'views/res_config_settings_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
