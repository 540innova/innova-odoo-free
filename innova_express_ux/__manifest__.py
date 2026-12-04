# -*- coding: utf-8 -*-
{
    'name': 'INNOVA Express UX — Empaquetado Comercial (Taller/Fábrica/Industrial) y Modos UX',
    'version': '17.0.4.0.0',
    'category': 'Sales/Productivity',
    'summary': 'Planes Taller/Fábrica/Industrial sin migración, Modos Express/Estándar/Experto, Launchpad y Tours 60s',
    'author': '540 Innova',
    'website': 'https://540innova.com',
    'license': 'LGPL-3',
    'depends': ['base', 'web', 'sale', 'innova_mobile_quotation'],
    'data': [
        'security/ir.model.access.csv',
        'data/express_presets_data.xml',
        'views/res_users_views.xml',
        'views/res_config_settings_views.xml',
        'views/express_preset_views.xml',
        'views/express_launchpad_views.xml',
        'views/express_metric_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'innova_express_ux/static/src/scss/express_ux.scss',
            'innova_express_ux/static/src/xml/express_ux_systray.xml',
            'innova_express_ux/static/src/js/express_ux_systray.js',
            'innova_express_ux/static/src/xml/express_launchpad.xml',
            'innova_express_ux/static/src/js/express_launchpad.js',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
