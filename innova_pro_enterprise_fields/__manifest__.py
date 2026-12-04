# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)
{
    'name': '540 Innova Pro - Campos Paramétricos de Inventario y Reglas de Autoclasificación',
    'version': '17.0.2.0.0',
    'category': 'Inventory/Inventory',
    'summary': 'Dimensiones relacionales de inventario (Serie, Tipología, Tipo de Apertura, Nivel de Tráfico, Código de Material y Código Único de Categoría) con motor parametrizable de autoclasificación. Gratuito (LGPL-3) y compatible con Odoo 17 nativo o ecosistema 540 Innova.',
    'description': '''
540 Innova Pro - Campos Paramétricos de Inventario y Reglas de Autoclasificación (Odoo 17)
==========================================================================================
Módulo gratuito (`LGPL-3`) 100% compatible con **Odoo 17 nativo** (`base`, `product`, `stock`) e integrable de forma defensiva con **540 Innova Pro Enterprise** (`v17.0.1.0.9`):

* **Compatibilidad Nativa y Ecosistema sin Duplicidades:** Funciona de forma independiente en Inventario → Configuración → Productos o integrado sin solapamientos con `innova_pro_enterprise`.
* **Motor Parametrizable de Autoclasificación (`innova.inventory.classification.rule`):** Defina reglas por palabra clave, prefijo de SKU o categoría para completar automáticamente Serie, Tipología y Código de Material al crear o editar productos.
* **Control Inteligente de Datos Repetitivos en Producción:** `pre_init_hook`, `post_init_hook` y migraciones `17.0.2.0.0` que sanean códigos duplicados en categorías y fusionan catálogos repetidos sin pérdida de datos ni sobrescritura de clasificaciones manuales.
* **Localización Completa:** Español base + traducción técnica completa al inglés (`en_US`).
    ''',
    'author': '540 Innova - M.Sc. Ing. Hector Di Stasi',
    'maintainer': '540 Innova - M.Sc. Ing. Hector Di Stasi',
    'website': 'https://www.540innova.com',
    'support': 'info@540innova.com',
    'live_test_url': 'https://www.540innova.com',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'product',
        'stock',
        'innova_pro_enterprise',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/product_config_views.xml',
        'views/product_views.xml',
    ],
    'images': [
        'static/description/banner.png',
        'static/description/main_screenshot.png',
        'static/description/icon.png',
    ],
    'pre_init_hook': 'pre_init_hook',
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
    'auto_install': False,
}
