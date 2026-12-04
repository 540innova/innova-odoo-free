# Changelog - innova_reporte_cotizacion

## 17.0.1.0.7 (2026-11-18)
- Compatibilidad 100% defensiva con `innova_pro_enterprise` v17.0.1.0.9 sin alterar ningun archivo de `innova_pro_enterprise`.
- Soporte para Ventanas Compuestas (`innova_is_compound`, `is_compound_design`, `compound_svg_preview`, `innova_compound_template_id`, `innova_compound_summary`, `compound_glass_panes`, `compound_glass_m2`).
- Priorizacion automatica de `compound_svg_preview` en `_compute_innova_cot_svg()` y `_get_tc_clean_svg()` pasando por el pipeline de saneamiento XML/PDF.
- Totales de ventanas compuestas (`innova_compound_total_panes`, `innova_compound_total_glass_m2`) integrados en `get_innova_cotizacion_op21_summary()` y en el bloque OP 2.1.
- Soporte de color/acabado segregado (`innova_color_id`, `innova_color_hex` / `hex_value`) con muestra visual inline (`swatch` CSS compatible con `wkhtmltopdf`) en ambos reportes PDF.
- Migraciones idempotentes `migrations/17.0.1.0.7/pre-migrate.py` y `post-migrate.py`.
- Nuevas pruebas unitarias en `tests/test_cotizacion.py` y verificacion de modulo gratuito (`price: 0.00`).

## 17.0.1.0.2 (FIX DEFINITIVO AMPLIADO)
- pre_init_hook AMPLIADO: sanea campos fantasma en sale.order
  (innova_ubicacion_resumen) Y sale.order.line
  (innova_ubicacion_id, innova_ubicacion_tipo, innova_ubicacion_caracts).
- post_init_hook re-sanea idempotentemente.
- Vista views/sale_order_views.xml LIMPIA: solo declara 3 campos
  propios de sale.order; no referencia innova_ubicacion_resumen
  ni toca el arbol de order_line.
- Helper _get_cotizacion_location_name() con cadena de fallback:
  innova_ubicacion_id -> innova_location -> 'S/U'.
- Helpers _get_cotizacion_ubicacion_tipo() y
  _get_cotizacion_ubicacion_caracts() para tipo y caracteristicas.
- Nuevo parametro show_ubicacion_tipo en config.
- Encabezado de agrupacion muestra tipo y caracteristicas.
- Test test_no_ghost_field_in_module_views anti-regresion.
- DEPLOY.sh con saneado preventivo via odoo-bin shell.

## 17.0.1.0.0
- Version inicial: config 22 parametros, reporte A4 horizontal,
  extension nativa aditiva, SVG 13 capas, QR, firmas, bancos,
  monto en letras, post_init_hook y 8 pruebas.
