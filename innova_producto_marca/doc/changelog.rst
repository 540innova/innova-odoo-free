=========
Changelog
=========

`17.0.2.0.0` (2026-11-19)
-------------------------
* **Cumplimiento Odoo 17 Apps Store (`LGPL-3`) e Integración Nativa + Ecosistema:**
  * Herencia `mail.thread` y `mail.activity.mixin` en `innova.product.brand` con chatter en formulario, `company_id` opcional y métricas de inventario.
  * Menús nativos agregados en **Inventario → Configuración → Productos** y **Compras → Configuración** (manteniendo **Ventas**).
  * Integración defensiva en el wizard de asignación masiva para filtrar por Serie y Código de Material si `innova_pro_enterprise_fields` está instalado.
  * `pre_init_hook`, `post_init_hook` y migraciones `17.0.2.0.0` idempotentes.
  * Localización completa Español / Inglés (`i18n/`), assets PNG válidos, `LICENSE` (`LGPL-3`) y pruebas unitarias ampliadas.

`17.0.1.0.1`
------------
* Versión inicial con modelo `innova.product.brand`, propagación nativa, wizards y reportes PDF.
