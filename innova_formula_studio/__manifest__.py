# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Generador, Simulador e Inyector de Fórmulas',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Engineering',
    'summary': 'Constructor guiado de fórmulas paramétricas, simulador multi-medida e inyección directa en recetas y diseños de ingeniería.',
    'description': """
540 Innova Pro - Parametric Formula Studio & Simulator
======================================================
* Visual & guided parametric formula builder (W, A, H, O, GP, PC, EE, N, Av, Hv, sin/cos/tan).
* Real-time multi-size simulator (5 standard sizes + bar length & negative cut validation).
* Direct injection into Technical Recipes (product.typology.line) and Engineering Designs (product.scheme.line) with automatic recalculation.
    """,
    'author': '540 Innova',
    'website': 'https://www.540innova.com',
    'license': 'OPL-1',
    'depends': ['innova_pro_enterprise'],
    'data': [
        'security/ir.model.access.csv',
        'data/formula_studio_data.xml',
        'wizard/formula_studio_wizard_views.xml',
        'views/formula_studio_views.xml',
    ],
    'installable': True,
    'application': False,
}
