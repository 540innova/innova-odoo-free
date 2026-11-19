# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
import re
import zlib
import struct
import base64
import hashlib
from urllib.parse import quote
from markupsafe import Markup


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    innova_cotizacion_revision = fields.Integer(
        string='Revision de Cotizacion', default=1, copy=False, tracking=True)
    innova_cotizacion_obra = fields.Char(
        string='Obra / Proyecto (Cotizacion)', tracking=True)
    innova_cotizacion_ubicacion_obra = fields.Char(
        string='Ubicacion General / Ciudad Obra',
        default=lambda self: self.env.company.city or 'Santa Cruz de la Sierra',
        tracking=True)
    innova_tc_condicion_fiscal = fields.Selection([
        ('con_factura', 'CON FACTURA'),
        ('sin_factura', 'SIN FACTURA'),
    ], string='Condicion Fiscal (Cotizacion)', default='con_factura', tracking=True)
    innova_tc_descuento_global = fields.Monetary(
        string='Descuento Comercial Global', currency_field='currency_id',
        default=0.0, tracking=True,
        help='Descuento comercial mostrado en el Resumen Economico de la Cotizacion Tecnica Comercial.')
    innova_cotizacion_firma_image = fields.Binary(
        string='Imagen de Firma (JPG/PNG)', attachment=True,
        help='Firma escaneada del asesor. Se muestra en el PDF si existe.')
    innova_cotizacion_trace_hash = fields.Char(
        string='Hash de Trazabilidad QR (SHA-256)',
        compute='_compute_innova_cotizacion_trace_hash', store=False)
    innova_cotizacion_qr_payload_preview = fields.Char(
        string='Contenido Codificado en QR',
        compute='_compute_innova_cotizacion_trace_hash', store=False)
    innova_cotizacion_qr_image = fields.Binary(
        string='Vista Previa Codigo QR',
        compute='_compute_innova_cotizacion_trace_hash', store=False)
    innova_cotizacion_qr_svg = fields.Html(
        string='QR Vectorial SVG',
        compute='_compute_innova_cotizacion_trace_hash',
        sanitize=False, store=False)

    @api.depends('name', 'partner_id', 'amount_total', 'date_order', 'innova_cotizacion_revision')
    def _compute_innova_cotizacion_trace_hash(self):
        for order in self:
            raw_seed = "%s|%s|%s|%.2f|%s" % (
                order.company_id.vat or "540INNOVA",
                order.name or "DRAFT",
                order.partner_id.vat or order.partner_id.name or "CLIENT",
                order.amount_total or 0.0,
                order.innova_cotizacion_revision or 1,
            )
            digest = hashlib.sha256(raw_seed.encode('utf-8')).hexdigest().upper()
            t_hash = f"INV-{digest[:12]}"
            order.innova_cotizacion_trace_hash = t_hash
            payload = order._get_innova_cotizacion_qr_payload_raw(t_hash)
            order.innova_cotizacion_qr_payload_preview = payload
            cfg = order._get_innova_cotizacion_config()
            sz = max(60, min(220, cfg.qr_size_px or 90))
            order.innova_cotizacion_qr_image = base64.b64encode(
                order._generate_qr_png_bytes(payload, size_px=max(120, sz))
            )
            order.innova_cotizacion_qr_svg = Markup(
                order._generate_qr_svg_markup(payload, size_px=sz)
            )

    def _get_innova_cotizacion_qr_payload_raw(self, trace_hash=None):
        self.ensure_one()
        cfg = self._get_innova_cotizacion_config()
        t_hash = trace_hash or self.innova_cotizacion_trace_hash or ""
        mode = cfg.qr_content_mode or "technical_hash"
        if mode == "portal_url":
            base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url') or ''
            return "%s/my/orders/%s?hash=%s" % (
                base_url.rstrip('/'), self.id or 0, t_hash)
        if mode == "compact":
            return "%s|%s|%.2f" % (
                self.company_id.vat or "", self.name or "", self.amount_total or 0.0)
        date_str = self.date_order.strftime('%Y-%m-%d') if self.date_order else ''
        return "NIT:%s|DOC:%s|REV:%s|FECHA:%s|M2:%.2f|TOTAL:%.2f %s|HASH:%s" % (
            self.company_id.vat or "S/N",
            self.name or "BORRADOR",
            self.innova_cotizacion_revision or 1,
            date_str,
            self.get_innova_cotizacion_total_m2(),
            self.amount_total or 0.0,
            self.currency_id.name or "BOB",
            t_hash,
        )

    def _get_innova_cotizacion_qr_payload(self):
        self.ensure_one()
        return self._get_innova_cotizacion_qr_payload_raw()

    @api.model
    def _get_qr_matrix(self, payload_text):
        txt = str(payload_text or "540INNOVA")
        try:
            from reportlab.graphics.barcode import qr
            qrw = qr.QrCodeWidget(txt)
            qrw.draw()
            if qrw.qr and qrw.qr.modules:
                return qrw.qr.modules
        except Exception:
            pass
        try:
            import qrcode
            qr_obj = qrcode.QRCode(box_size=1, border=0)
            qr_obj.add_data(txt)
            qr_obj.make(fit=True)
            return qr_obj.get_matrix()
        except Exception:
            pass
        n = 21
        mat = [[False] * n for _ in range(n)]
        for r_off, c_off in ((0, 0), (0, n - 7), (n - 7, 0)):
            for r in range(7):
                for c in range(7):
                    if r in (0, 6) or c in (0, 6) or (2 <= r <= 4 and 2 <= c <= 4):
                        mat[r_off + r][c_off + c] = True
        digest = hashlib.sha256(txt.encode('utf-8')).digest()
        bit_idx = 0
        for r in range(n):
            for c in range(n):
                if (r < 8 and c < 8) or (r < 8 and c >= n - 8) or (r >= n - 8 and c < 8):
                    continue
                byte_val = digest[(bit_idx // 8) % len(digest)]
                mat[r][c] = bool((byte_val >> (bit_idx % 8)) & 1)
                bit_idx += 1
        return mat

    @api.model
    def _generate_qr_svg_markup(self, payload_text, size_px=90, border_modules=2):
        matrix = self._get_qr_matrix(payload_text)
        n = len(matrix)
        total = n + 2 * border_modules
        cell_px = max(2, int(size_px or 90) // total)
        tbl_px = total * cell_px
        rows_html = [
            f'<table cellspacing="0" cellpadding="0" style="width:{tbl_px}px;height:{tbl_px}px;'
            f'border-collapse:collapse;margin:0 auto;background:#ffffff;border:none;table-layout:fixed;">'
        ]
        for r in range(total):
            rows_html.append(f'<tr style="height:{cell_px}px;">')
            for c in range(total):
                is_dark = False
                if border_modules <= r < n + border_modules and border_modules <= c < n + border_modules:
                    is_dark = bool(matrix[r - border_modules][c - border_modules])
                bg = "#000000" if is_dark else "#ffffff"
                rows_html.append(f'<td style="width:{cell_px}px;height:{cell_px}px;padding:0;margin:0;border:none;background-color:{bg};"></td>')
            rows_html.append('</tr>')
        rows_html.append('</table>')
        return "".join(rows_html)

    def get_innova_cotizacion_qr_b64(self):
        self.ensure_one()
        cfg = self._get_innova_cotizacion_config()
        sz = max(90, min(220, cfg.qr_size_px or 90))
        payload = self._get_innova_cotizacion_qr_payload()
        return base64.b64encode(self._generate_qr_png_bytes(payload, size_px=sz))

    @api.model
    def _generate_qr_png_bytes(self, payload_text, size_px=120, border_modules=2):
        matrix = self._get_qr_matrix(payload_text)
        n = len(matrix)
        total_modules = n + 2 * border_modules
        scale = max(2, int(size_px or 120) // total_modules)
        img_size = total_modules * scale

        raw_rows = bytearray()
        white_row = b'\x00' + (b'\xff\xff\xff' * img_size)
        for r in range(total_modules):
            if r < border_modules or r >= n + border_modules:
                row_bytes = white_row
            else:
                row_line = bytearray([0])
                m_row = matrix[r - border_modules]
                for c in range(total_modules):
                    if c < border_modules or c >= n + border_modules:
                        row_line.extend(b'\xff\xff\xff' * scale)
                    else:
                        pixel = b'\x00\x00\x00' if m_row[c - border_modules] else b'\xff\xff\xff'
                        row_line.extend(pixel * scale)
                row_bytes = bytes(row_line)
            for _ in range(scale):
                raw_rows.extend(row_bytes)

        def _chunk(tag, data):
            return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xffffffff)

        ihdr = struct.pack("!IIBBBBB", img_size, img_size, 8, 2, 0, 0, 0)
        idat = zlib.compress(bytes(raw_rows), 9)
        return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")

    def _get_innova_cotizacion_qr_svg(self):
        self.ensure_one()
        cfg = self._get_innova_cotizacion_config()
        sz = max(60, min(220, cfg.qr_size_px or 90))
        payload = self._get_innova_cotizacion_qr_payload()
        return Markup(self._generate_qr_svg_markup(payload, size_px=sz))

    def _get_innova_cotizacion_qr_url(self):
        self.ensure_one()
        cfg = self._get_innova_cotizacion_config()
        sz = max(60, min(220, cfg.qr_size_px or 90))
        payload = self._get_innova_cotizacion_qr_payload()
        png_bytes = self._generate_qr_png_bytes(payload, size_px=sz)
        b64_str = base64.b64encode(png_bytes).decode('ascii')
        return f"data:image/png;base64,{b64_str}"

    def action_increment_cotizacion_revision(self):
        for order in self:
            order.innova_cotizacion_revision = (order.innova_cotizacion_revision or 1) + 1
        return True

    def action_print_innova_cotizacion(self):
        self.ensure_one()
        cfg = self._get_innova_cotizacion_config()
        cfg._sync_paperformat()
        return self.env.ref(
            'innova_reporte_cotizacion.action_report_cotizacion_innova'
        ).report_action(self)

    def action_print_innova_cotizacion_tecnica_comercial(self):
        self.ensure_one()
        cfg = self._get_innova_cotizacion_config()
        cfg._sync_paperformat()
        return self.env.ref(
            'innova_reporte_cotizacion.action_report_cotizacion_tecnica_comercial'
        ).report_action(self)

    def _get_innova_cotizacion_config(self):
        self.ensure_one()
        return self.env["innova.cotizacion.config"].get_config(
            self.company_id or self.env.company)

    def get_innova_cotizacion_doc_title(self):
        self.ensure_one()
        if self.state == 'cancel':
            return _('COTIZACION ANULADA')
        if self.state in ('sale', 'done'):
            return _('PEDIDO DE VENTA')
        return _('COTIZACION')

    def get_innova_cotizacion_amount_words(self):
        self.ensure_one()
        cfg = self._get_innova_cotizacion_config()
        lang = "es_BO" if cfg.amount_words_lang == "es" else "en_US"
        try:
            return self.currency_id.with_context(
                lang=lang).amount_to_text(self.amount_total).capitalize()
        except Exception:
            return self.currency_id.amount_to_text(
                self.amount_total).capitalize()

    def format_tc_number(self, amount, digits=2):
        val = float(amount or 0.0)
        fmt = "{:,." + str(digits) + "f}"
        return fmt.format(val).replace(",", "X").replace(".", ",").replace("X", ".")

    def format_tc_money(self, amount):
        self.ensure_one()
        sym = self.currency_id.symbol or "Bs"
        return f"{sym} {self.format_tc_number(amount, 2)}"

    def get_innova_tc_pages_data(self):
        self.ensure_one()
        cfg = self._get_innova_cotizacion_config()
        valid_lines = list(self.order_line.filtered(lambda l: not l.display_type))
        first_n = max(1, int(cfg.tc_items_per_first_page or 2))
        next_n = max(1, int(cfg.tc_items_per_next_page or 2))

        item_pages = []
        first_chunk = valid_lines[:first_n]
        item_pages.append({
            'page_type': 'first',
            'subtitle': cfg.tc_header_subtitle_p1 or _('Datos del cliente y primeros items'),
            'lines': [
                {'idx': idx, 'line': ln}
                for idx, ln in enumerate(first_chunk, start=1)
            ],
        })

        rem = valid_lines[first_n:]
        start_idx = len(first_chunk) + 1
        mid_count = 0
        for i in range(0, len(rem), next_n):
            chunk = rem[i:i + next_n]
            mid_count += 1
            sub = (
                cfg.tc_header_subtitle_mid
                if mid_count == 1
                else (cfg.tc_header_subtitle_mid_cont or cfg.tc_header_subtitle_mid)
            )
            item_pages.append({
                'page_type': 'middle',
                'subtitle': sub or _('Detalle tecnico por abertura'),
                'lines': [
                    {'idx': start_idx + offset, 'line': ln}
                    for offset, ln in enumerate(chunk)
                ],
            })

        total_pages = len(item_pages) + 1
        for p_no, page in enumerate(item_pages, start=1):
            page['page_no'] = p_no
            page['total_pages'] = total_pages

        subtotal_bruto = sum(ln.price_subtotal for ln in valid_lines)
        discount_line_sum = 0.0
        for ln in valid_lines:
            if ln.discount and ln.discount > 0:
                gross = (ln.price_unit or 0.0) * (ln.product_uom_qty or 0.0)
                discount_line_sum += gross * (ln.discount / 100.0)
        if discount_line_sum > 0:
            subtotal_bruto += discount_line_sum
        descuento_comercial = float(self.innova_tc_descuento_global or 0.0) + discount_line_sum
        subtotal_neto = max(0.0, subtotal_bruto - descuento_comercial)
        iva_amount = float(self.amount_tax or 0.0)
        if iva_amount <= 0.0 and (self.innova_tc_condicion_fiscal or cfg.tc_fiscal_condition) == 'con_factura':
            iva_amount = round(subtotal_neto * 0.13, 2)
            total_facturado = subtotal_neto + iva_amount
        else:
            total_facturado = max(0.0, float(self.amount_total or 0.0) - float(self.innova_tc_descuento_global or 0.0))

        p1_pct = float(cfg.tc_payment_p1_pct or 40.0)
        p2_pct = float(cfg.tc_payment_p2_pct or 30.0)
        p3_pct = float(cfg.tc_payment_p3_pct or 30.0)
        p1_amt = round(total_facturado * (p1_pct / 100.0), 2)
        p2_amt = round(total_facturado * (p2_pct / 100.0), 2)
        p3_amt = round(total_facturado - p1_amt - p2_amt, 2) if abs((p1_pct + p2_pct + p3_pct) - 100.0) < 0.01 else round(total_facturado * (p3_pct / 100.0), 2)

        cond_lines = [c.strip().lstrip('•').lstrip('-').strip() for c in (cfg.tc_commercial_conditions or '').splitlines() if c.strip()]
        inc_lines = [c.strip().lstrip('•').lstrip('-').strip() for c in (cfg.tc_includes_text or '').splitlines() if c.strip()]
        exc_lines = [c.strip().lstrip('•').lstrip('-').strip() for c in (cfg.tc_excludes_text or '').splitlines() if c.strip()]

        fiscal_code = self.innova_tc_condicion_fiscal or cfg.tc_fiscal_condition or 'con_factura'
        fiscal_short = _('CON FACTURA') if fiscal_code == 'con_factura' else _('SIN FACTURA')
        fiscal_banner = (
            _('CONDICIÓN FISCAL: PRECIO FINAL CON FACTURA INCLUIDA')
            if fiscal_code == 'con_factura'
            else _('CONDICIÓN FISCAL: PRECIO NETO SIN FACTURA')
        )
        currency_label = f"{self.currency_id.full_name or self.currency_id.name or 'Bolivianos'} ({self.currency_id.symbol or 'Bs'})"

        return {
            'item_pages': item_pages,
            'summary_page_no': total_pages,
            'total_pages': total_pages,
            'summary_subtitle': cfg.tc_header_subtitle_last or _('Resumen economico y condiciones comerciales'),
            'total_units': sum(int(ln.product_uom_qty or 0) for ln in valid_lines),
            'total_m2': self.get_innova_cotizacion_total_m2(),
            'subtotal_bruto': subtotal_bruto,
            'descuento_comercial': descuento_comercial,
            'subtotal_neto': subtotal_neto,
            'iva_amount': iva_amount,
            'total_facturado': total_facturado,
            'payment_schedule': [
                {'label': cfg.tc_payment_p1_label or '40% a la firma / inicio', 'amount': p1_amt},
                {'label': cfg.tc_payment_p2_label or '30% al alcanzar 40% de avance', 'amount': p2_amt},
                {'label': cfg.tc_payment_p3_label or '30% contra conclusion y entrega', 'amount': p3_amt},
            ],
            'cond_lines': cond_lines,
            'inc_lines': inc_lines,
            'exc_lines': exc_lines,
            'fiscal_short': fiscal_short,
            'fiscal_banner': fiscal_banner,
            'currency_label': currency_label,
        }

    def get_innova_cotizacion_op21_summary(self):
        self.ensure_one()
        total_glass_kg = 0.0
        total_gasket_m = 0.0
        total_felpa_m = 0.0
        total_brackets = 0.0
        total_units = 0
        fallback_compound_panes = 0
        fallback_compound_glass_m2 = 0.0
        has_compound_lines = False
        for line in self.order_line.filtered(lambda l: not l.display_type):
            qty = int(line.product_uom_qty or 0)
            total_units += qty
            if 'innova_scheme_id' in line._fields and line.innova_scheme_id:
                sc = line.innova_scheme_id
                sc_qty = sc.quotation_qty if getattr(sc, 'quotation_qty', 1) > 0 else 1
                factor = (line.product_uom_qty or 1.0) / float(sc_qty)
                total_glass_kg += float(getattr(sc, 'total_glass_weight_kg', 0.0) or 0.0) * factor
                total_gasket_m += float(getattr(sc, 'total_gasket_length_m', 0.0) or 0.0) * factor
                total_felpa_m += float(getattr(sc, 'total_felpa_length_m', 0.0) or 0.0) * factor
                total_brackets += float(getattr(sc, 'total_bracket_qty', 0.0) or 0.0) * factor
            cinfo = line._get_compound_info()
            if cinfo.get('is_compound'):
                has_compound_lines = True
                line_qty = max(1, qty)
                fallback_compound_panes += int(cinfo.get('panes', 0) or 0) * line_qty
                fallback_compound_glass_m2 += float(cinfo.get('glass_m2', 0.0) or 0.0) * line_qty

        order_compound_panes = (
            int(getattr(self, 'innova_compound_total_panes', 0) or 0)
            if 'innova_compound_total_panes' in self._fields else 0
        )
        order_compound_glass_m2 = (
            float(getattr(self, 'innova_compound_total_glass_m2', 0.0) or 0.0)
            if 'innova_compound_total_glass_m2' in self._fields else 0.0
        )
        compound_total_panes = order_compound_panes or fallback_compound_panes
        compound_total_glass_m2 = order_compound_glass_m2 or fallback_compound_glass_m2
        if compound_total_panes > 0 or compound_total_glass_m2 > 0.0:
            has_compound_lines = True

        return {
            'total_units': total_units,
            'total_m2': self.get_innova_cotizacion_total_m2(),
            'total_glass_kg': round(total_glass_kg, 2),
            'total_gasket_m': round(total_gasket_m, 2),
            'total_felpa_m': round(total_felpa_m, 2),
            'total_brackets': int(round(total_brackets)),
            'has_compound_lines': has_compound_lines,
            'compound_total_panes': int(compound_total_panes),
            'compound_total_glass_m2': round(float(compound_total_glass_m2), 2),
        }

    def get_innova_cotizacion_bank_accounts(self):
        self.ensure_one()
        partner = self.company_id.partner_id
        if not partner:
            return self.env["res.partner.bank"]
        return partner.bank_ids[:2]

    def get_innova_cotizacion_total_m2(self):
        self.ensure_one()
        total = 0.0
        for line in self.order_line.filtered(lambda l: not l.display_type):
            try:
                total += float(line._get_cotizacion_m2() or 0.0) * float(line.product_uom_qty or 1.0)
            except (ValueError, TypeError):
                pass
        return total

    def get_order_lines_grouped_by_location(self):
        self.ensure_one()
        groups = []
        current_location = None
        current_group = None
        for line in self.order_line.filtered(lambda l: not l.display_type):
            loc_name = line._get_cotizacion_location_name()
            if loc_name != current_location:
                current_location = loc_name
                current_group = {
                    'location_name': loc_name,
                    'tipo': line._get_cotizacion_ubicacion_tipo(),
                    'caracts': line._get_cotizacion_ubicacion_caracts(),
                    'lines': [],
                }
                groups.append(current_group)
            current_group['lines'].append(line)
        return groups

    def _get_cotizacion_conditions(self):
        self.ensure_one()
        conds = []
        if 'innova_validez_oferta' in self._fields \
                and self.innova_validez_oferta:
            val = self.innova_validez_oferta
        elif self.validity_date:
            val = _('Vigente hasta %s') % self.validity_date
        else:
            val = _('30 dias')
        conds.append((_('Validez de la oferta'), val))
        if 'innova_tiempo_entrega' in self._fields \
                and self.innova_tiempo_entrega:
            conds.append((_('Tiempo de entrega'), self.innova_tiempo_entrega))
        pago = ''
        if 'innova_modalidad_pago' in self._fields \
                and self.innova_modalidad_pago:
            pago = self.innova_modalidad_pago
        elif self.payment_term_id:
            pago = self.payment_term_id.name
        if pago:
            conds.append((_('Modalidad de pago'), pago))
        if 'innova_modalidad_trabajo' in self._fields \
                and self.innova_modalidad_trabajo:
            conds.append((_('Modalidad de trabajo'),
                          self.innova_modalidad_trabajo))
        return conds


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    innova_tc_vista = fields.Selection([
        ('VISTA INTERIOR', 'VISTA INTERIOR'),
        ('VISTA EXTERIOR', 'VISTA EXTERIOR'),
    ], string='Vista del Croquis (TC)', default='VISTA INTERIOR')
    innova_tc_observacion = fields.Char(
        string='Observacion Tecnica del Item (TC)',
        help='Observacion impresa al pie de la tarjeta en la Cotizacion Tecnica Comercial.')
    innova_cot_svg_final = fields.Html(
        compute='_compute_innova_cot_svg', sanitize=False,
        string='SVG endurecido para cotizacion')
    innova_cot_svg_ok = fields.Boolean(
        compute='_compute_innova_cot_svg', string='SVG bien formado')

    def _get_innova_val(self, field_name, default=''):
        self.ensure_one()
        if field_name not in self._fields:
            return default
        try:
            val = getattr(self, field_name)
            if not val:
                return default
            if hasattr(val, '_name') and hasattr(val, 'name'):
                return val.name or default
            return val
        except Exception:
            return default

    def _get_tc_item_code(self, idx_fallback=1):
        self.ensure_one()
        if 'innova_item_code' in self._fields and self.innova_item_code:
            return str(self.innova_item_code).strip()
        if 'innova_scheme_id' in self._fields and self.innova_scheme_id and self.innova_scheme_id.code:
            return str(self.innova_scheme_id.code).strip()
        op_type = 'corrediza'
        if 'innova_scheme_id' in self._fields and self.innova_scheme_id and self.innova_scheme_id.opening_type:
            op_type = self.innova_scheme_id.opening_type
        prefix = 'F' if op_type == 'fijo' else ('P' if op_type == 'batiente' else 'V')
        return f"{prefix}-{idx_fallback:02d}"

    def _get_tc_view_label(self):
        self.ensure_one()
        if self.innova_tc_vista:
            return self.innova_tc_vista
        cfg = self.order_id._get_innova_cotizacion_config()
        return cfg.tc_default_view_label or 'VISTA INTERIOR'

    def _is_compound_line(self):
        self.ensure_one()
        try:
            if 'innova_is_compound' in self._fields and getattr(self, 'innova_is_compound', False):
                return True
            if 'innova_scheme_id' in self._fields and self.innova_scheme_id:
                sc = self.innova_scheme_id
                if 'is_compound_design' in sc._fields and getattr(sc, 'is_compound_design', False):
                    return True
        except Exception:
            return False
        return False

    def _get_compound_info(self):
        self.ensure_one()
        info = {
            'is_compound': False,
            'template_name': '',
            'summary': '',
            'panes': 0,
            'glass_m2': 0.0,
        }
        if not self._is_compound_line():
            return info
        info['is_compound'] = True
        try:
            tpl_name = ''
            if 'innova_compound_template_id' in self._fields and getattr(self, 'innova_compound_template_id', False):
                tpl_name = getattr(self.innova_compound_template_id, 'name', '') or ''
            sc = self.innova_scheme_id if ('innova_scheme_id' in self._fields and self.innova_scheme_id) else False
            if not tpl_name and sc and 'compound_template_id' in sc._fields and getattr(sc, 'compound_template_id', False):
                tpl_name = getattr(sc.compound_template_id, 'name', '') or ''
            info['template_name'] = str(tpl_name).strip()

            if 'innova_compound_summary' in self._fields and getattr(self, 'innova_compound_summary', ''):
                info['summary'] = str(getattr(self, 'innova_compound_summary', '')).strip()

            if sc:
                if 'compound_glass_panes' in sc._fields:
                    info['panes'] = int(getattr(sc, 'compound_glass_panes', 0) or 0)
                if 'compound_glass_m2' in sc._fields:
                    info['glass_m2'] = round(float(getattr(sc, 'compound_glass_m2', 0.0) or 0.0), 2)
        except Exception:
            pass
        return info

    def _get_compound_svg_raw(self):
        self.ensure_one()
        if not self._is_compound_line():
            return ''
        try:
            if 'innova_scheme_id' in self._fields and self.innova_scheme_id:
                sc = self.innova_scheme_id
                if 'compound_svg_preview' in sc._fields and getattr(sc, 'compound_svg_preview', False):
                    return str(sc.compound_svg_preview)
        except Exception:
            return ''
        return ''

    def _get_cotizacion_color_info(self):
        self.ensure_one()
        color_name = ''
        color_hex = ''
        color_rec = False
        try:
            if 'innova_color_id' in self._fields and getattr(self, 'innova_color_id', False):
                color_rec = self.innova_color_id
            elif ('innova_scheme_id' in self._fields and self.innova_scheme_id
                    and 'innova_color_id' in self.innova_scheme_id._fields
                    and getattr(self.innova_scheme_id, 'innova_color_id', False)):
                color_rec = self.innova_scheme_id.innova_color_id

            if color_rec:
                color_name = str(getattr(color_rec, 'name', '') or '').strip()

            raw_hex = ''
            if 'innova_color_hex' in self._fields and getattr(self, 'innova_color_hex', ''):
                raw_hex = str(getattr(self, 'innova_color_hex', '')).strip()
            elif 'color_hex' in self._fields and getattr(self, 'color_hex', ''):
                raw_hex = str(getattr(self, 'color_hex', '')).strip()
            elif color_rec:
                for attr in ('hex_value', 'color_hex', 'innova_color_hex', 'hex_code'):
                    if attr in color_rec._fields and getattr(color_rec, attr, ''):
                        raw_hex = str(getattr(color_rec, attr, '')).strip()
                        break

            if raw_hex and re.match(r'^#[0-9a-fA-F]{3,6}$', raw_hex):
                color_hex = raw_hex
        except Exception:
            pass
        return {'name': color_name, 'hex': color_hex}

    def _get_tc_title(self):
        self.ensure_one()
        base_title = ''
        typo = self._get_cotizacion_typology_name()
        if typo:
            base_title = typo
        elif 'innova_scheme_id' in self._fields and self.innova_scheme_id and self.innova_scheme_id.name:
            base_title = self.innova_scheme_id.name.split('[')[0].strip()
        else:
            base_title = self._format_description_short(65)

        cinfo = self._get_compound_info()
        if cinfo.get('is_compound'):
            tpl = cinfo.get('template_name')
            if tpl:
                if not base_title:
                    return tpl
                if tpl.lower() not in base_title.lower():
                    return f"{base_title} ({tpl})"
        return base_title

    def _get_tc_observation(self):
        self.ensure_one()
        if self.innova_tc_observacion and self.innova_tc_observacion.strip():
            base_obs = self.innova_tc_observacion.strip()
        else:
            op_type = ''
            if 'innova_scheme_id' in self._fields and self.innova_scheme_id:
                op_type = self.innova_scheme_id.opening_type or ''
            if op_type == 'fijo':
                base_obs = _('Paño fijo. Sellado perimetral incluido.')
            elif op_type == 'batiente':
                base_obs = _('Apertura hacia interior. Medidas sujetas a verificación final.')
            else:
                base_obs = _('Sentido de apertura según plano aprobado. Medidas sujetas a verificación final.')

        cinfo = self._get_compound_info()
        if cinfo.get('is_compound'):
            extra_parts = []
            if cinfo.get('summary'):
                extra_parts.append(cinfo['summary'])
            metrics = []
            if cinfo.get('panes', 0) > 0:
                metrics.append(_('%s paños') % cinfo['panes'])
            if cinfo.get('glass_m2', 0.0) > 0.0:
                metrics.append(_('%.2f m² vidrio compuesto') % cinfo['glass_m2'])
            if metrics:
                extra_parts.append(' · '.join(metrics))
            if extra_parts:
                return f"{base_obs} | " + " — ".join(extra_parts)
        return base_obs

    def _get_tc_clean_svg(self):
        self.ensure_one()
        compound_raw = self._get_compound_svg_raw()
        if compound_raw:
            uid = 'tc%d' % (self.id or 0)
            svg = self._sanitize_svg_for_pdf(compound_raw, uid)
            if svg:
                svg = self._harden_svg_for_pdf(svg, uid)
                if self._svg_is_wellformed(svg):
                    return Markup(svg)

        w = float(self._get_innova_val('innova_width', 1000.0) or 1000.0)
        h = float(self._get_innova_val('innova_height', 1000.0) or 1000.0)
        w_int, h_int = int(round(w)), int(round(h))
        num_l = 1
        op_type = 'fijo'
        op_dir = 'none'
        if 'innova_scheme_id' in self._fields and self.innova_scheme_id:
            sc = self.innova_scheme_id
            num_l = max(1, int(sc.leaf_count or 1))
            op_type = sc.opening_type or 'fijo'
            op_dir = sc.opening_dir or 'none'

        max_draw_w, max_draw_h = 155.0, 145.0
        scale = min(max_draw_w / max(100.0, w), max_draw_h / max(100.0, h))
        dw = max(55.0, w * scale)
        dh = max(55.0, h * scale)
        ox = (220.0 - dw) / 2.0
        oy = (175.0 - dh) / 2.0
        fr = 5.0

        svg_parts = [
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 265 215" width="210" height="170" style="width:100%;height:170px;display:block;margin:0 auto;">',
            f'<rect x="{ox:.1f}" y="{oy:.1f}" width="{dw:.1f}" height="{dh:.1f}" fill="#f8fafc" stroke="#334155" stroke-width="2"/>',
            f'<rect x="{ox+fr:.1f}" y="{oy+fr:.1f}" width="{dw-2*fr:.1f}" height="{dh-2*fr:.1f}" fill="#e0f2fe" stroke="#475569" stroke-width="1.2"/>',
        ]
        iw = dw - 2 * fr
        ih = dh - 2 * fr
        lw = iw / num_l
        for i in range(num_l):
            lx = ox + fr + i * lw
            ly = oy + fr
            svg_parts.append(
                f'<rect x="{lx:.1f}" y="{ly:.1f}" width="{lw:.1f}" height="{ih:.1f}" fill="#e0f2fe" fill-opacity="0.75" stroke="#475569" stroke-width="1.2"/>'
            )
            svg_parts.append(
                f'<rect x="{lx+3:.1f}" y="{ly+3:.1f}" width="{max(4.0, lw-6):.1f}" height="{max(4.0, ih-6):.1f}" fill="#bae6fd" fill-opacity="0.45" stroke="#94a3b8" stroke-width="0.8"/>'
            )
            if op_type == 'batiente':
                if op_dir == 'left':
                    svg_parts.append(
                        f'<polyline points="{lx+lw-3:.1f},{ly+3:.1f} {lx+3:.1f},{ly+ih/2:.1f} {lx+lw-3:.1f},{ly+ih-3:.1f}" fill="none" stroke="#64748b" stroke-width="1" stroke-dasharray="4,3"/>'
                    )
                else:
                    svg_parts.append(
                        f'<polyline points="{lx+3:.1f},{ly+3:.1f} {lx+lw-3:.1f},{ly+ih/2:.1f} {lx+3:.1f},{ly+ih-3:.1f}" fill="none" stroke="#64748b" stroke-width="1" stroke-dasharray="4,3"/>'
                    )
            elif op_type == 'proyectante':
                svg_parts.append(
                    f'<polyline points="{lx+3:.1f},{ly+ih-3:.1f} {lx+lw/2:.1f},{ly+3:.1f} {lx+lw-3:.1f},{ly+ih-3:.1f}" fill="none" stroke="#64748b" stroke-width="1" stroke-dasharray="4,3"/>'
                )
            elif op_type == 'corrediza':
                cx, cy = lx + lw / 2.0, ly + ih / 2.0
                svg_parts.append(
                    f'<line x1="{cx-10:.1f}" y1="{cy:.1f}" x2="{cx+10:.1f}" y2="{cy:.1f}" stroke="#334155" stroke-width="1.5"/>'
                )

        cy_line = oy + dh + 14.0
        svg_parts.extend([
            f'<line x1="{ox:.1f}" y1="{cy_line-4:.1f}" x2="{ox:.1f}" y2="{cy_line+4:.1f}" stroke="#475569" stroke-width="1.2"/>',
            f'<line x1="{ox+dw:.1f}" y1="{cy_line-4:.1f}" x2="{ox+dw:.1f}" y2="{cy_line+4:.1f}" stroke="#475569" stroke-width="1.2"/>',
            f'<line x1="{ox:.1f}" y1="{cy_line:.1f}" x2="{ox+dw:.1f}" y2="{cy_line:.1f}" stroke="#475569" stroke-width="1.2"/>',
            f'<text x="{ox+dw/2:.1f}" y="{cy_line+13:.1f}" font-family="DejaVu Sans,sans-serif" font-size="9.5" font-weight="bold" fill="#1e293b" text-anchor="middle">ANCHO {w_int} mm</text>',
        ])
        cx_line = ox + dw + 14.0
        tx = cx_line + 12.0
        ty = oy + dh / 2.0
        svg_parts.extend([
            f'<line x1="{cx_line-4:.1f}" y1="{oy:.1f}" x2="{cx_line+4:.1f}" y2="{oy:.1f}" stroke="#475569" stroke-width="1.2"/>',
            f'<line x1="{cx_line-4:.1f}" y1="{oy+dh:.1f}" x2="{cx_line+4:.1f}" y2="{oy+dh:.1f}" stroke="#475569" stroke-width="1.2"/>',
            f'<line x1="{cx_line:.1f}" y1="{oy:.1f}" x2="{cx_line:.1f}" y2="{oy+dh:.1f}" stroke="#475569" stroke-width="1.2"/>',
            f'<text x="{tx:.1f}" y="{ty:.1f}" font-family="DejaVu Sans,sans-serif" font-size="9.5" font-weight="bold" fill="#1e293b" text-anchor="middle" transform="rotate(-90 {tx:.1f} {ty:.1f})">ALTO {h_int} mm</text>',
            '</svg>',
        ])
        return Markup("".join(svg_parts))

    def _get_cotizacion_location_name(self):
        self.ensure_one()
        if 'innova_ubicacion_id' in self._fields and self.innova_ubicacion_id:
            try:
                loc = self.innova_ubicacion_id
                if getattr(loc, 'name', ''):
                    return str(loc.name).strip()
                if getattr(loc, 'codigo', ''):
                    return str(loc.codigo).strip()
            except Exception:
                pass
        if 'innova_location' in self._fields:
            try:
                val = self.innova_location
                if val and isinstance(val, str):
                    val = val.strip()
                    if val and val.upper() not in ('S/U', ''):
                        return val
            except Exception:
                pass
        return 'S/U'

    def _get_cotizacion_ubicacion_tipo(self):
        self.ensure_one()
        if 'innova_ubicacion_id' in self._fields and self.innova_ubicacion_id:
            try:
                tipo = self.innova_ubicacion_id.tipo_id
                if tipo and getattr(tipo, 'name', ''):
                    return str(tipo.name).strip()
            except Exception:
                pass
        return ''

    def _get_cotizacion_ubicacion_caracts(self):
        self.ensure_one()
        if 'innova_ubicacion_id' in self._fields and self.innova_ubicacion_id:
            try:
                ub = self.innova_ubicacion_id
                txt = getattr(ub, 'caracteristicas_txt', '')
                if txt:
                    return str(txt).strip()
                caracts = getattr(ub, 'caracteristica_ids', False)
                if caracts:
                    names = [c.name for c in caracts
                             if getattr(c, 'name', '')]
                    if names:
                        return ', '.join(names)
            except Exception:
                pass
        return ''

    def _get_cotizacion_serie_name(self):
        self.ensure_one()
        if 'innova_scheme_id' not in self._fields \
                or not self.innova_scheme_id:
            return ''
        scheme = self.innova_scheme_id
        if 'serie_id' in scheme._fields and scheme.serie_id:
            try:
                return scheme.serie_id.name or ''
            except Exception:
                return ''
        return ''

    def _get_cotizacion_typology_name(self):
        self.ensure_one()
        if 'innova_scheme_id' not in self._fields \
                or not self.innova_scheme_id:
            return ''
        scheme = self.innova_scheme_id
        if 'typology_id' in scheme._fields and scheme.typology_id:
            try:
                return scheme.typology_id.name or ''
            except Exception:
                return ''
        return ''

    def _get_cotizacion_recipe_names(self, component_type):
        self.ensure_one()
        if 'innova_scheme_id' not in self._fields \
                or not self.innova_scheme_id:
            return ''
        scheme = self.innova_scheme_id
        if 'line_ids' not in scheme._fields:
            return ''
        try:
            lines = scheme.line_ids.filtered(
                lambda l: l.component_type == component_type)
            if not lines:
                return ''
            names = []
            for ln in lines[:5]:
                nm = ''
                if 'product_id' in ln._fields and ln.product_id:
                    nm = ln.product_id.name or ''
                if not nm and 'piece_id' in ln._fields and ln.piece_id:
                    nm = ln.piece_id.name or ''
                if nm:
                    nm = re.sub(r"\s*\((Línea 20|Línea 25|Moderna 60|Moderna 85|Alvi 85)\)\s*$", "", nm).strip()
                    mult = 0
                    if 'multiplier' in ln._fields:
                        try:
                            mult = int(ln.multiplier or 0)
                        except (ValueError, TypeError):
                            mult = 0
                    names.append('%s x%d' % (nm, mult) if mult > 1 else nm)
            return ', '.join(names)
        except Exception:
            return ''

    def _get_cotizacion_glass_tone(self):
        self.ensure_one()
        txt = (self._get_cotizacion_recipe_names('vidrio') or '').lower()
        if not txt:
            return 'Incoloro'
        for key, lab in [('dvh', 'DVH Termopanel'), ('bronce', 'Bronce'),
                         ('gris', 'Gris'), ('verde', 'Verde'),
                         ('azul', 'Azul'), ('esmerilado', 'Esmerilado'),
                         ('reflectivo', 'Reflectivo'), ('templado', 'Templado'),
                         ('tintado', 'Tintado'), ('ahumado', 'Ahumado'),
                         ('incoloro', 'Incoloro')]:
            if key in txt:
                return lab
        return 'Incoloro'

    def _get_cotizacion_m2(self):
        self.ensure_one()
        try:
            w = float(self._get_innova_val('innova_width', 0.0) or 0.0)
            h = float(self._get_innova_val('innova_height', 0.0) or 0.0)
            if w > 0 and h > 0:
                return (w * h) / 1000000.0
        except (ValueError, TypeError):
            pass
        raw = self._get_innova_val('innova_m2', 0.0)
        try:
            val = float(raw or 0.0)
            qty = float(self.product_uom_qty or 1.0)
            return (val / qty) if qty > 0 else val
        except (ValueError, TypeError):
            return 0.0

    def _format_description_short(self, max_len=80):
        self.ensure_one()
        name = self.name or ''
        main_desc = name.split('\n')[0].strip()
        main_desc = main_desc.replace('\x0c', ' ').replace('|', ' - ')
        if len(main_desc) > max_len:
            main_desc = main_desc[:max_len - 3] + '...'
        return main_desc

    # ------------------------------------------------------------
    # SANITIZACION SVG (13 capas)
    # ------------------------------------------------------------
    def _sanitize_svg_for_pdf(self, html_str, uid):
        m = re.search(r'(<svg[\s\S]*?</svg>)', html_str, re.IGNORECASE)
        if not m:
            return None
        svg = m.group(1)
        svg = re.sub(r'<filter[\s\S]*?</filter>', '', svg, flags=re.IGNORECASE)
        svg = re.sub(r'\sfilter="[^"]*"', '', svg)
        svg = re.sub(r'filter:\s*url\([^)]*\);?', '', svg)
        svg = re.sub(r'fill="url\(#glassGrad3D[^"]*\)"',
                     'fill="#bae6fd" fill-opacity="0.5"', svg)
        svg = re.sub(r'fill="url\(#glassGrad[^"]*\)"',
                     'fill="#bae6fd" fill-opacity="0.4"', svg)
        svg = re.sub(r'fill="url\(#frameGrad3D[^"]*\)"', 'fill="#94a3b8"', svg)
        svg = re.sub(r'fill="url\(#alumGrad[^"]*\)"', 'fill="#94a3b8"', svg)
        svg = re.sub(r'fill="url\(#woodPattern[^"]*\)"', 'fill="#b45309"', svg)
        svg = re.sub(r'fill="url\(#[^)]*\)"', 'fill="#e2e8f0"', svg)
        svg = re.sub(r'<linearGradient[\s\S]*?</linearGradient>', '',
                     svg, flags=re.IGNORECASE)
        svg = re.sub(r'<pattern[\s\S]*?</pattern>', '', svg, flags=re.IGNORECASE)
        svg = re.sub(r'<defs>\s*</defs>', '', svg)
        for mid in ('arrowStart', 'arrowEnd', 'tick'):
            svg = svg.replace('url(#%s)' % mid, 'url(#%s_%s)' % (mid, uid))
            svg = svg.replace('id="%s"' % mid, 'id="%s_%s"' % (mid, uid))
        svg = re.sub(r'box-shadow:[^;"]*;?', '', svg)
        if re.search(r'<svg[^>]*style="', svg):
            svg = re.sub(r'(<svg[^>]*?)style="[^"]*"',
                         r'\1style="width:100%;height:100%;"', svg, count=1)
        else:
            svg = svg.replace('<svg',
                              '<svg style="width:100%;height:100%;"', 1)
        return svg

    def _harden_svg_for_pdf(self, svg, uid):
        svg = re.sub(r'<script[\s\S]*?</script>', '', svg, flags=re.IGNORECASE)
        svg = re.sub(r'<foreignObject[\s\S]*?</foreignObject>', '',
                     svg, flags=re.IGNORECASE)
        svg = re.sub(r'\son[a-z]+\s*=\s*"[^"]*"', '', svg, flags=re.IGNORECASE)
        svg = re.sub(r"\son[a-z]+\s*=\s*'[^']*'", '', svg, flags=re.IGNORECASE)
        svg = svg.replace('currentColor', '#000000')
        if 'xmlns=' not in svg:
            svg = svg.replace(
                '<svg', '<svg xmlns="http://www.w3.org/2000/svg"', 1)
        if 'xlink:' in svg and 'xmlns:xlink=' not in svg:
            svg = svg.replace(
                '<svg', '<svg xmlns:xlink="http://www.w3.org/1999/xlink"', 1)
        m = re.search(
            r'viewBox="[\d.\-]+[, ][\d.\-]+[, ]([\d.]+)[, ]([\d.]+)"', svg)
        if m and not re.search(r'<svg[^>]*\swidth=', svg):
            vb_w = float(m.group(1)) or 1.0
            vb_h = float(m.group(2)) or 1.0
            scale = 320.0 / vb_w
            svg = svg.replace(
                '<svg', '<svg width="%d" height="%d"' % (
                    int(vb_w * scale), int(vb_h * scale)), 1)
        svg = re.sub(r'&(?!(amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)',
                     '&amp;', svg)
        return svg

    def _svg_is_wellformed(self, svg):
        try:
            from xml.etree import ElementTree as ET
            ET.fromstring(svg.encode('utf-8'))
            return True
        except Exception:
            return False

    @api.depends('innova_preview_svg', 'innova_scheme_id.technical_svg')
    def _compute_innova_cot_svg(self):
        for line in self:
            html_str = line._get_compound_svg_raw()
            if not html_str and 'innova_preview_svg' in line._fields \
                    and line.innova_preview_svg:
                try:
                    html_str = str(line.innova_preview_svg)
                except Exception:
                    html_str = ''
            if not html_str:
                if ('innova_scheme_id' in line._fields
                        and line.innova_scheme_id
                        and 'technical_svg' in line.innova_scheme_id._fields
                        and line.innova_scheme_id.technical_svg):
                    try:
                        html_str = str(line.innova_scheme_id.technical_svg)
                    except Exception:
                        html_str = ''
            if not html_str:
                line.innova_cot_svg_final = Markup(
                    "<span style='font-size:8px;color:#999;'>N/A</span>")
                line.innova_cot_svg_ok = False
                continue
            uid = 'c%d' % (line.id or 0)
            svg = line._sanitize_svg_for_pdf(html_str, uid)
            if not svg:
                line.innova_cot_svg_final = Markup(
                    "<span style='font-size:8px;color:#999;'>N/A</span>")
                line.innova_cot_svg_ok = False
                continue
            svg = line._harden_svg_for_pdf(svg, uid)
            ok = line._svg_is_wellformed(svg)
            line.innova_cot_svg_ok = ok
            line.innova_cot_svg_final = Markup(svg) if ok else Markup(
                "<span style='font-size:8px;color:#999;'>N/A</span>")
