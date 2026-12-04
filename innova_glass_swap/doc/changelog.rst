=========
Changelog
=========

`17.0.2.0.0` (2026-11-18)
-------------------------
* **Compatibilidad Total con `innova_pro_enterprise` v17.0.1.0.9 (Cero Modificaciones al Core):**
  * Soporte atómico para Ventanas Compuestas (`innova.scheme.cell`, `default_glass_product_id`, `innova_compound_glass_id`) y reversión completa desde `innova.glass.swap.log`.
  * Motor de recálculo real conectado a `action_recalculate()`, métodos compuestos, `_compute_live_previews()` y `_compute_engineering_html()`.
  * Simulación de impacto precisa por m² y variación de peso (kg) con `markupsafe.escape`.
  * Dominio inteligente de productos de vidrio, contexto de diseño compuesto y color de perfil en líneas del asistente.
  * Cumplimiento Odoo 17 Apps Store: `i18n/` (`pot`, `es_BO.po`, `en_US.po`), assets PNG válidos, `static/description/index.html`, `LICENSE` y pruebas unitarias (`tests/test_glass_swap.py`).

`17.0.1.1.1` (2024)
-------------------
* Versión inicial del asistente de sustitución de vidrios por esquema.
