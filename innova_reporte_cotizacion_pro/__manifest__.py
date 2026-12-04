# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Cotizaciones Comerciales Multi-Diseño y Multi-Divisa (OP 2.1)',
    'version': '17.0.1.0.0',
    'category': 'Sales/Sales',
    'summary': 'Selector de diseño visual comercial (Moderna Ejecutiva, Formal Licitación, Tradicional OP 2.1), planos 2D/3D a escala y conversión multi-divisa simultánea en pie de presupuesto PDF.',
    'description': """
540 Innova Pro - Multi-Layout Commercial Quotations & Runtime Multi-Currency Footer (Odoo 17-20 CE & EE)
========================================================================================================
* 3 Selectable QWeb Commercial Quotation Layouts on `sale.order` (`innova_quote_layout_style`):
  1. Modern Executive 540 (`modern`): visual item cards with 2D SVG / 3D PNG drawings, technical spec sheet (Series, Color, Opening, Simple/3-Layer DVH Glass, Trims/Subframe/Mosquito), and partial/total prices.
  2. Formal Corporate / Tender (`formal`): structured tender table (`Item`, `Qty`, `Technical Specification`, `Drawing`, `Unit Price`, `Subtotal`).
  3. Traditional OP 2.1 Classic (`traditional`): compact OP 2.1 style with item codes (`VC1`, `PF1`), running profile/glass/hardware summary, and separated Glazing/Complements/Installation breakdown.
* Granular Drawing Controls (`innova_quote_show_drawings`, `innova_quote_drawing_source`: 2D SVG / 3D PNG / Both, `innova_quote_drawing_size`: 90/140/200 px) plus delivery & payment terms.
* Runtime Simultaneous Multi-Currency Equivalency Box in Footer (`innova_secondary_currency_id`, `innova_tertiary_currency_id`) using live `res.currency` rates or locked per-quote custom exchange rates (`innova_use_custom_fx`).
* Corporate header banner (`innova_quote_header_banner`) and legal footer notes (`innova_quote_footer_notes`) on `res.company`.
    """,
    'author': '540 Innova',
    'maintainer': '540 Innova',
    'website': 'https://www.540innova.com',
    'support': 'odoo@540innova.com',
    'license': 'OPL-1',
    'depends': [
        'base',
        'web',
        'mail',
        'sale_management',
        'innova_pro_enterprise',
        'innova_interactive_3d_viewer',
        'innova_dvh_thermo_mrp',
        'innova_op_complements_glazing',
    ],
    'data': [
        'report/innova_quotation_templates.xml',
        'views/sale_quote_options_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
