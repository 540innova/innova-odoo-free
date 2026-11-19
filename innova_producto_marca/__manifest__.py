# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)
{
    'name': '540 Innova Pro - Marcas de Producto y Trazabilidad Comercial',
    'version': '17.0.2.0.0',
    'category': 'Sales/Sales',
    'summary': 'Catalogación por marca comercial con chatter, integración nativa en Ventas, Inventario, Compras y Contabilidad, asignación masiva inteligente y reportes PDF. Gratuito (LGPL-3).',
    'description': '''
540 Innova Pro - Marcas de Producto y Trazabilidad Comercial (Odoo 17)
======================================================================
Módulo gratuito (`LGPL-3`) no invasivo que incorpora la dimensión **Marca Comercial** a productos y variantes en Odoo 17 nativo e integrado de forma defensiva con el ecosistema **540 Innova**:

* **Ficha Completa de Marca con Chatter (`mail.thread`):** Logo, código único, fabricante, país de origen, garantía en meses, certificaciones, soporte técnico, soporte multi-compañía opcional y métricas rápidas de inventario.
* **Propagación Automática Nativa:** Disponible en Productos, Cotizaciones/Ventas, Compras, Transferencias de Inventario y Líneas de Factura (almacenado para reportes).
* **Menús Nativos Integrados:** Accesos directos en **Ventas**, **Inventario → Configuración → Productos** y **Compras → Configuración**.
* **Asignación Masiva Inteligente:** Wizard con vista previa por dominio, nombre y detección defensiva de filtros por Serie o Código de Material si `innova_pro_enterprise_fields` está instalado.
* **Reportes PDF:** Ficha de Marca con inventario valorizado y Reporte de Ventas por Marca con margen.
* **Control de Datos en Producción:** `pre_init_hook`, `post_init_hook` y migraciones `17.0.2.0.0` idempotentes.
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
        'mail',
        'product',
        'sale_management',
        'stock',
        'account',
        'purchase',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/brand_data.xml',
        'views/innova_product_brand_views.xml',
        'views/product_template_views.xml',
        'views/sale_order_views.xml',
        'views/account_move_views.xml',
        'views/purchase_order_views.xml',
        'wizard/innova_brand_assign_wizard_views.xml',
        'wizard/innova_brand_report_wizard_views.xml',
        'reports/report_brand_card.xml',
        'reports/report_sales_by_brand.xml',
        'views/menu_views.xml',
    ],
    'images': [
        'static/description/banner.png',
        'static/description/main_screenshot.png',
        'static/description/icon.png',
    ],
    'pre_init_hook': 'pre_init_hook',
    'post_init_hook': 'post_init_hook',
    'demo': [],
    'installable': True,
    'application': False,
    'auto_install': False,
}
