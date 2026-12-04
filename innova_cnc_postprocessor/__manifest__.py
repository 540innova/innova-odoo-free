# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Post-Procesador Nativo CNC para Tronzadoras',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Motor exportador CNC nativo (.xml, .csv, .txt) para Elumatec EluCad, Yilmaz, Emmegi, Fom Industrie y Haffner desde Órdenes de Producción y Ventas, sincronizado con etiquetas QR.',
    'description': """
540 Innova Pro - Native CNC Post-Processor for Double-Miter Saws & Machining Centers (Odoo 17-20 CE & EE)
=========================================================================================================
* Enriched 1D First-Fit Decreasing (FFD) optimizer (`_pack_profiles_1d_detailed`) preserving profile code, stock bar length, cut length, left/right miter angles (45.0° / 90.0°), window position, site location, and unique QR label barcodes (`innova.workshop.label`).
* Native post-processors for Elumatec EluCad (XML & CSV), Yilmaz DC-421/ACK (CSV & TXT), Emmegi Cutting List (XML & CSV), Fom Industrie FomBlitz (TXT & CSV), and Haffner DGS (CSV & TXT).
* Single MO, consolidated multi-MO batch export, and Sale Order export with downloadable binary files, efficiency KPIs, and auditable job history (`CNC-YYYY-XXXX`).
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
        'innova_workshop_labels',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'data/cnc_machines_data.xml',
        'wizard/cnc_export_wizard_views.xml',
        'views/cnc_machine_views.xml',
        'views/cnc_export_views.xml',
        'views/inherit_mrp_sale_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
