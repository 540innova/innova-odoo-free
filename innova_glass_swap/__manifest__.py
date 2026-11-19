# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)
{
    'name': '540 Innova Pro - Asistente de Sustitución de Vidrios',
    'version': '17.0.2.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Sustitución inteligente de vidrios en ventanas simples y compuestas, simulación de impacto por m² y peso, recálculo automático y auditoría con reversión.',
    'description': '''
540 Innova Pro - Asistente de Sustitución de Vidrios (Odoo 17)
==============================================================
Módulo satélite oficial para **540 Innova Pro Enterprise** (`v17.0.1.0.9`):

* **Soporte Dual (Ventanas Simples y Compuestas):** Actualiza de forma atómica recetas (`product.scheme.line`), celdas modulares (`innova.scheme.cell`), vidrio por defecto (`default_glass_product_id`) y líneas de venta (`innova_compound_glass_id`) respetando precios bloqueados (`innova_is_price_locked`).
* **Motor de Recálculo Automatizado Real:** Sincroniza automáticamente métricas OP 2.1, costos, SVG técnico/compuesto, previsualizaciones en vivo y Nesting 2D de planchas de vidrio sin alterar la segregación por color (`innova_color_id`).
* **Simulación de Impacto Precisa:** Calcula la variación real de costos por m²/superficie y la variación estimada de peso del cristal (kg) antes de escribir en base de datos.
* **Auditoría Completa y Reversión en 1 Clic:** Historial en `innova.glass.swap.log` con trazabilidad en chatter y reversión atómica tanto para diseños simples como compuestos.
* **Localización Español Base + Traducción Inglés (`en_US`):** Internacionalización completa en `i18n/`.
    ''',
    'author': '540 Innova - M.Sc. Ing. Hector Di Stasi',
    'maintainer': '540 Innova - M.Sc. Ing. Hector Di Stasi',
    'website': 'https://www.540innova.com',
    'support': 'info@540innova.com',
    'live_test_url': 'https://www.540innova.com',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'sale',
        'sale_management',
        'innova_pro_enterprise',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/innova_glass_swap_wizard_views.xml',
        'views/innova_glass_line_wizard_views.xml',
        'views/innova_glass_swap_log_views.xml',
        'views/product_scheme_design_views.xml',
        'views/sale_order_views.xml',
    ],
    'images': [
        'static/description/banner.png',
        'static/description/main_screenshot.png',
        'static/description/icon.png',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
