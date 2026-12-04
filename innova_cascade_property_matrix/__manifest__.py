# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Matriz de Cascada Jerárquica de Propiedades (OP 2.1)',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Motor de doble condicionamiento matricial y cascada automática de perfiles subordinados, contravidrios, burletes y herrajes al cambiar propiedades maestras o espesor de vidrio/DVH.',
    'description': """
540 Innova Pro - Hierarchical Property Cascade & Double-Conditioning Matrix (Odoo 17-20 CE & EE)
================================================================================================
* Eliminates manual recipe grid (`product.scheme.line`) edits when switching opening parameters, glass thickness, or master profiles.
* Double-Conditioning Property Matrix (`innova.property.cascade.rule` + `innova.property.cascade.line`):
  - Context Conditions: `serie_id`, `opening_type_filter` (`corrediza`, `batiente`, `proyectante`, `guillotina`, `fijo`), `threshold_filter` (`with_threshold` Window vs `without_threshold` Door), `glazing_category` (`simple` <= 8mm vs `dvh` > 8mm).
  - Trigger Role: `meeting_stile`, `sash_stile`, `frame_profile`, `glass_thickness`.
  - Subordinate Reassignment Targets: `sash_horiz` (Top/Bottom Sash), `sash_transom`, `sash_lateral`, `glazing_bead`, `gaskets` (linked to `innova.glazing.bead.rule`), `hardware_lock` (Casement Latch vs Door Lock + Handle), and `hardware_hinge` (Hinges / Rollers).
* Live `@api.onchange` & recalculation hook on `product.scheme.design` with master selectors (`master_meeting_stile_id`, `glazing_spec_mode`, `auto_cascade_profiles`) and visual audit log (`cascade_log_html`).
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
        'innova_op_complements_glazing',
        'innova_dvh_thermo_mrp',
        'innova_extruders_library',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/cascade_matrix_data.xml',
        'views/cascade_matrix_views.xml',
        'views/scheme_cascade_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
