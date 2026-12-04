# -*- coding: utf-8 -*-
{
    "name": "540 Innova Pro - Suite de Datos Demo Industrial y Contable (Ventas, Compras, Inventario, MRP y Contabilidad)",
    "version": "17.0.1.0.1",
    "category": "Manufacturing/Manufacturing",
    "summary": "Suite Oficial Gratuita de Datos Demo para 540 Innova Pro Enterprise y l10n_bo: +38 Clientes/Proveedores, +34 Productos Homologados RNC, Stock por Color, BoMs con 4 Etapas de Taller, Compras con Retenciones, Proyectos OT y Facturacion.",
    "description": """
540 Innova Pro - Suite de Datos Demo Industrial y Contable (Odoo 17)
====================================================================
Módulo oficial gratuito de datos demostrativos masivos desarrollado por **540 Innova** para poblar automáticamente entornos de demostración comercial, pruebas de estrés y capacitación de **540 Innova Pro Enterprise** (`innova_pro_enterprise`) y **Bolivia Accounting & Tax Suite** (`l10n_bo`):

* **+38 Clientes y Proveedores de Bolivia y Exterior (`res.partner`):** Constructoras, edificios corporativos, condominios, clínicas, hoteles, arquitectos y proveedores de aluminio, PVC, vidrio templado/laminado, herrajes, alquileres, servicios con retención (`IUE 5% / 12.5%`, `IT 3%`, `RC-IVA 13%`) y estaciones de servicio de combustible (`RND-102600000012`).
* **+34 Productos Industriales Homologados (`product.template`):** Perfiles de aluminio (`Línea 20`, `Línea 25`, `Alvi 85`), perfiles de PVC (`Moderna 60`), vidrios laminados/templados/DVH, herrajes, cerramientos terminados con Listas de Materiales (`mrp.bom`) y 4 Operaciones de Taller (`WC-CORTE-ALU`, `WC-CORTE-VID`, `WC-MECANIZADO`, `WC-ARMADO-CC`).
* **Inventario Inicial por Color (`stock.quant`) y Plazos de Pago de 6 Cuotas (`account.payment.term`):** Lotes de stock valorizados por color/acabado (`Blanco`, `Negro Mate`, `Bronce`, `Natural`) y términos de pago contractuales para Orden de Trabajo (`OT`).
* **Órdenes de Compra, Proyectos de Venta (`OT`), Órdenes de Producción (`mrp.production`) y Órdenes de Trabajo (`mrp.workorder`):** Incluye asistente interactivo para recargar o restaurar los datos demo en cualquier momento.
    """,
    "author": "540 Innova - M.Sc. Ing. Hector Di Stasi",
    "maintainer": "540 Innova - M.Sc. Ing. Hector Di Stasi",
    "website": "https://www.540innova.com",
    "support": "info@540innova.com",
    "live_test_url": "https://www.540innova.com",
    "price": 0.00,
    "currency": "USD",
    "license": "OPL-1",
    "depends": [
        "innova_pro_enterprise",
        "innova_l10n_bo",
        "sale_management",
        "purchase",
        "stock",
        "mrp",
        "account",
    ],
    "data": [
        "security/ir.model.access.csv",
        "data/demo_payment_terms.xml",
        "data/demo_partners_bolivia.xml",
        "data/demo_products_industrial.xml",
        "views/demo_reload_views.xml",
    ],
    "images": [
        "static/description/banner.png",
        "static/description/main_screenshot.png",
        "static/description/icon.png",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": False,
    "auto_install": False,
}
