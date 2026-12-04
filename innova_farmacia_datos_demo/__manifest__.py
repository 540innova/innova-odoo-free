# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Daniel Di Stasi
# License OPL-1 (Odoo Proprietary License v1.0)

{
    'name': '540 Innova - Datos Demo Integrales Farmacia Express (Bolivia)',
    'version': '17.0.1.0.0',
    'category': 'Industry/Healthcare',
    'summary': 'Carga integral idempotente de datos demo para Farmacia Express: sucursales, catálogo farmacéutico, unidades de medida, inventario con lotes FEFO, POS, compras, ventas, asientos, cobros y reembolsos.',
    'description': """
540 Innova - Datos Demo Integrales para Farmacia Express (Odoo 17)
==================================================================
Módulo de inicialización comercial y operativa diseñado para poblar una base de datos de farmacia multi-sucursal en Bolivia:

* **Unidades de Medida Farmacéuticas:** Crea automáticamente si no existen la categoría Presentación Farmacéutica, Unidad/Comprimido, Blíster (10), Caja (20/30/100), Frasco 120 mL y Ampolla.
* **Categorías de Productos e Inventario Automatizado:** Configura categorías farmacéuticas (Analgésicos, Antibióticos, Cadena de Frío, Controlados, Dermocosmética, Insumos) con valoración automatizada (`real_time`) y cuentas del PUC Boliviano (`11401`, `21199`, `11499`, `41101`, `51101`) si `innova_l10n_bo` está activo.
* **Catálogo Clínico Completo (16 Productos):** Principios activos (DCI), códigos ATC, laboratorios (INTI, Bagó, Cofar, Roemmers, Bayer, Sanofi), formas farmacéuticas, registro sanitario AGEMED, cadena de frío (2-8°C) y psicotrópicos, todos habilitados para Punto de Venta (`available_in_pos=True`) y con stock inicial por lote vigente en sucursales.
* **Ciclo Comercial, Contable y Financiero Completo:** Genera facturas de compra a laboratorios, facturas de venta a clientes, notas de crédito / reembolsos (`out_refund`), pagos/cobros registrados (`account.payment`), asientos contables manuales de apertura/gastos (`account.move`), recetas médicas y transferencias inter-sucursales.
    """,
    'author': '540 Innova - M.Sc. Ing. Hector Daniel Di Stasi',
    'maintainer': '540 Innova - M.Sc. Ing. Hector Daniel Di Stasi',
    'website': 'https://www.540innova.com',
    'support': 'info@540innova.com',
    'license': 'OPL-1',
    'price': 0.00,
    'currency': 'USD',
    'depends': [
        'innova_farmacia_express',
        'point_of_sale',
        'sale_management',
        'purchase',
        'account',
        'stock',
        'product_expiry',
    ],
    'data': [
        'data/pharmacy_uom_demo.xml',
        'data/pharmacy_catalog_demo.xml',
        'data/pharmacy_partners_demo.xml',
        'data/post_demo_hook.xml',
    ],
    'images': [
        'static/description/banner.png',
        'static/description/icon.png',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
