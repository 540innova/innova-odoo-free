# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Costeo Industrial OP 2.1, Conjuntos Acoplados y Consolidación de Compras',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Mano de obra paramétrica (Fijo+m² y por tareas P1-P10 en minutos), conjuntos acoplados con coordenadas (MI, PD), cortes sobremedida (>6000mm) y compras consolidadas por embalaje.',
    'description': """
540 Innova Pro - OP 2.1 Parametric Labor Costing, Coupled Assemblies, Oversized 1D Cuts & Packaging Purchase Consolidation (Odoo 17-20 CE & EE)
=============================================================================================================================================
* 3 Parametric Labor Costing Modes on `product.scheme.design`:
  1. Percentage on Materials (`percent`).
  2. Fixed per Opening + Variable per m² (`fixed_plus_m2`: `MO = (MO_fija + MO_m2 * Area) * Qty`).
  3. Standard Workshop Tasks in Minutes (`by_tasks_minutes`: `P1` profile cuts by linear weight & miter/90°, `P2/P3` hardware machining/install, `P4` glass cutting/glazing, `P5/P6` gaskets/beads, `P9/P10` QC & site installation).
* Coupled Assemblies (`innova.coupled.assembly` — OP 2.1 Product Groups): combines 2+ independent `product.scheme.design` openings positioned by Left Margin (`MI`) and Floor/Lintel (`PD`) with 90°/45°/135°/tubular couplers and unified perimeter trim (`GrpEnt` / `GrpArc`), generating a consolidated master design ready for `sale.order`.
* Advanced 1D Nesting: automatic splitting of oversized cuts (`> usable_bar_length`) into full bar + splice segments (`_split_oversized_cuts`) and `equalize_scrap_to_waste` option for special colors.
* Supplier & Packaging Purchase Consolidation (`innova.purchase.consolidation.wizard`): groups missing materials by vendor, computes total profile weight (`kg`), rounds quantities up by purchase packaging unit (`math.ceil`), flags outdated prices (`> price_outdated_days`), and creates draft `purchase.order` RFQs.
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
        'purchase',
        'innova_pro_enterprise',
        'innova_offcut_mrp_bridge',
        'innova_extruders_library',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'data/labor_tasks_data.xml',
        'wizard/purchase_consolidation_wizard_views.xml',
        'views/labor_task_views.xml',
        'views/coupled_assembly_views.xml',
        'views/scheme_costing_inherit_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
