# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Generador Inteligente de Diseños de Ingeniería Multi-Mercado',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Generador automatizado de Diseños de Ingeniería (product.scheme.design) con Series, Tipologías y Recetas AST para Bolivia, Sudamérica, Europa EN, Norteamérica NFRC y Muro Cortina.',
    'description': """
540 Innova Pro - Intelligent Multi-Market Engineering Design Generator (Odoo 17-20 CE & EE)
===========================================================================================
* Standardized Multi-Market Series (`product.serie`) and Technical Typologies (`product.typology` + `product.tipologia`) for Bolivia & South America (L20, L25, L30, Suprema, Probba, Módena, Herrero, A30 New, PVC-60), Europe EN (PVC Canal 16, RPT-65/75, Lift & Slide), North America NFRC/AAMA (Vinyl Thermal, Aluminum TB), and Global Curtain Walls (CW-STICK-50, SF-100).
* Full-screen 2-panel Guided Engineering Generator (`innova.engineering.design.generator`) with 1-click presets, offline Semantic NLP Parser integrated with `product.scheme.ai.knowledge`, editable AST formula breakdown lines, Live 2D SVG Vector Preview, and real-time cost/price/weight KPIs.
* Constructive Engineering Validations: glass thickness vs. glazing channel depth (`Ee`), max glass weight per leaf (60kg/85kg), ergonomic sash dimensions & aspect ratio, and recipe completeness checks.
* One-click Regional Catalog Seeder (`innova.engineering.catalog.seed.wizard`) populating Series, Technical Typologies with base recipes, Commercial Catalog, and Master Engineering Designs.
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
        'innova_pro_enterprise',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/multimarket_engineering_data.xml',
        'wizard/engineering_design_generator_views.xml',
        'wizard/engineering_catalog_seed_wizard_views.xml',
        'views/engineering_inherit_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
