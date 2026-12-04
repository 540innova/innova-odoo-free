# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': 'Innova License Client (Ed25519 Offline Validator, Multi-Company & User Tiers)',
    'version': '17.0.1.3.0',
    'category': 'Tools/Extra Tools',
    'summary': 'Offline Ed25519 license validator for Odoo 17-20 with multi-DB/host identification, per-company module profiles, user tier quotas, live dashboards, and OWL 2 banners.',
    'description': '''
Innova License Client v1.3.0 (Odoo 17-20 CE & EE)
=================================================
* Guided 3-step activation flow (`database.uuid`, `db_name`, `server_host` -> Public Key & `.lic`/`INNOVA-LIC-V1` -> Live Dashboard).
* Real-time Multi-Company, User Tiers (`admin`, `internal_full`, `portal`, `custom_group`), and Active Users dashboards.
* Per-company module access check (`check_module_licensed(mod, company=...)`) + global fallback.
* Cascading guardrails: Global users -> Per-company users/portal -> Per-tier user quotas (100% backwards-compatible with v1.2.0 keys).
    ''',
    'author': '540 Innova',
    'maintainer': '540 Innova',
    'website': 'https://www.540innova.com',
    'support': 'info@540innova.com',
    'license': 'OPL-1',
    'depends': ['base', 'web'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_cron_data.xml',
        'views/license_state_views.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'innova_license_client/static/src/js/license_banner.js',
            'innova_license_client/static/src/xml/license_banner.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
