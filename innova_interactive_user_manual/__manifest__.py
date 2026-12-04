# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Manual de Usuario Interactivo, Responsive y Auto-Evolutivo',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Manual de usuario vivo, responsive y auto-alimentado por introspección de módulos innova_* instalados, flujo paso a paso Comercial -> Ingeniería -> Planta -> Obra, navegación directa y reporte PDF.',
    'description': """
540 Innova Pro - Interactive Self-Evolving Ecosystem User Manual (Odoo 17-20 CE & EE)
======================================================================================
* Dynamic Ecosystem Introspection (`innova.manual.chapter` + `innova.manual.topic`): inspects installed `innova_%` modules (`ir.module.module`), menus (`ir.ui.menu`), actions (`ir.actions.act_window`), and models (`ir.model`), automatically updating documentation whenever new modules or features are installed or upgraded.
* Covers all 8 End-to-End Operational Pipeline Steps (Commercial -> Engineering -> Plant -> Site) plus dynamic extension chapters for newly added modules, preserving user custom notes (`is_custom_note = True`).
* Responsive OWL Client Action (`InnovaInteractiveManualClientAction`):
  - Real-time search bar + Role Filter (All, Sales/Quotation, Engineering, Workshop/CNC, Site Installation) + active modules counter + 1-click Sync button.
  - Left Pipeline Navigator (Steps 1 to 8 + Extensions) with reading progress tracker.
  - Center Step-by-Step Guide with Engineering Formulas, Native Odoo Integration badges (`sale_management`, `mrp`, `stock`, `purchase`, `account`), and direct 1-click navigation buttons (`doAction`) to open real Odoo screens.
  - Right Quick FAQ / Semantic Helper & Full QWeb PDF Manual Export (`action_report_innova_ecosystem_manual`).
* 100% self-contained local OWL assets (`static/src/`) with zero external CDN dependencies.
    """,
    'author': '540 Innova',
    'maintainer': '540 Innova',
    'website': 'https://www.540innova.com',
    'support': 'odoo@540innova.com',
    'license': 'OPL-1',
    'depends': [
        'base',
        'web',
        'mail',
        'product',
        'sale_management',
        'innova_pro_enterprise',
    ],
    'data': [
        'security/ir.model.access.csv',
        'report/manual_pdf_report.xml',
        'views/interactive_manual_views.xml',
        'views/menu_views.xml',
        'data/manual_sync_data.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'innova_interactive_user_manual/static/src/scss/interactive_manual.scss',
            'innova_interactive_user_manual/static/src/xml/interactive_manual.xml',
            'innova_interactive_user_manual/static/src/js/interactive_manual.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
