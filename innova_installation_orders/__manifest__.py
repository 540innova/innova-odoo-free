# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Órdenes de Instalación, Cuadrillas y Actas Firmadas',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Seguimiento de instalación en obra, cuadrillas de montaje, checklist técnico por abertura, incidencias en sitio y actas de entrega firmadas (PDF).',
    'description': '''
540 Innova Pro - Installation Orders, Teams, Incidents & Signed Handover Certificates (Odoo 17-20 CE & EE)
========================================================================================================
* 1-click Installation Order creation from Sale Orders, automatically pulling approved site measurement dimensions (`innova_site_measurement`) and parametric designs (`product.scheme.design`).
* Installation Crews / Teams (`innova.installation.team`) with crew leader, installers, vehicle assignment, and performance KPIs.
* Per-opening quantitative progress (ordered, delivered, installed, pending) and 6-point technical installation checklist with photo evidence.
* On-site Incident tracking (`innova.installation.incident`) with severity levels, before/after photos, and closure guardrail blocking final sign-off while high/critical incidents remain open.
* Digital signature capture (`widget="signature"`) and dual QWeb PDF Handover Certificate (Partial or Final Delivery Certificate).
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
        'stock',
        'innova_pro_enterprise',
        'innova_site_measurement',
    ],
    'data': [
        'security/installation_security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'report/installation_certificate_report.xml',
        'views/installation_team_views.xml',
        'views/installation_incident_views.xml',
        'views/installation_order_views.xml',
        'views/sale_order_inherit_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
