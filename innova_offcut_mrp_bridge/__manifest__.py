# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Persistencia Física de Retazos (WH/Stock/Retazos) y FFD',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Ingreso físico automático de retazos reutilizables en WH/Stock/Retazos con trazabilidad stock.lot / stock.quant al cerrar mrp.production y consumo prioritario FFD en _pack_profiles_1d.',
    'description': """
540 Innova Pro - Physical Offcut Persistence (WH/Stock/Retazos) & Priority FFD 1D Nesting (Odoo 17-20 CE & EE)
=============================================================================================================
* Idempotent internal location `WH/Stock/Retazos` (`stock.location`) per company.
* Hooks cleanly into `mrp.production.button_mark_done()`: any 1D bar remnant >= `min_usable_scrap_mm` is registered in `innova.offcut` (`RET-YYYY-XXXXX`), assigned a matching native `stock.lot` (`RET-YYYY-XXXXX`), and physically added to `WH/Stock/Retazos` via `stock.quant._update_available_quantity` preserving `innova_color_id`.
* Extends `sale.order._pack_profiles_1d` (First-Fit Decreasing) with backward compatibility so available offcuts in `WH/Stock/Retazos` (matching profile & color) are consumed Best-Fit/FFD before opening new 6000mm bars.
* One-click offcut reservation/release (`action_reserve_available_offcuts`, `action_release_reserved_offcuts`) in `sale.order` and `mrp.production` with visual badges in 1D engineering reports.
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
        'innova_offcut_inventory',
    ],
    'data': [
        'views/offcut_mrp_bridge_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
