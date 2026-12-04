# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Mecanizados y Destajes Paramétricos en PDF (WC-MECANIZADO)',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Reglas paramétricas de fresado, cerradura, desagües, destajes y bisagras con coordenadas exactas en mm y diagramas longitudinales acotados en el PDF A4 de WC-MECANIZADO.',
    'description': """
540 Innova Pro - Parametric Machining & Notching Coordinates in Workorder PDF (Odoo 17-20 CE & EE)
==================================================================================================
* Master Parametric Machining Rules (`innova.machining.rule`) with AST coordinate formulas (`L`, `W`, `H`, `O`, `FC`) for lock mortises (`1050 mm`), drainage slots (`100 mm` & `L - 100 mm`), meeting notches (`0` & `L - 25 mm`), hinge pockets (`150 mm` & `L - 150 mm`), sliding latches, and projecting arm slots.
* Automatic calculation per Work Order (`innova.workorder.machining.op`) and direct integration into `mrp.workorder.action_regenerate_workorder_instructions()` (`WC-MECANIZADO`).
* Generates dimensioned longitudinal bar diagrams in HTML (`innova_instruction_html`) and native A4 Landscape PDF (`innova_worksheet_pdf`) with exact millimeter coordinates, Y-offsets, slot dimensions, and router bit diameters.
* Exposes machining coordinates to `innova_cnc_postprocessor` for CNC machining centers.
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
        'mrp',
        'stock',
        'innova_pro_enterprise',
        'innova_cnc_postprocessor',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/machining_rules_data.xml',
        'views/machining_rule_views.xml',
        'views/workorder_machining_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
