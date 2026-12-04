# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Librería Oficial de Extrusoras Regionales e Internacionales',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Catálogos completos instalables por país/marca (Aluar, Hydro Rotonda 640/HA62, Tecnoperfiles, Rehau y Piel de Vidrio Andina) con matrices, pesos lineales (kg/m) e inercias Ix, Iy.',
    'description': """
540 Innova Pro - Regional & International Extruders Library (Odoo 17-20 CE & EE)
=================================================================================
* Complete preloaded extruder brands (`innova.extruder.brand`) and profile die matrices (`innova.extruder.profile.spec`) with linear weights (`kg/m`), painting perimeters (`mm`), and section moments of inertia (`Ix`, `Iy` in `cm4`, `Wx` in `cm3`).
* Includes 5 major catalogs:
  1. ALUAR: Herrero (`ALUAR-HER`), Módena (`ALUAR-MOD`), Módena 2/RPT (`ALUAR-MOD2`), A30 New (`ALUAR-A30`), A40 (`ALUAR-A40`).
  2. HYDRO EXTRUSION: Rotonda 640 (`HYDRO-R640`), Rotonda 750 (`HYDRO-R750`), HA62 (`HYDRO-HA62`), HA110 (`HYDRO-HA110`).
  3. TECNOPERFILES (PVC): Prime (`TECNO-PRIME`), Jumbo (`TECNO-JUMBO`), Ecolife (`TECNO-ECOLIFE`), Advance (`TECNO-ADVANCE`).
  4. REHAU (PVC): Euro-Design 60 (`REHAU-EURO60`), Synego (`REHAU-SYNEGO`), Geneo (`REHAU-GENEO`), High-Design (`REHAU-HD`).
  5. PIEL DE VIDRIO & MURO CORTINA ANDINA / BOLIVIA: L20/L25/L30/Suprema Andina, Stick PV50 (80/100/125/150mm), Muro Cortina MC60.
* Selective country/brand installer wizard (`innova.extruder.install.wizard`) idempotently generating `product.serie`, `product.template` (with `Ix`, `Iy`, `weight`, color tracking), `product.typology`, and ready-to-quote `product.scheme.design` masters.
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
        'stock',
        'sale_management',
        'innova_pro_enterprise',
        'innova_engineering_generator',
        'innova_structural_wind',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/extruders_catalog_data.xml',
        'wizard/extruder_install_wizard_views.xml',
        'views/extruder_catalog_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
