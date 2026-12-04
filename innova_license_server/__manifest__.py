# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': 'Innova License Server (Ed25519 Issuer, Multi-Server, Multi-Company & User Tiers)',
    'version': '17.0.1.3.0',
    'category': 'Tools/Extra Tools',
    'summary': 'Persistent Ed25519 keypairs (.pem), INNOVA-LIC-V1 issuance, multi-server/multi-DB nodes, company type profiles, user tier quotas, auto-catalog, and heartbeat API.',
    'description': '''
Innova License Server v1.3.0 (Odoo 17-20 CE & EE)
=================================================
* Persistent Ed25519 Keypair management (`innova.license.keypair`) with downloadable `.pem` files.
* Multi-Server / Multi-Database Nodes (`innova.license.server.node`) tracking active DBs, companies, and users per server.
* Direct `INNOVA-LIC-V1` token and `.lic` generation with live JSON payload preview and related Public Key.
* Automatic module catalog synchronization from `ir.module.module` (with PostgreSQL savepoint protection).
* Company Type profiles (`holding`, `commercial`, `manufacturing`, `services`, `retail_pos`, `branch`, `custom`) with plan preload, per-company modules, and portal limits.
* User Tier quotas (`admin`, `internal_full`, `portal`, `custom_group`) globally or per company.
* Online heartbeat endpoint `/api/v1/license/heartbeat` with audit log and automatic renewal delivery.
    ''',
    'author': '540 Innova',
    'maintainer': '540 Innova',
    'website': 'https://www.540innova.com',
    'support': 'info@540innova.com',
    'license': 'OPL-1',
    'depends': ['base', 'web', 'mail'],
    'data': [
        'security/license_security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'data/ir_cron_data.xml',
        'data/license_catalog_data.xml',
        'wizard/license_renew_wizard_views.xml',
        'views/license_server_node_views.xml',
        'views/license_keypair_views.xml',
        'views/license_catalog_views.xml',
        'views/license_plan_views.xml',
        'views/license_contract_views.xml',
        'views/license_audit_views.xml',
        'views/menu_views.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': True,
    'auto_install': False,
}
