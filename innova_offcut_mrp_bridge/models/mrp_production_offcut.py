# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class MrpProductionOffcutBridge(models.Model):
    _inherit = 'mrp.production'

    generated_offcut_ids = fields.One2many(
        'innova.offcut',
        'origin_production_id',
        string='Retazos Generados en Corte',
        readonly=True,
    )
    reserved_offcut_ids = fields.One2many(
        'innova.offcut',
        'reserved_production_id',
        string='Retazos Reservados para Esta OP',
    )
    generated_offcut_count = fields.Integer(
        string='Retazos Generados',
        compute='_compute_offcut_counts',
    )
    reserved_offcut_count = fields.Integer(
        string='Retazos Reservados',
        compute='_compute_offcut_counts',
    )

    @api.depends('generated_offcut_ids', 'reserved_offcut_ids')
    def _compute_offcut_counts(self):
        for mo in self:
            mo.generated_offcut_count = len(mo.generated_offcut_ids)
            mo.reserved_offcut_count = len(mo.reserved_offcut_ids)

    def _collect_mo_profile_cuts_by_product(self):
        """Group required profile cut lengths (mm) by product_id for this MO."""
        self.ensure_one()
        scheme = getattr(self, 'innova_scheme_id', False)
        if not scheme:
            return {}
        qty_units = max(1, int(round(self.product_qty or 1)))
        grouped = {}
        for sl in scheme.line_ids:
            if sl.component_type != 'perfil' or not sl.product_id:
                continue
            cut_len = max(float(sl.cut_width or 0.0), float(sl.cut_height or 0.0))
            if cut_len <= 0.0:
                continue
            mult = max(1, int(sl.multiplier or 1))
            grouped.setdefault(sl.product_id, []).extend([cut_len] * (qty_units * mult))
        return grouped

    def action_reserve_available_offcuts(self):
        """Reserve matching available offcuts in `WH/Stock/Retazos` for this MO before cutting new 6000mm bars."""
        Offcut = self.env['innova.offcut'].sudo()
        SaleOrder = self.env['sale.order']
        for mo in self:
            scheme = getattr(mo, 'innova_scheme_id', False)
            if not scheme:
                raise UserError(_('Esta Orden de Fabricación no tiene un Diseño de Ingeniería (innova_scheme_id) vinculado.'))
            serie = scheme.serie_id
            bar_len = float(serie.bar_length_mm if serie and serie.bar_length_mm else 6000.0)
            saw_kerf = float(serie.saw_kerf_mm if serie and serie.saw_kerf_mm is not None else 5.0)
            bar_trim = float(serie.bar_end_trim_mm if serie and serie.bar_end_trim_mm is not None else 10.0)
            color = getattr(mo, 'innova_color_id', False) or scheme.innova_color_id

            grouped = mo._collect_mo_profile_cuts_by_product()
            for prod, cuts in grouped.items():
                # Exclude cuts already covered by currently reserved offcuts on this MO
                already_res = mo.reserved_offcut_ids.filtered(lambda o: o.product_id == prod and o.state == 'reserved')
                res_bins = [{'usable': max(0.0, o.length_mm - (2.0 * bar_trim)), 'used': 0.0, 'count': 0} for o in already_res]
                remaining_cuts = []
                for c in sorted(cuts, reverse=True):
                    placed = False
                    for rb in res_bins:
                        if rb['used'] + (rb['count'] * saw_kerf) + c <= rb['usable'] + 1e-6:
                            rb['used'] += c
                            rb['count'] += 1
                            placed = True
                            break
                    if not placed:
                        remaining_cuts.append(c)

                if not remaining_cuts:
                    continue

                packed = SaleOrder._pack_profiles_1d_with_offcuts(
                    remaining_cuts,
                    product=prod,
                    color=color,
                    company=mo.company_id,
                    bar_length=bar_len,
                    saw_kerf=saw_kerf,
                    bar_trim=bar_trim,
                )
                for binfo in packed:
                    if binfo.get('source_type') == 'offcut' and binfo.get('offcut_id'):
                        off_rec = Offcut.browse(binfo['offcut_id'])
                        if off_rec.exists() and off_rec.state == 'available':
                            off_rec.write({
                                'state': 'reserved',
                                'reserved_production_id': mo.id,
                                'reserved_sale_order_id': mo.innova_sale_order_id.id if getattr(mo, 'innova_sale_order_id', False) else False,
                            })
        return True

    def _persist_generated_offcuts_on_done(self):
        """Upon MO completion, persist usable remnants >= min_usable_scrap_mm into `WH/Stock/Retazos` (stock.lot + stock.quant + innova.offcut) and mark reserved offcuts consumed."""
        Offcut = self.env['innova.offcut'].sudo()
        SaleOrder = self.env['sale.order']

        for mo in self:
            if mo.generated_offcut_ids:
                continue
            scheme = getattr(mo, 'innova_scheme_id', False)
            if not scheme:
                continue

            serie = scheme.serie_id
            bar_len = float(serie.bar_length_mm if serie and serie.bar_length_mm else 6000.0)
            saw_kerf = float(serie.saw_kerf_mm if serie and serie.saw_kerf_mm is not None else 5.0)
            bar_trim = float(serie.bar_end_trim_mm if serie and serie.bar_end_trim_mm is not None else 10.0)
            min_scrap = float(serie.min_usable_scrap_mm if serie and serie.min_usable_scrap_mm is not None else 1000.0)
            color = getattr(mo, 'innova_color_id', False) or scheme.innova_color_id
            offcut_loc = Offcut._get_or_create_offcut_location(mo.company_id)

            # 1. Consume any offcuts reserved for this MO
            reserved_qs = mo.reserved_offcut_ids.filtered(lambda o: o.state in ('reserved', 'available'))
            if reserved_qs:
                reserved_qs._consume_physical_quant_from_offcut_location(bar_len_mm=bar_len)
                reserved_qs.write({'state': 'consumed'})

            # 2. Pack remaining cuts into new bars and persist usable remnants >= min_scrap
            grouped = mo._collect_mo_profile_cuts_by_product()
            for prod, cuts in grouped.items():
                res_for_prod = reserved_qs.filtered(lambda o: o.product_id == prod)
                res_bins = [{'usable': max(0.0, o.length_mm - (2.0 * bar_trim)), 'used': 0.0, 'count': 0} for o in res_for_prod]
                cuts_for_new_bars = []
                for c in sorted(cuts, reverse=True):
                    placed = False
                    for rb in res_bins:
                        if rb['used'] + (rb['count'] * saw_kerf) + c <= rb['usable'] + 1e-6:
                            rb['used'] += c
                            rb['count'] += 1
                            placed = True
                            break
                    if not placed:
                        cuts_for_new_bars.append(c)

                if not cuts_for_new_bars:
                    continue

                new_bars = SaleOrder._pack_profiles_1d_with_offcuts(
                    cuts_for_new_bars,
                    product=prod,
                    color=color,
                    company=mo.company_id,
                    bar_length=bar_len,
                    saw_kerf=saw_kerf,
                    bar_trim=bar_trim,
                    use_existing_offcuts=False,
                )
                for binfo in new_bars:
                    remnant_mm = float(binfo.get('remnant_mm') or 0.0)
                    if remnant_mm >= min_scrap:
                        offcut_rec = Offcut.create({
                            'product_id': prod.id,
                            'color_id': color.id if color else False,
                            'serie_id': serie.id if serie else False,
                            'length_mm': round(remnant_mm, 1),
                            'location_id': offcut_loc.id,
                            'origin_production_id': mo.id,
                            'state': 'available',
                            'company_id': mo.company_id.id,
                            'notes': _('Generado automáticamente al cerrar %s') % mo.name,
                        })
                        offcut_rec._sync_physical_quant_to_offcut_location(bar_len_mm=bar_len)

    def button_mark_done(self):
        res = super().button_mark_done()
        for mo in self:
            if mo.state == 'done':
                mo._persist_generated_offcuts_on_done()
        return res

    def action_view_generated_offcuts(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Retazos Físicos Generados (WH/Stock/Retazos)'),
            'res_model': 'innova.offcut',
            'view_mode': 'tree,form',
            'domain': [('origin_production_id', '=', self.id)],
        }
