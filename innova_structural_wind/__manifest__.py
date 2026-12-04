# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Cálculo Estructural de Inercia (Ix, Iy) y Presión de Viento',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Verificación estructural de rigidez a flexión (Ix, Iy en cm4), cálculo automático de presión de viento por altura y semáforo rojo/ámbar/verde (L/200 y L/300) en diseños y cotizaciones.',
    'description': """
540 Innova Pro - Structural Inertia (Ix, Iy) & Wind Load Deflection Verification (Odoo 17-20 CE & EE)
====================================================================================================
* Adds structural section properties (`is_structural_profile`, `moment_of_inertia_ix_cm4`, `moment_of_inertia_iy_cm4`, `section_modulus_wx_cm3`) on `product.template` with automatic default seeding by `product.serie`.
* Calculates dynamic wind pressure (`q` in Pa and kgf/m²) by building height (`building_height_m`), basic wind speed (`km/h`), and terrain exposure (`urban`, `suburban`, `open_coastal`), or allows manual pressure entry.
* Computes required moment of inertia `Ireq` (`5 * q * b * L^4 / (384 * E * f_max)`) for both single schemes and multi-cell compound mullions/transoms under `L/200` (monolithic glass) or `L/300` (IGU/DVH & curtain wall) deflection limits.
* Real-time Traffic-Light Visual Alerts (`ok` Green, `warning` Amber, `fail` Red) in `product.scheme.design`, `sale.order`, and `sale.order.line`, plus one-click structural profile auto-suggestion (`action_suggest_structural_profile`) and optional quotation confirmation guardrail.
    """,
    'author': '540 Innova',
    'maintainer': '540 Innova',
    'website': 'https://www.540innova.com',
    'support': 'odoo@540innova.com',
    'license': 'OPL-1',
    'depends': [
        'base',
        'mail',
        'product',
        'sale_management',
        'innova_pro_enterprise',
        'innova_engineering_generator',
    ],
    'data': [
        'views/settings_menu_inject.xml',
        'data/structural_profiles_data.xml',
        'views/product_template_structural_views.xml',
        'views/scheme_structural_views.xml',
        'views/sale_order_structural_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
