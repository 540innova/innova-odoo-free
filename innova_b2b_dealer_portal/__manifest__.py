# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Portal B2B de Distribuidores y Configurador Web Marca Blanca (/my/carpentry-configurator)',
    'version': '17.0.1.0.0',
    'category': 'Sales/Sales',
    'summary': 'Portal B2B autoservicio (/my/carpentry-configurator) para distribuidores, carpinteros y arquitectos con tarifas diferenciales, marca blanca PDF y conversión directa a pedido de fábrica.',
    'description': """
540 Innova Pro - B2B Dealer Portal & White-Label Web Configurator (Odoo 17-20 CE & EE)
=======================================================================================
* Authorized B2B Dealer Profile (`res.partner`): wholesale factory discount (`dealer_discount_percent`), retail end-customer markup (`dealer_retail_markup_percent`), white-label brand name, logo, corporate HEX color, and commercial terms.
* Self-Service Portal Configurator (`/my/carpentry-configurator` & `/my/carpentry-quotes`):
  - Design windows/doors in real time with live 2D technical SVG rendering, structural Ix check, Simple vs. DVH glazing, and instant wholesale vs. retail pricing.
  - Download White-Label PDF Quote (`/my/carpentry-configurator/<id>/brand-pdf`) branded exclusively with the dealer's logo and colors.
  - One-click Factory Order Submission (`/my/carpentry-configurator/<id>/submit-order`) creating an official `sale.order` in the factory with dealer wholesale net prices.
* 100% self-contained local frontend assets (`static/src/`) with zero external CDN dependencies.
    """,
    'author': '540 Innova',
    'maintainer': '540 Innova',
    'website': 'https://www.540innova.com',
    'support': 'odoo@540innova.com',
    'license': 'OPL-1',
    'depends': [
        'base',
        'portal',
        'sale_management',
        'innova_pro_enterprise', 'innova_op_complements_glazing',
        'innova_engineering_workbench',
        'innova_dvh_thermo_mrp',
        'innova_structural_wind',
    ],
    'data': [
        'security/dealer_portal_security.xml',
        'security/ir.model.access.csv',
        'data/dealer_sequence.xml',
        'report/dealer_whitelabel_quote_report.xml',
        'views/res_partner_dealer_views.xml',
        'views/dealer_quote_views.xml',
        'views/portal_templates.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'innova_b2b_dealer_portal/static/src/scss/dealer_portal.scss',
            'innova_b2b_dealer_portal/static/src/js/dealer_configurator.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
