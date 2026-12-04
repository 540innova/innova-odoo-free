# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Documentación Automatizada de Desarrollo, Prompts y Evidencias',
    'version': '17.0.1.0.0',
    'category': 'Technical/Documentation',
    'summary': 'Bitácora automatizada de cambios en módulos, registro de prompts, capturas de pantalla, filtros y agrupaciones por fecha bajo Ajustes -> Configuración.',
    'author': '540 Innova',
    'website': 'https://www.540innova.com',
    'license': 'OPL-1',
    'depends': ['base', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'data/dev_sequence.xml',
        'views/dev_log_views.xml',
    ],
    'installable': True,
    'application': False,
}
