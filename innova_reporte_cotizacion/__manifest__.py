# -*- coding: utf-8 -*-
{
    'name': '540 Innova Pro - Reporte de Cotizacion Profesional (QR & Hoja Parametrizable)',
    'version': '17.0.1.0.7',
    'category': 'Sales/Sales',
    'summary': 'Doble Reporte PDF Profesional (Tabular + Cotizacion Tecnica Comercial por Abertura), Codigo QR Criptografico SHA-256, Hoja Parametrizable, Planos SVG y Resumen Economico.',
    'description': '''
540 Innova Pro - Reporte de Cotizacion Profesional (Odoo 17)
============================================================
Complemento oficial gratuito de valor agregado para **540 Innova Pro Enterprise** (`v17.0.1.0.9`):

* **Hoja de Impresion 100% Parametrizable (`report.paperformat` en vivo):** Configure formato de papel (`A4`, `Carta / Letter`, `Oficio / Legal`), orientacion (`Horizontal / Landscape` o `Vertical / Portrait`), margenes (`Superior`, `Inferior`, `Izquierdo`, `Derecho` en mm), `DPI`, espaciado de cabecera, color corporativo (`HEX`) y tamano de fuente base.
* **Codigo QR de Trazabilidad y Verificacion Criptografica (SHA-256):** Tres modos de generacion QR (`Hash Tecnico Completo`, `URL de Verificacion Portal` o `Compacto`), tamano y alineacion configurables (`Izquierda`, `Centro`, `Derecha`) y sello antifraude SHA-256 impreso al pie del QR.
* **Integracion Total con `innova_pro_enterprise` (Sistemas L20, L25, M60, M85 y A85):** Renderizado de planos vectoriales SVG endurecidos (13 capas de saneamiento XML), agrupacion automatica por ubicacion, desglose de perfiles/vidrios/herrajes y bloque opcional de metricas fisicas OP 2.1 (Superficie m², Peso Total de Vidrio kg, Burletes y Felpas).
* **Soporte Defensivo para Ventanas Compuestas y Acabados por Color (`v17.0.1.0.9`):** Renderizado directo de planos modulares (`compound_svg_preview`), detalle de paños y m² de vidrio compuesto en ficha Técnica Comercial y Resumen OP 2.1, y muestra visual de color (`swatch` CSS compatible con `wkhtmltopdf`) sin alterar `innova_pro_enterprise`.
* **Saneamiento Automatico de Vistas (`pre_init_hook` & `post_init_hook`):** Detecta y limpia referencias residuales a campos de modulos opcionales no instalados.
    ''',
    'author': '540 Innova - M.Sc. Ing. Hector Di Stasi',
    'maintainer': '540 Innova - M.Sc. Ing. Hector Di Stasi',
    'website': 'https://www.540innova.com',
    'support': 'info@540innova.com',
    'live_test_url': 'https://www.540innova.com',
    'price': 0.00,
    'currency': 'USD',
    'license': 'OPL-1',
    'depends': [
        'base',
        'sale',
        'sale_management',
        'innova_pro_enterprise',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/report_paperformat.xml',
        'views/innova_cotizacion_config_views.xml',
        'report/sale_report_actions.xml',
        'report/sale_report_templates.xml',
        'views/sale_order_views.xml',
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
