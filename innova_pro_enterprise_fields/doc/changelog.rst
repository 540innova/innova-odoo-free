`17.0.2.0.0` (2026-11-19)
-------------------------
* **Versión Gratuita (`LGPL-3`) y Compatibilidad Nativa Odoo 17:**
  * Eliminada dependencia dura a `innova_pro_enterprise`; ahora funciona standalone con `base`, `product`, `stock` y se integra defensivamente al ecosistema 540 Innova.
  * Menús consolidados bajo **Inventario → Configuración → Productos**.
  * Nuevo motor parametrizable de autoclasificación en tiempo real (`innova.inventory.classification.rule`).
  * `pre_init_hook` y migraciones `17.0.2.0.0` para deduplicación segura de `custom_category_code` en producción.
  * Pruebas unitarias en `tests/test_enterprise_fields.py` y localización actualizada (`i18n/en_US.po`, `es_BO.po`, `.pot`).

=========
Changelog
=========

`17.0.1.0.1` (2026-11-10)
-------------------------
* **Full Integration with `innova_pro_enterprise` v17.0.1.0.7 (OPL-1 Commercial Release):**
  * Added explicit `_inherit = 'product.tipologia'` on `ProductTipologia` in `models/product_config.py` so it cleanly extends `innova_pro_enterprise`'s model without overriding its registry attributes.
  * Expanded `data/datos_tipologias.csv` to include all commercial & technical typologies for the 5 official industrial series (`Línea 20`, `Línea 25`, `Moderna 60`, `Moderna 85`, `Alvi 85`) alongside `Línea 15 (Bolivia)`, `RPT 65/75 (Europa)`, `Thermally Broken 54 (USA)`, and `Storefront 450 (USA)`.
  * Enhanced `post_init_hook` (and automatic migration hooks) to automatically classify all 126 SKUs (`ALU-*`, `VID-*`, `HRR-*`, `SEL-*`, `ACC-*`, `FIJ-*`, `QUI-*`, `INS-*`) with their `custom_serie_id`, `custom_tipologia_id`, and `custom_material_code`, and assign unique `custom_category_code` values to all 11 product categories.
  * Added related analytical fields on `product.template` (`custom_tipo_apertura_id`, `custom_nivel_trafico_id`, `custom_requiere_vidrio`), tree view columns, and menu entries under *540 Innova Pro -> Configuración*.
  * Replaced text placeholder in `static/description/icon.png` with valid binary PNG generators (`icon.png`, `banner.png`, `main_screenshot.png`), added `LICENSE` (OPL-1, 150.00 USD), `static/description/index.html`, and bilingual translations (`i18n/innova_pro_enterprise_fields.pot`, `en_US.po`, `es_BO.po`).
