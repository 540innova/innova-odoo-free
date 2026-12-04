# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Acristalamiento Compuesto DVH / Termopanel (3 Capas MRP)',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Configuración de Termopanel DVH (Cristal Exterior + Separador/Desecante/Sellado + Cristal Interior) en celdas y esquemas con explosión automática de 3 componentes independientes en mrp.bom y mrp.production.',
    'description': """
540 Innova Pro - Composite Insulating Glass Unit (DVH / IGU) 3-Layer MRP Explosion (Odoo 17-20 CE & EE)
========================================================================================================
* Reusable DVH / IGU Composition Catalog (`innova.dvh.composition`) defining Outer Glass (`m²`), Air Spacer + Desiccant + Butyl/Polysulfide Sealant (`linear meters = 2*(W+H)`), and Inner Glass (`m²`), plus total unit thickness (`mm`) and weight (`kg/m²`).
* Multi-cell designer (`innova.scheme.cell`) and scheme line (`product.scheme.line`) DVH configuration with 1-click preset selection or custom 3-layer specification.
* Automatic 3-component recipe explosion (`_expand_dvh_lines_to_three_components`) into independent `product.scheme.line` records so `mrp.bom` and `mrp.production` (`move_raw_ids`) reserve, cost, and consume Outer Glass, Linear Spacer/Sealant, and Inner Glass separately.
* Workshop thermal/QR label integration (`innova_workshop_labels`) identifying `[CARA EXT. DVH]` and `[CARA INT. DVH]` panes with individual thickness.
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
        'mrp',
        'innova_pro_enterprise',
        'innova_workshop_labels',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/dvh_compositions_data.xml',
        'views/dvh_composition_views.xml',
        'views/dvh_scheme_cell_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
