=========
Changelog
=========

`17.0.1.0.7` (2026-11-18)
-------------------------
* **Defensive Compatibility with `innova_pro_enterprise` v17.0.1.0.9 (Zero Changes to Enterprise Module, Free Add-on `price: 0.00`):**
  * **Compound Windows Support:** `_compute_innova_cot_svg()` and `_get_tc_clean_svg()` now defensively detect compound windows (`innova_is_compound` / `is_compound_design`) and render `compound_svg_preview` through the XML/PDF hardening pipeline.
  * **Technical & OP 2.1 Enrichment:** `_get_tc_title()`, `_get_tc_observation()`, and `get_innova_cotizacion_op21_summary()` incorporate compound template names, modular summaries, pane counts, and compound glass area (`m2`) safely.
  * **Color / Finish Visual Swatch:** Added `_get_cotizacion_color_info()` with fallback to `innova_scheme_id.innova_color_id` and `wkhtmltopdf`-safe inline color swatches in both Tabular and Technical-Commercial PDFs.
  * **Migrations & Tests:** Added `migrations/17.0.1.0.7/pre-migrate.py` and `post-migrate.py`, plus unit tests validating free pricing, empty-field resilience, and compound window rendering.

`17.0.1.0.5` (2026-11-10)
-------------------------
* **1-Step Automatic DB & QWeb Self-Healing Engine (`ir.actions.report` + `migrations/17.0.1.0.5`):**
  * Added `models/ir_actions_report.py` (`_inherit = 'ir.actions.report'`) with triple-layer protection in `_prepare_html()`, `_run_wkhtmltopdf()`, and `_render_qweb_pdf_prepare_streams()`:
    * Automatically purges any corrupt 0-byte `ir.attachment` PDF records on `sale.order`.
    * Automatically repairs `innova.cotizacion.config` and `paperformat_cotizacion_innova` in PostgreSQL before rendering (setting `header_spacing = 0` for unpatched Qt `wkhtmltopdf` compatibility, valid margins, `dpi = 90`, and `qr_render_format = 'png_base64'`).
    * If `super()._run_wkhtmltopdf()` or `super()._render_qweb_pdf_prepare_streams()` ever returns an empty stream (`0 bytes`) or raises `EmptyFileError`, automatically executes a direct `wkhtmltopdf` render with clean arguments so `EmptyFileError` can never occur.
  * Added `migrations/17.0.1.0.5/pre-migrate.py` and `migrations/17.0.1.0.5/post-migrate.py` so upgrading from the Odoo Apps UI automatically sanitizes views, config records, and paperformats in 1 step.

`17.0.1.0.4` (2026-11-10)
-------------------------
* Added `get_innova_cotizacion_qr_b64()` immune to `bin_size=True` in context and HTML table matrix QR fallback.

`17.0.1.0.3` (2026-11-09)
-------------------------
* Added in-memory QR matrix extraction (`QrCodeWidget.qr.modules`) and live preview fields `innova_cotizacion_qr_image` and `innova_cotizacion_qr_payload_preview` inside `sale.order`.

`17.0.1.0.2` (2026-11-09)
-------------------------
* Added real-time synchronization between `innova.cotizacion.config` and `report.paperformat` (`paperformat_cotizacion_innova`), cryptographic traceability QR code (`SHA-256`), and OP 2.1 Engineering Summary block.
