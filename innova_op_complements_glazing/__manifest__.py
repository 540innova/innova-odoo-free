# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Complementos Perimetrales, Contravidrios Automáticos y Tipologías OP 2.1',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Selección automática de junquillos/burletes U y Cuña (1-7mm), tapajuntas (corte E/I), premarcos excluyentes, mosquiteros, paños fijos trapezoidales, vidrio repartido y cortina de enrollar.',
    'description': """
540 Innova Pro - Perimeter Complements, Automatic Glazing Beads/Gaskets & OP 2.1 Special Typologies (Odoo 17-20 CE & EE)
=======================================================================================================================
* Automatic Glazing Bead & Gasket Selection (`innova.glazing.bead.rule`): computes internal wedge thickness (`Ee - glass_thickness - outer_gasket`) and injects matching straight/curved glazing beads (`2*(W+H)`) plus U-gaskets or 1-7mm wedge gaskets.
* Perimeter Complements on `product.scheme.design`:
  - Trims / Tapajuntas (`full`, `arch`, `top_bottom`, `sides`, `inverted_e` 45° inverted miter for coupled assemblies) + fixing clips every 400mm.
  - Subframes / Premarcos (`full`, `arch`) with OP 2.1 mutual exclusion rule automatically disabling direct masonry anchors (`use_direct_anchors = False`).
  - Mosquito Screens / Mosquiteros (`fixed_cavity` SIN c/TelaMosq, `fixed_frame`, `sliding_1leaf`, `sliding_2leaves`) with automatic frame, corners, mesh (`m²`), and spline (`m`).
* OP 2.1 Special Typologies:
  - Trapezoidal Fixed Window (`quadrilateral_shape = 'trapezoid'`) computing sloped lintel length `sqrt(W^2 + (H1-H2)^2)`, non-90° miter angles, and exact trapezoidal glass area.
  - Divided Lights / Vidrio Repartido (`equal` H×V grid or `alternating` 3/5/7 modules).
  - Integrated Roller Shutter / Cortina de Enrollar (side guides, center guide if W > 2200mm, box, octagonal shaft, belt kit, and slats).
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
        'innova_dvh_thermo_mrp',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/glazing_beads_data.xml',
        'views/glazing_bead_rule_views.xml',
        'views/scheme_complements_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
