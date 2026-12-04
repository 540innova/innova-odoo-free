# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Aislamiento Multi-Empresa y Aprovisionamiento Automático de Compañías',
    'version': '17.0.1.0.0',
    'category': 'Hidden/Multi-Company',
    'summary': 'Aislamiento estricto por empresa (company_id + ir.rule) en ingeniería, cotizaciones, compras, retazos, MES y aprovisionamiento automático al crear una nueva compañía.',
    'description': """
540 Innova Pro - Multi-Company Data Isolation & Automated Company Onboarding (Odoo 17-20 CE & EE)
==================================================================================================
* Automated New Company Provisioning (`res.company`):
  - Automatically creates dedicated scrap/offcut internal stock locations (`Retazos Aprovechables`), company-scoped sequences, optional MES workstations, and clones base technical series from a template company.
* Strict Multi-Company Record Rules (`ir.rule`) & `company_id` Scope:
  - Enforces strict isolation on `product.scheme.design`, `sale.order`, `purchase.order`, `mrp.production`, `stock.quant`, and `account.move`, while supporting hybrid shared/company-specific `product.serie` catalogs.
* Multi-Company Isolation Audit & Orphan Sanitization Console (`innova.company.isolation.audit`):
  - Detects records with `company_id = False` across core and 540 Innova models and assigns them safely to the selected company.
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
        'purchase',
        'stock',
        'mrp',
        'account',
        'innova_pro_enterprise',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/multicompany_rules.xml',
        'views/res_company_views.xml',
        'views/isolation_audit_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
