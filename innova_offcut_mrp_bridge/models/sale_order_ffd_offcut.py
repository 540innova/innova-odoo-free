# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from markupsafe import Markup
from odoo import api, fields, models, _


class SaleOrderFfdOffcutBridge(models.Model):
    _inherit = 'sale.order'

    reserved_offcut_ids = fields.One2many(
        'innova.offcut',
        'reserved_sale_order_id',
        string='Retazos Reservados en Almacén',
    )
    reserved_offcut_count = fields.Integer(
        string='Retazos Reservados',
        compute='_compute_reserved_offcut_count',
    )
    offcut_optimization_html = fields.Html(
        string='Reutilización Prioritaria de Retazos (WH/Stock/Retazos)',
        compute='_compute_offcut_optimization_html',
        sanitize=False,
    )

    @api.depends('reserved_offcut_ids')
    def _compute_reserved_offcut_count(self):
        for order in self:
            order.reserved_offcut_count = len(order.reserved_offcut_ids.filtered(lambda o: o.state == 'reserved'))

    @api.model
    def _pack_profiles_1d_with_offcuts(
        self,
        cuts,
        product=None,
        color=None,
        company=None,
        bar_length=6000.0,
        saw_kerf=5.0,
        bar_trim=10.0,
        use_existing_offcuts=True,
        sale_order=None,
    ):
        """First-Fit Decreasing (FFD) 1D packer consuming available offcuts in `WH/Stock/Retazos` (Best-Fit order) before opening new 6000mm bars."""
        sorted_cuts = sorted([float(c) for c in (cuts or []) if float(c or 0.0) > 0.0], reverse=True)
        if not sorted_cuts:
            return []

        bar_len = max(100.0, float(bar_length or 6000.0))
        kerf = max(0.0, float(saw_kerf if saw_kerf is not None else 5.0))
        trim = max(0.0, float(bar_trim if bar_trim is not None else 10.0))
        company = company or self.env.company

        bins = []
        if use_existing_offcuts and product and 'innova.offcut' in self.env:
            Offcut = self.env['innova.offcut'].sudo()
            state_domain = [('state', '=', 'available')]
            if sale_order:
                state_domain = [
                    '|',
                    ('state', '=', 'available'),
                    '&',
                    ('state', '=', 'reserved'),
                    ('reserved_sale_order_id', '=', sale_order.id),
                ]
            domain = state_domain + [
                ('product_id', '=', product.id),
                ('company_id', 'in', [company.id, False]),
            ]
            if color:
                domain.append(('color_id', '=', color.id))
            else:
                domain.append(('color_id', '=', False))

            avail_offcuts = Offcut.search(domain, order='length_mm asc, id asc')
            for off in avail_offcuts:
                u_len = float(off.length_mm or 0.0) - (2.0 * trim)
                if u_len > 0.0:
                    bins.append({
                        'source_type': 'offcut',
                        'offcut_id': off.id,
                        'offcut_code': off.name,
                        'lot_name': off.lot_id.name if off.lot_id else off.name,
                        'bar_length_mm': float(off.length_mm),
                        'usable_len': u_len,
                        'cuts': [],
                    })

        for cut in sorted_cuts:
            placed = False
            for b in bins:
                used = sum(b['cuts']) + (len(b['cuts']) * kerf)
                if used + cut <= b['usable_len'] + 1e-6:
                    b['cuts'].append(cut)
                    placed = True
                    break
            if not placed:
                bins.append({
                    'source_type': 'new_bar',
                    'offcut_id': False,
                    'offcut_code': '',
                    'lot_name': '',
                    'bar_length_mm': bar_len,
                    'usable_len': max(10.0, bar_len - (2.0 * trim)),
                    'cuts': [cut],
                })

        used_bins = []
        for b in bins:
            if not b['cuts']:
                continue
            used_total = sum(b['cuts']) + (len(b['cuts']) * kerf) + (2.0 * trim)
            b['remnant_mm'] = max(0.0, round(b['bar_length_mm'] - used_total, 1))
            used_bins.append(b)
        return used_bins

    def _pack_profiles_1d(self, cuts, bar_length=6000.0, saw_kerf=5.0, bar_trim=10.0, product=None, color=None):
        """Backward-compatible override of `_pack_profiles_1d`:
        - When `product` is provided, consumes available offcuts in `WH/Stock/Retazos` first (FFD).
        - Returns `[[cut1, cut2], ...]` matching the native return contract of `innova_pro_enterprise`.
        """
        if product is not None:
            detailed = self._pack_profiles_1d_with_offcuts(
                cuts,
                product=product,
                color=color,
                company=self.company_id if self else self.env.company,
                bar_length=bar_length,
                saw_kerf=saw_kerf,
                bar_trim=bar_trim,
                use_existing_offcuts=True,
                sale_order=self if len(self) == 1 else None,
            )
            return [b['cuts'] for b in detailed]
        return super()._pack_profiles_1d(cuts, bar_length=bar_length, saw_kerf=saw_kerf, bar_trim=bar_trim)

    def _group_order_profile_cuts(self):
        self.ensure_one()
        valid_lines = self.order_line.filtered(lambda l: l.innova_scheme_id)
        grouped = {}
        for line in valid_lines:
            sc = line.innova_scheme_id
            serie = sc.serie_id
            eff_color = line._get_innova_effective_color() if hasattr(line, '_get_innova_effective_color') else (line.innova_color_id or sc.innova_color_id)
            qty_w = max(1, int(round(line.product_uom_qty or 1)))
            for sl in sc.line_ids:
                if sl.component_type != 'perfil' or not sl.product_id:
                    continue
                clen = max(float(sl.cut_width or 0.0), float(sl.cut_height or 0.0))
                if clen <= 0.0:
                    continue
                key = (sl.product_id, eff_color)
                if key not in grouped:
                    grouped[key] = {
                        'cuts': [],
                        'bar_len': float(serie.bar_length_mm if serie and serie.bar_length_mm else 6000.0),
                        'saw_kerf': float(serie.saw_kerf_mm if serie and serie.saw_kerf_mm is not None else 5.0),
                        'bar_trim': float(serie.bar_end_trim_mm if serie and serie.bar_end_trim_mm is not None else 10.0),
                    }
                grouped[key]['cuts'].extend([clen] * (qty_w * max(1, int(sl.multiplier or 1))))
        return grouped

    @api.depends(
        'order_line.innova_scheme_id',
        'order_line.product_uom_qty',
        'order_line.innova_color_id',
        'reserved_offcut_ids',
    )
    def _compute_offcut_optimization_html(self):
        for order in self:
            grouped = order._group_order_profile_cuts()
            if not grouped:
                order.offcut_optimization_html = False
                continue

            rows = []
            for (prod, col_rec), info in grouped.items():
                packed = order._pack_profiles_1d_with_offcuts(
                    info['cuts'],
                    product=prod,
                    color=col_rec,
                    company=order.company_id,
                    bar_length=info['bar_len'],
                    saw_kerf=info['saw_kerf'],
                    bar_trim=info['bar_trim'],
                    use_existing_offcuts=True,
                    sale_order=order,
                )
                c_name = col_rec.name if col_rec else 'Estándar'
                for b in packed:
                    if b['source_type'] == 'offcut':
                        badge = f'<span class="badge text-bg-primary">RETAZO EN STOCK [{b["offcut_code"]} · Lote {b["lot_name"]}]</span>'
                    else:
                        badge = f'<span class="badge text-bg-secondary">BARRA NUEVA ({int(b["bar_length_mm"])} mm)</span>'
                    cuts_str = ', '.join(f"{int(round(c))}mm" for c in b['cuts'])
                    rows.append(
                        f"<tr><td>{prod.display_name}</td><td>{c_name}</td><td>{badge}</td>"
                        f"<td>{int(round(b['bar_length_mm']))} mm</td><td>{cuts_str}</td><td>{int(round(b['remnant_mm']))} mm</td></tr>"
                    )

            if not rows:
                order.offcut_optimization_html = False
                continue

            html = (
                '<div class="p-2 border rounded bg-white" style="font-family:sans-serif; font-size:12px;">'
                '<div class="fw-bold text-primary mb-2"><i class="fa fa-recycle me-1"/> Plan FFD con Consumo Prioritario de WH/Stock/Retazos</div>'
                '<table class="table table-sm table-bordered mb-0">'
                '<thead class="table-light"><tr><th>Perfil</th><th>Color</th><th>Origen Material</th><th>Largo Disponible</th><th>Cortes Asignados</th><th>Sobrante</th></tr></thead>'
                f'<tbody>{"".join(rows)}</tbody></table></div>'
            )
            order.offcut_optimization_html = Markup(html)

    def action_reserve_available_offcuts(self):
        Offcut = self.env['innova.offcut'].sudo()
        for order in self:
            grouped = order._group_order_profile_cuts()
            for (prod, col_rec), info in grouped.items():
                packed = order._pack_profiles_1d_with_offcuts(
                    info['cuts'],
                    product=prod,
                    color=col_rec,
                    company=order.company_id,
                    bar_length=info['bar_len'],
                    saw_kerf=info['saw_kerf'],
                    bar_trim=info['bar_trim'],
                    use_existing_offcuts=True,
                    sale_order=order,
                )
                for b in packed:
                    if b.get('source_type') == 'offcut' and b.get('offcut_id'):
                        off_rec = Offcut.browse(b['offcut_id'])
                        if off_rec.exists() and off_rec.state == 'available':
                            off_rec.write({
                                'state': 'reserved',
                                'reserved_sale_order_id': order.id,
                            })
        return True

    def action_release_reserved_offcuts(self):
        for order in self:
            res_qs = order.reserved_offcut_ids.filtered(lambda o: o.state == 'reserved')
            if res_qs:
                res_qs.write({
                    'state': 'available',
                    'reserved_sale_order_id': False,
                    'reserved_production_id': False,
                })
        return True

    def action_view_reserved_offcuts(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Retazos Reservados en WH/Stock/Retazos'),
            'res_model': 'innova.offcut',
            'view_mode': 'tree,form',
            'domain': [('reserved_sale_order_id', '=', self.id)],
        }
