# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Laboratorio Térmico y Acústico Normativo (ISO 10077-1 / NFRC / ISO 717-1 / LEED & EDGE)',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Cálculo normativo de transmitancia térmica global Uw (Uf, Ug, Psi), factor solar SHGC, aislamiento acústico Rw (dB), etiqueta energética A+++-E y certificado PDF LEED/EDGE.',
    'description': """
540 Innova Pro - Thermal & Acoustic Performance Lab (ISO 10077-1 / NFRC / ISO 717-1)
====================================================================================
* Master Physical Properties on `product.serie`, `innova.dvh.composition`, and `product.template`:
  - Frame thermal transmittance Uf (W/m2K), projected frame width (mm), and frame acoustic index Rw (dB).
  - Glazing central Ug (W/m2K, EN 673), Solar Factor g / SHGC, Visible Transmittance Tv, linear spacer transmittance Psi (W/mK), and acoustic reduction Rw / C / Ctr (dB).
* Normative ISO 10077-1 & NFRC Window Thermal Calculation (`Uw`, `Uw_nfrc`, `SHGC_eff`) and ISO 717-1 Logarithmic Acoustic Combination (`Rw_window`).
* Energy Efficiency Label (A+++ to E) & LEED / EDGE Tender Compliance Verification (`target_max_uw`, `target_min_rw`).
* Official QWeb PDF Technical Certificate (`Certificado Térmico-Acústico ISO 10077-1`) ready for sustainable building bids.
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
        'innova_pro_enterprise', 'innova_op_complements_glazing',
        'innova_dvh_thermo_mrp',
        'innova_extruders_library',
    ],
    'data': [
        'report/thermal_acoustic_certificate.xml',
        'views/thermal_acoustic_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
