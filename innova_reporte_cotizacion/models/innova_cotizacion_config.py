# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class InnovaCotizacionConfig(models.Model):
    _name = "innova.cotizacion.config"
    _description = "Parametrizacion del Reporte de Cotizacion Profesional"
    _rec_name = "company_id"
    _order = "company_id"

    company_id = fields.Many2one(
        "res.company", string="Compania", required=True,
        default=lambda self: self.env.company)

    # --- 1. CONFIGURACION PARAMETRIZABLE DE HOJA DE IMPRESION (TABULAR) ---
    paper_format = fields.Selection([
        ("A4", "A4 (210 x 297 mm)"),
        ("Letter", "Carta / Letter (215.9 x 279.4 mm)"),
        ("Legal", "Oficio / Legal (215.9 x 355.6 mm)"),
    ], string="Formato de Papel", default="A4", required=True,
       help="Sincroniza automaticamente el formato de hoja en el motor de impresion PDF de Odoo.")
    orientation = fields.Selection([
        ("landscape", "Horizontal (Landscape)"),
        ("portrait", "Vertical (Portrait)"),
    ], string="Orientacion de Hoja", default="landscape", required=True)
    margin_top = fields.Float(string="Margen Superior (mm)", default=12.0)
    margin_bottom = fields.Float(string="Margen Inferior (mm)", default=18.0)
    margin_left = fields.Float(string="Margen Izquierdo (mm)", default=8.0)
    margin_right = fields.Float(string="Margen Derecho (mm)", default=8.0)
    header_spacing = fields.Integer(string="Espaciado de Cabecera (mm)", default=0)
    dpi = fields.Integer(string="Resolucion de Impresion (DPI)", default=90)
    primary_color_hex = fields.Char(
        string="Color Corporativo Principal (HEX)", default="#1e40af",
        help="Color de encabezados de tabla, bordes de ubicacion y titulos (ej. #1e40af o #0f172a).")
    font_size_base = fields.Integer(string="Tamano Fuente Base (px)", default=10)

    # --- 2. CABECERA, LOGO Y CONTENIDO TECNICO ---
    show_logo = fields.Boolean(string="Mostrar logo", default=True)
    logo_max_height = fields.Integer(string="Alto maximo logo (px)", default=80)
    show_technical_columns = fields.Boolean(
        string="Columnas tecnicas (ubicacion, sistema, color, vidrio, medidas)",
        default=True)
    show_svg = fields.Boolean(string="Mostrar SVG tecnico por linea", default=True)
    svg_height_px = fields.Integer(string="Alto contenedor SVG (px)", default=60)
    show_engineering_summary = fields.Boolean(
        string="Mostrar Resumen de Ingenieria OP 2.1 (Peso Vidrio, Burletes, Felpas)",
        default=True,
        help="Muestra el cuadro consolidado de metricas fisicas calculadas por innova_pro_enterprise.")

    # --- 3. COLUMNAS COMERCIALES Y TOTALES ---
    show_unit_price = fields.Boolean(string="Columna precio unitario", default=True)
    show_discount = fields.Boolean(string="Columna descuento", default=False)
    show_m2_column = fields.Boolean(string="Columna Total M2", default=True)
    show_iva_breakdown = fields.Boolean(string="Desglose IVA en totales", default=True)
    show_amount_words = fields.Boolean(string="Monto en letras", default=True)
    amount_words_lang = fields.Selection([
        ("es", "Espanol"), ("en", "Ingles"),
    ], string="Idioma monto en letras", default="es")

    # --- 4. CODIGO QR DE TRAZABILIDAD Y VERIFICACION ---
    show_qr = fields.Boolean(string="Codigo QR de trazabilidad", default=True)
    qr_render_format = fields.Selection([
        ("png_base64", "Imagen PNG Base64 Embebida via image_data_uri (Recomendado)"),
        ("svg_inline", "Matriz Tabla HTML Pura (Alternativa sin etiqueta <img>)"),
    ], string="Motor de Renderizado QR", default="png_base64", required=True,
       help="PNG Base64 utiliza image_data_uri nativo de Odoo (igual que el logo de la empresa). Matriz Tabla HTML dibuja celdas CSS puras compatibles con wkhtmltopdf.")
    qr_content_mode = fields.Selection([
        ("technical_hash", "Trazabilidad Tecnica Completa + Hash SHA-256"),
        ("portal_url", "URL de Verificacion / Portal del Cliente"),
        ("compact", "Compacto (NIT | Cotizacion | Total)"),
    ], string="Modo de Contenido QR", default="technical_hash", required=True)
    qr_size_px = fields.Integer(string="Tamano del Codigo QR (px)", default=90)
    qr_position = fields.Selection([
        ("left", "Izquierda"),
        ("center", "Centro"),
        ("right", "Derecha"),
    ], string="Posicion del Bloque QR", default="left")
    qr_custom_legend = fields.Char(
        string="Leyenda del Codigo QR", default="Verificacion & Trazabilidad 540 Innova")

    # --- 5. AGRUPACION, CONDICIONES Y FIRMAS ---
    show_customer_vat = fields.Boolean(string="NIT/CI del cliente", default=True)
    show_bank_accounts = fields.Boolean(string="Cuentas bancarias en pie", default=False)
    show_watermark = fields.Boolean(string="Marca de agua por estado", default=True)
    show_customer_signature = fields.Boolean(
        string="Firma de aceptacion del cliente", default=True)
    conditions_label_width = fields.Integer(
        string="Ancho etiqueta condiciones (%)", default=35)
    footer_legal_text = fields.Text(
        string="Texto legal de pie",
        default="Documento informativo sin valor fiscal. "
                "Precios sujetos a confirmacion de stock y tipo de cambio.")
    show_revision = fields.Boolean(string="Bloque de revision", default=True)
    show_validity = fields.Boolean(string="Mostrar validez de oferta", default=True)
    group_by_location = fields.Boolean(
        string="Agrupar items por Ubicacion", default=True,
        help="Encabezado visual destacado por cada ubicacion de instalacion.")
    description_max_length = fields.Integer(
        string="Longitud max. descripcion", default=80)
    show_ubicacion_tipo = fields.Boolean(
        string="Mostrar Tipo y Caracteristicas de Ubicacion", default=True,
        help="Muestra el tipo de espacio (bano, cocina) y sus "
             "caracteristicas tecnicas (humedad, vapor, sol directo).")

    # --- 6. FORMATO EJECUTIVO: COTIZACION TECNICA COMERCIAL (TARJETAS POR ABERTURA) ---
    tc_paper_format = fields.Selection([
        ("A4", "A4 (210 x 297 mm)"),
        ("Letter", "Carta / Letter (215.9 x 279.4 mm)"),
        ("Legal", "Oficio / Legal (215.9 x 355.6 mm)"),
    ], string="Formato Papel (Tecnica Comercial)", default="A4", required=True)
    tc_orientation = fields.Selection([
        ("portrait", "Vertical (Portrait - Recomendado)"),
        ("landscape", "Horizontal (Landscape)"),
    ], string="Orientacion (Tecnica Comercial)", default="portrait", required=True)
    tc_margin_top = fields.Float(string="Margen Superior TC (mm)", default=10.0)
    tc_margin_bottom = fields.Float(string="Margen Inferior TC (mm)", default=12.0)
    tc_margin_left = fields.Float(string="Margen Izquierdo TC (mm)", default=10.0)
    tc_margin_right = fields.Float(string="Margen Derecho TC (mm)", default=10.0)
    tc_company_tagline = fields.Char(
        string="Lema / Subtitulo de Empresa",
        default="Soluciones en aluminio, PVC y vidrio")
    tc_header_subtitle_p1 = fields.Char(
        string="Subtitulo Pagina 1",
        default="Datos del cliente y primeros items")
    tc_header_subtitle_mid = fields.Char(
        string="Subtitulo Paginas Intermedias",
        default="Detalle tecnico por abertura")
    tc_header_subtitle_mid_cont = fields.Char(
        string="Subtitulo Paginas Continuacion",
        default="Detalle tecnico por abertura continuacion")
    tc_header_subtitle_last = fields.Char(
        string="Subtitulo Pagina Resumen Final",
        default="Resumen economico y condiciones comerciales")
    tc_items_per_first_page = fields.Integer(
        string="Items en Primera Pagina", default=2)
    tc_items_per_next_page = fields.Integer(
        string="Items por Pagina Intermedia", default=2)
    tc_default_view_label = fields.Selection([
        ("VISTA INTERIOR", "VISTA INTERIOR"),
        ("VISTA EXTERIOR", "VISTA EXTERIOR"),
    ], string="Etiqueta de Vista por Defecto", default="VISTA INTERIOR", required=True)
    tc_fiscal_condition = fields.Selection([
        ("con_factura", "CON FACTURA / PRECIO FINAL CON FACTURA INCLUIDA"),
        ("sin_factura", "SIN FACTURA / PRECIO NETO"),
    ], string="Condicion Fiscal por Defecto", default="con_factura", required=True)
    tc_payment_p1_label = fields.Char(
        string="Hito de Pago 1 (Texto)", default="40% a la firma / inicio")
    tc_payment_p1_pct = fields.Float(
        string="Hito de Pago 1 (%)", default=40.0)
    tc_payment_p2_label = fields.Char(
        string="Hito de Pago 2 (Texto)", default="30% al alcanzar 40% de avance")
    tc_payment_p2_pct = fields.Float(
        string="Hito de Pago 2 (%)", default=30.0)
    tc_payment_p3_label = fields.Char(
        string="Hito de Pago 3 (Texto)", default="30% contra conclusion y entrega")
    tc_payment_p3_pct = fields.Float(
        string="Hito de Pago 3 (%)", default=30.0)
    tc_commercial_conditions = fields.Text(
        string="Condiciones Comerciales (Resumen Final)",
        default="• Tiempo de entrega: 30 dias habiles desde la confirmacion del anticipo, aprobacion tecnica y verificacion final de medidas.\n"
                "• Las medidas seran verificadas en obra antes de la fabricacion.")
    tc_includes_text = fields.Text(
        string="Incluye (1 item por linea)",
        default="Fabricacion\nVidrios y accesorios indicados\nTransporte a obra\nInstalacion y regulacion")
    tc_excludes_text = fields.Text(
        string="No Incluye, Salvo Indicacion (1 item por linea)",
        default="Albanileria y resanes\nPintura\nElectricidad\nGruas/andamios especiales")
    tc_acceptance_text = fields.Text(
        string="Texto de Aceptacion",
        default="La propuesta podra aceptarse mediante firma fisica o aprobacion registrada en el sistema.")
    tc_footer_legend = fields.Char(
        string="Leyenda Pie de Pagina TC",
        default="Cotizacion sujeta a verificacion final de medidas antes de fabricacion.")

    _sql_constraints = [
        ("company_uniq", "unique(company_id)",
         "Ya existe configuracion de cotizacion para esta compania."),
    ]

    def _sync_paperformat(self):
        paperformat = self.env.ref(
            "innova_reporte_cotizacion.paperformat_cotizacion_innova",
            raise_if_not_found=False)
        paperformat_tc = self.env.ref(
            "innova_reporte_cotizacion.paperformat_cotizacion_tecnica_comercial",
            raise_if_not_found=False)
        for rec in self:
            if paperformat:
                pf_vals = {
                    "format": rec.paper_format if rec.paper_format in ("A4", "Letter", "Legal") else "A4",
                    "orientation": "Portrait" if rec.orientation == "portrait" else "Landscape",
                    "margin_top": rec.margin_top if rec.margin_top and rec.margin_top > 0 else 12.0,
                    "margin_bottom": rec.margin_bottom if rec.margin_bottom and rec.margin_bottom > 0 else 18.0,
                    "margin_left": rec.margin_left if rec.margin_left and rec.margin_left > 0 else 8.0,
                    "margin_right": rec.margin_right if rec.margin_right and rec.margin_right > 0 else 8.0,
                    "header_spacing": max(0, rec.header_spacing or 0),
                    "dpi": rec.dpi if rec.dpi and rec.dpi >= 72 else 90,
                }
                try:
                    paperformat.sudo().write(pf_vals)
                except Exception:
                    pass
            if paperformat_tc:
                pf_tc_vals = {
                    "format": rec.tc_paper_format if rec.tc_paper_format in ("A4", "Letter", "Legal") else "A4",
                    "orientation": "Landscape" if rec.tc_orientation == "landscape" else "Portrait",
                    "margin_top": rec.tc_margin_top if rec.tc_margin_top and rec.tc_margin_top > 0 else 10.0,
                    "margin_bottom": rec.tc_margin_bottom if rec.tc_margin_bottom and rec.tc_margin_bottom > 0 else 12.0,
                    "margin_left": rec.tc_margin_left if rec.tc_margin_left and rec.tc_margin_left > 0 else 10.0,
                    "margin_right": rec.tc_margin_right if rec.tc_margin_right and rec.tc_margin_right > 0 else 10.0,
                    "header_spacing": 0,
                    "dpi": rec.dpi if rec.dpi and rec.dpi >= 72 else 90,
                }
                try:
                    paperformat_tc.sudo().write(pf_tc_vals)
                except Exception:
                    pass

    @api.model_create_multi
    def create(self, vals_list):
        records = self.browse()
        to_create = []
        for vals in vals_list:
            comp_id = vals.get("company_id") or self.env.company.id
            existing = self.sudo().search([("company_id", "=", comp_id)], limit=1)
            if existing:
                existing.sudo().write(vals)
                records |= existing
            else:
                to_create.append(vals)
        if to_create:
            records |= super().create(to_create)
        records._sync_paperformat()
        return records

    def _load_records_create(self, vals_list):
        return self.create(vals_list)

    def write(self, vals):
        res = super().write(vals)
        self._sync_paperformat()
        return res

    def action_apply_paperformat(self):
        self.ensure_one()
        self._sync_paperformat()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Hoja de Impresion Actualizada"),
                "message": _("Formatos Tabular (%s) y Tecnica Comercial (%s) sincronizados con el motor PDF.") % (
                    self.paper_format or "A4",
                    self.tc_paper_format or "A4",
                ),
                "type": "success",
                "sticky": False,
            },
        }

    @api.model
    def get_config(self, company=None):
        company = company or self.env.company
        rec = self.sudo().search([("company_id", "=", company.id)], limit=1)
        if not rec:
            rec = self.sudo().create({"company_id": company.id})
        else:
            fix_vals = {}
            if not rec.paper_format:
                fix_vals["paper_format"] = "A4"
            if not rec.margin_top or rec.margin_top <= 0:
                fix_vals["margin_top"] = 12.0
            if not rec.margin_bottom or rec.margin_bottom <= 0:
                fix_vals["margin_bottom"] = 18.0
            if not rec.margin_left or rec.margin_left <= 0:
                fix_vals["margin_left"] = 8.0
            if not rec.margin_right or rec.margin_right <= 0:
                fix_vals["margin_right"] = 8.0
            if rec.header_spacing is False or rec.header_spacing < 0:
                fix_vals["header_spacing"] = 0
            if not rec.dpi or rec.dpi < 72:
                fix_vals["dpi"] = 90
            if not rec.qr_size_px or rec.qr_size_px < 60:
                fix_vals["qr_size_px"] = 90
            if not rec.font_size_base or rec.font_size_base < 7:
                fix_vals["font_size_base"] = 10
            if not rec.primary_color_hex:
                fix_vals["primary_color_hex"] = "#1e40af"
            if not rec.qr_render_format:
                fix_vals["qr_render_format"] = "png_base64"
            if not rec.qr_content_mode:
                fix_vals["qr_content_mode"] = "technical_hash"
            if not rec.qr_position:
                fix_vals["qr_position"] = "left"
            if not rec.tc_paper_format:
                fix_vals["tc_paper_format"] = "A4"
            if not rec.tc_orientation:
                fix_vals["tc_orientation"] = "portrait"
            if not rec.tc_items_per_first_page or rec.tc_items_per_first_page <= 0:
                fix_vals["tc_items_per_first_page"] = 2
            if not rec.tc_items_per_next_page or rec.tc_items_per_next_page <= 0:
                fix_vals["tc_items_per_next_page"] = 2
            if not rec.tc_default_view_label:
                fix_vals["tc_default_view_label"] = "VISTA INTERIOR"
            if not rec.tc_fiscal_condition:
                fix_vals["tc_fiscal_condition"] = "con_factura"
            if fix_vals:
                rec.sudo().write(fix_vals)
        return rec
