# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Paquete de Ingeniería Especializada (Muro Cortina Facetado, Sub-Ensambles MRP, Precios Masivos y Guillotina)',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Muro cortina facetado por losa, aireadores/celosías regulables, barras antipánico, asistente de sub-ensambles multinivel MRP, actualización masiva de precios y compensadores helicoidales de guillotina.',
    'description': """
540 Innova Pro - Specialized Niche Engineering Pack (Odoo 17-20 CE & EE)
=========================================================================
Closes all 4 specialized niche capabilities against legacy fenestration software:
1. Curtain Wall Faceted Slab Joints (`innova.facade.slab.joint`), Adjustable Louver Aerators (`aerator_mode`), and Panic Exit Hardware (`panic_hardware_mode`) with automatic BOM recipe injection.
2. Multi-Level Sub-Assembly Wizard (`innova.subassembly.wizard`) to convert designer recipe components into manufacturable `product.template` + `mrp.bom` sub-assemblies.
3. Mass Price & Cost Update Wizard (`innova.mass.price.update.wizard`) by Extruder, Series, Supplier, or kg base rate with live preview before committing.
4. Guillotine Sash Weight & Spiral Balance Calculator (`guillotine_sash_weight_kg`, `spiral_balance_color_code`, `spiral_balance_qty`) with automatic injection into `product.scheme.line`.
    """,
    'author': '540 Innova',
    'maintainer': '540 Innova',
    'website': 'https://www.540innova.com',
    'support': 'odoo@540innova.com',
    'license': 'OPL-1',
    'depends': [
        'base',
        'product',
        'sale_management',
        'mrp',
        'purchase',
        'innova_pro_enterprise', 'innova_op_complements_glazing',
        'innova_extruders_library',
    ],
    'data': [
        'security/ir.model.access.csv',
        'wizards/subassembly_wizard_views.xml',
        'wizards/mass_price_update_wizard_views.xml',
        'views/niche_engineering_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
