# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from markupsafe import Markup
from odoo import api, fields, models, _


class ResCompanyInnovaQuoteBranding(models.Model):
    _inherit = 'res.company'

    innova_default_quote_layout = fields.Selection([
        ('modern', 'Moderna Ejecutiva 540 (Tarjetas con Plano y Ficha)'),
        ('formal', 'Formal Corporativa / Licitación (Tabla Estructurada)'),
        ('traditional', 'Tradicional OP 2.1 Clásica (Compacta con Desglose)'),
    ], string='Diseño Cotización Predeterminado', default='modern')

    innova_quote_header_banner = fields.Binary(
        string='Membrete Superior Cotización (Imagen)',
        attachment=True,
    )
    innova_quote_footer_notes = fields.Text(
        string='Notas Legales / Condiciones Generales Pie de Cotización',
        default='Validez de la oferta: 15 días calendario. Los tiempos de fabricación corren a partir de la aprobación de planos finales y abono del anticipo.',
    )


class SaleOrderInnovaQuotePro(models.Model):
    _inherit = 'sale.order'

    innova_quote_layout_style = fields.Selection([
        ('modern', 'Moderna Ejecutiva 540'),
        ('formal', 'Formal Corporativa / Licitación'),
        ('traditional', 'Tradicional OP 2.1 Clásica'),
    ], string='Diseño Visual de Cotización', default=lambda self: self.env.company.innova_default_quote_layout or 'modern', required=True)

    innova_quote_show_drawings = fields.Boolean(
        string='Mostrar Planos 2D / Capturas 3D por Ítem',
        default=True,
    )
    innova_quote_drawing_source = fields.Selection([
        ('svg_2d', 'Plano Vectorial 2D Acotado'),
        ('snapshot_3d', 'Captura Render 3D (PNG)'),
        ('both', 'Ambos (Plano 2D + Render 3D)'),
    ], string='Fuente Gráfica de Abertura', default='svg_2d', required=True)

    innova_quote_drawing_size = fields.Selection([
        ('compact', 'Compacto (90 px)'),
        ('medium', 'Mediano (140 px)'),
        ('large', 'Grande (200 px)'),
    ], string='Tamaño de Plano en PDF', default='medium', required=True)

    innova_quote_group_installation = fields.Boolean(
        string='Desglosar Colocación / Instalación en Pie',
        default=True,
    )
    innova_quote_delivery_terms = fields.Char(
        string='Plazo de Entrega Pactado',
        default='15 días hábiles',
    )
    innova_quote_payment_terms_note = fields.Char(
        string='Condiciones de Pago',
        default='50% anticipo, 50% contra entrega en obra',
    )

    # Multi-Currency Simultaneous Footer Conversion
    innova_use_custom_fx = fields.Boolean(
        string='Fijar Tipo de Cambio Pactado en Cotización',
        default=False,
        help='Permite congelar tasas de cambio específicas para esta cotización en lugar de usar la tasa diaria de res.currency.',
    )
    innova_secondary_currency_id = fields.Many2one(
        'res.currency',
        string='Divisa Equivalente 1 (Pie PDF)',
        default=lambda self: self.env['res.currency'].search([('name', '=', 'USD')], limit=1),
    )
    innova_secondary_fx_rate = fields.Float(
        string='Tasa Cambio Divisa 1 (1 Divisa = X Moneda Pedido)',
        digits=(12, 4),
        default=6.96,
    )
    innova_tertiary_currency_id = fields.Many2one(
        'res.currency',
        string='Divisa Equivalente 2 (Opcional)',
    )
    innova_tertiary_fx_rate = fields.Float(
        string='Tasa Cambio Divisa 2 (1 Divisa = X Moneda Pedido)',
        digits=(12, 4),
        default=7.60,
    )

    def _format_innova_money(self, amount, currency_rec=None):
        self.ensure_one()
        curr = currency_rec or self.currency_id or self.company_id.currency_id
        digits = curr.decimal_places if curr else 2
        fmt = getattr(self.company_id, 'innova_currency_format', 'us') or 'us'
        fmt_str = "{:,." + str(digits) + "f}"
        num_txt = fmt_str.format(float(amount or 0.0))
        if fmt != 'us':
            num_txt = num_txt.replace(',', 'X').replace('.', ',').replace('X', '.')
        sym = curr.symbol or curr.name or ''
        return f"{sym} {num_txt}".strip()

    def _convert_amount_to_target_currency(self, amount, target_curr, custom_rate=0.0):
        self.ensure_one()
        base_curr = self.currency_id or self.company_id.currency_id
        val = float(amount or 0.0)
        if not target_curr or target_curr == base_curr:
            return val, 1.0

        if self.innova_use_custom_fx and custom_rate and float(custom_rate) > 0.0:
            rate = float(custom_rate)
            return round(val / rate, target_curr.decimal_places or 2), rate

        date_ref = self.date_order.date() if self.date_order else fields.Date.context_today(self)
        conv_val = base_curr._convert(val, target_curr, self.company_id, date_ref)
        implied_rate = round(val / conv_val, 4) if conv_val else 0.0
        return conv_val, implied_rate

    def _get_innova_quote_multicurrency_summary(self):
        """Return list of converted total dicts for secondary and tertiary currencies shown in PDF footer."""
        self.ensure_one()
        results = []
        base_curr = self.currency_id or self.company_id.currency_id

        pairs = [
            (self.innova_secondary_currency_id, self.innova_secondary_fx_rate),
            (self.innova_tertiary_currency_id, self.innova_tertiary_fx_rate),
        ]
        seen_ids = set()
        for t_curr, c_rate in pairs:
            if not t_curr or t_curr == base_curr or t_curr.id in seen_ids:
                continue
            seen_ids.add(t_curr.id)
            sub_conv, rate_used = self._convert_amount_to_target_currency(self.amount_untaxed, t_curr, c_rate)
            tax_conv, _ = self._convert_amount_to_target_currency(self.amount_tax, t_curr, c_rate)
            tot_conv, _ = self._convert_amount_to_target_currency(self.amount_total, t_curr, c_rate)
            results.append({
                'currency_name': t_curr.name,
                'currency_symbol': t_curr.symbol or t_curr.name,
                'rate_display': f"{rate_used:.2f}" if rate_used else '',
                'subtotal_formatted': self._format_innova_money(sub_conv, t_curr),
                'tax_formatted': self._format_innova_money(tax_conv, t_curr),
                'total_formatted': self._format_innova_money(tot_conv, t_curr),
            })
        return results

    def _get_innova_drawing_px(self):
        self.ensure_one()
        mapping = {'compact': 90, 'medium': 140, 'large': 200}
        return mapping.get(self.innova_quote_drawing_size or 'medium', 140)

    def _get_innova_line_visual_payload(self, line, index=1):
        """Extract scaled 2D SVG / 3D PNG and technical specification summary for a sale.order.line."""
        self.ensure_one()
        sc = getattr(line, 'innova_scheme_id', False)
        item_code = (sc.code if (sc and sc.code) else f"IT-{index:02d}")
        px = self._get_innova_drawing_px()

        if not sc:
            return {
                'item_code': item_code,
                'title': line.product_id.display_name if line.product_id else (line.name or ''),
                'serie': '',
                'color': '',
                'dimensions': '',
                'opening': '',
                'glazing': '',
                'complements': '',
                'running_detail': line.name or '',
                'svg_html': False,
                'snapshot_b64': False,
                'img_px': px,
                'is_installation': 'instalaci' in (line.name or '').lower() or 'colocaci' in (line.name or '').lower(),
            }

        eff_color = line._get_innova_effective_color() if hasattr(line, '_get_innova_effective_color') else (line.innova_color_id or sc.innova_color_id)
        color_name = eff_color.name if eff_color else 'Estándar'
        serie_name = sc.serie_id.name if sc.serie_id else 'Estándar'
        w_mm = int(round(sc.width_std or 0.0))
        h_mm = int(round(sc.height_std or 0.0))
        leaves = int(sc.leaf_count or 1)
        op_label = dict(sc._fields['opening_type'].selection).get(sc.opening_type, sc.opening_type or '')

        # Glazing description (Single vs 3-Layer DVH)
        dvh_lines = sc.line_ids.filtered(lambda l: getattr(l, 'dvh_role', 'none') in ('dvh_outer', 'dvh_spacer', 'dvh_inner'))
        if dvh_lines:
            g_parts = [l.product_id.name for l in dvh_lines if l.product_id]
            glazing_txt = f"Termopanel DVH: {' + '.join(g_parts[:3])}"
        else:
            v_lines = sc.line_ids.filtered(lambda l: l.component_type == 'vidrio' and l.product_id)
            glazing_txt = ', '.join(dict.fromkeys(l.product_id.name for l in v_lines)) or 'Sin vidrio'

        # Complements summary (Tapajuntas, Premarco, Mosquitero, Cortina)
        comps = []
        if getattr(sc, 'trim_mode', 'none') != 'none':
            comps.append(f"Tapajuntas ({sc.trim_mode})")
        if getattr(sc, 'subframe_mode', 'none') != 'none':
            comps.append(f"Premarco ({sc.subframe_mode})")
        if getattr(sc, 'mosquito_mode', 'none') != 'none':
            comps.append(f"Mosquitero ({sc.mosquito_mode})")
        if getattr(sc, 'has_roller_shutter', False):
            comps.append("Cortina de Enrollar")
        comp_txt = ', '.join(comps) if comps else 'Estándar'

        running_detail = (
            f"{op_label.upper()} {serie_name}. Ancho: {w_mm} mm · Alto: {h_mm} mm · "
            f"{leaves} hoja(s) · Color: {color_name} · Acristalamiento: {glazing_txt}"
            + (f" · Complementos: {comp_txt}" if comps else "")
        )

        svg_raw = str(sc.technical_svg or '') if self.innova_quote_show_drawings and self.innova_quote_drawing_source in ('svg_2d', 'both') else ''
        snap_raw = getattr(sc, 'snapshot_3d_png', False) if self.innova_quote_show_drawings and self.innova_quote_drawing_source in ('snapshot_3d', 'both') else False

        return {
            'item_code': item_code,
            'title': sc.name or line.product_id.display_name,
            'serie': serie_name,
            'color': color_name,
            'dimensions': f"{w_mm} × {h_mm} mm",
            'opening': f"{op_label} ({leaves} hoja/s)",
            'glazing': glazing_txt,
            'complements': comp_txt,
            'running_detail': running_detail,
            'svg_html': Markup(svg_raw) if svg_raw else False,
            'snapshot_b64': snap_raw,
            'img_px': px,
            'is_installation': False,
        }

    def action_preview_innova_quote_pdf(self):
        self.ensure_one()
        return self.env.ref('innova_reporte_cotizacion_pro.action_report_innova_quote_pro').report_action(self)
