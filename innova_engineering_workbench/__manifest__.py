# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Workbench de Ingeniería 540 (Interfaz Unificada 3 Paneles & Roles)',
    'version': '17.0.1.1.1',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Interfaz unificada OWL de 3 paneles en tiempo real como vista predeterminada para comerciales/cotizadores, con enrutamiento inteligente por rol (`get_view`) y autoguardado instantáneo en creación.',
    'description': """
540 Innova Pro - Unified 3-Panel Engineering Workbench & Role-Based Routing (Odoo 17-20 CE & EE)
===============================================================================================
* Role-Based Form Routing (`get_view` on `product.scheme.design` + `res.users` preferences):
  - Security Group `innova_engineering_workbench.group_innova_advanced_engineering` ("540 Innova Pro: Ingeniería Avanzada — Ficha Multipestaña Completa").
  - User UI preference `innova_default_design_ui` (`auto`, `workbench`, `classic`): commercial/sales users automatically open the 3-Panel Workbench by default, while advanced engineers open the full multi-tab sheet, with 1-click toggling between both views.
* Instant Draft Auto-Save on New Design Creation: modifying any parameter in the 3 panels on an unsaved record automatically creates the draft and activates live 2D/3D rendering, cascade rules, and costing.
* High-speed single-screen OWL Engineering Workbench (`innova_engineering_workbench`) unifying Geometry, Live 2D SVG / 3D WebGL CAD Viewport + Glazing/DVH, and Hierarchical Cascade Properties.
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
        'innova_pro_enterprise', 'innova_formula_studio',
        'innova_cascade_property_matrix',
        'innova_op_complements_glazing',
        'innova_dvh_thermo_mrp',
        'innova_structural_wind',
        'innova_interactive_3d_viewer',
    ],
    'data': [
                'security/workbench_security.xml',
        'views/res_users_views.xml',
        'views/workbench_views.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'innova_engineering_workbench/static/src/scss/engineering_workbench.scss',
            'innova_engineering_workbench/static/src/xml/engineering_workbench.xml',
            'innova_engineering_workbench/static/src/js/engineering_workbench.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
