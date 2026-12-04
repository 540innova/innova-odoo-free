# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from markupsafe import Markup
from odoo import api, fields, models, _


class InnovaSchemeCellDvhInherit(models.Model):
    _inherit = 'innova.scheme.cell'

    is_dvh_composite = fields.Boolean(
        string='Termopanel DVH (3 Capas)',
        default=False,
    )
    dvh_composition_id = fields.Many2one(
        'innova.dvh.composition',
        string='Composición DVH',
    )
    dvh_outer_glass_id = fields.Many2one(
        'product.product',
        string='Cristal Exterior',
    )
    dvh_outer_thickness_mm = fields.Float(
        string='Esp. Ext. (mm)',
        default=6.0,
        digits=(6, 1),
    )
    dvh_spacer_product_id = fields.Many2one(
        'product.product',
        string='Separador + Desecante + Sellado',
    )
    dvh_air_gap_mm = fields.Float(
        string='Cámara (mm)',
        default=12.0,
        digits=(6, 1),
    )
    dvh_inner_glass_id = fields.Many2one(
        'product.product',
        string='Cristal Interior',
    )
    dvh_inner_thickness_mm = fields.Float(
        string='Esp. Int. (mm)',
        default=6.0,
        digits=(6, 1),
    )
    dvh_total_thickness_mm = fields.Float(
        string='Espesor Total DVH (mm)',
        compute='_compute_dvh_cell_metrics',
        store=True,
        digits=(6, 1),
    )
    dvh_perimeter_m = fields.Float(
        string='Separador / Sellado (m)',
        compute='_compute_dvh_cell_metrics',
        store=True,
        digits=(10, 2),
    )

    @api.onchange('dvh_composition_id')
    def _onchange_dvh_composition_id(self):
        if self.dvh_composition_id:
            comp = self.dvh_composition_id
            self.is_dvh_composite = True
            self.dvh_outer_glass_id = comp.outer_glass_id.id
            self.dvh_outer_thickness_mm = comp.outer_thickness_mm
            self.dvh_spacer_product_id = comp.spacer_product_id.id
            self.dvh_air_gap_mm = comp.air_gap_mm
            self.dvh_inner_glass_id = comp.inner_glass_id.id
            self.dvh_inner_thickness_mm = comp.inner_thickness_mm
            self.glass_product_id = comp.outer_glass_id.id
            self.glass_label = comp.short_label

    @api.onchange('is_dvh_composite', 'dvh_outer_thickness_mm', 'dvh_air_gap_mm', 'dvh_inner_thickness_mm')
    def _onchange_is_dvh_composite(self):
        if self.is_dvh_composite:
            if not self.dvh_composition_id and not self.dvh_outer_glass_id:
                self.env['innova.dvh.composition'].sudo()._ensure_default_dvh_compositions()
                def_comp = self.env['innova.dvh.composition'].sudo().search([], limit=1)
                if def_comp:
                    self.dvh_composition_id = def_comp.id
                    self._onchange_dvh_composition_id()
                    return
            t1 = int(round(self.dvh_outer_thickness_mm or 6.0))
            tg = int(round(self.dvh_air_gap_mm or 12.0))
            t2 = int(round(self.dvh_inner_thickness_mm or 6.0))
            self.glass_label = f"DVH {t1}+{tg}+{t2}"

    @api.depends(
        'is_dvh_composite',
        'dvh_outer_thickness_mm', 'dvh_air_gap_mm', 'dvh_inner_thickness_mm',
        'glass_cut_width_mm', 'glass_cut_height_mm', 'glass_panes_count',
    )
    def _compute_dvh_cell_metrics(self):
        for rec in self:
            if not rec.is_dvh_composite:
                rec.dvh_total_thickness_mm = 0.0
                rec.dvh_perimeter_m = 0.0
                continue
            rec.dvh_total_thickness_mm = round(
                float(rec.dvh_outer_thickness_mm or 0.0)
                + float(rec.dvh_air_gap_mm or 0.0)
                + float(rec.dvh_inner_thickness_mm or 0.0),
                1,
            )
            cw = float(rec.glass_cut_width_mm or 0.0)
            ch = float(rec.glass_cut_height_mm or 0.0)
            panes = max(1, int(rec.glass_panes_count or 1))
            rec.dvh_perimeter_m = round(((2.0 * (cw + ch)) / 1000.0) * panes, 2)


class ProductSchemeLineDvhInherit(models.Model):
    _inherit = 'product.scheme.line'

    is_dvh_composite = fields.Boolean(
        string='Es Línea Termopanel DVH',
        default=False,
    )
    dvh_composition_id = fields.Many2one(
        'innova.dvh.composition',
        string='Composición DVH',
    )
    dvh_outer_glass_id = fields.Many2one(
        'product.product',
        string='Cristal Exterior DVH',
    )
    dvh_spacer_product_id = fields.Many2one(
        'product.product',
        string='Separador + Desecante + Sellado DVH',
    )
    dvh_inner_glass_id = fields.Many2one(
        'product.product',
        string='Cristal Interior DVH',
    )
    dvh_role = fields.Selection([
        ('none', 'Estándar'),
        ('dvh_outer', 'DVH — Cristal Exterior (m²)'),
        ('dvh_spacer', 'DVH — Separador + Desecante + Sellado (m)'),
        ('dvh_inner', 'DVH — Cristal Interior (m²)'),
    ], string='Capa DVH', default='none', required=True)
    dvh_group_key = fields.Char(string='Grupo Paño DVH', index=True)

    @api.onchange('dvh_composition_id')
    def _onchange_line_dvh_composition_id(self):
        if self.dvh_composition_id:
            comp = self.dvh_composition_id
            self.is_dvh_composite = True
            self.dvh_outer_glass_id = comp.outer_glass_id.id
            self.dvh_spacer_product_id = comp.spacer_product_id.id
            self.dvh_inner_glass_id = comp.inner_glass_id.id
            self.product_id = comp.outer_glass_id.id
            self.glass_thickness_mm = comp.outer_thickness_mm

    @api.depends(
        'formula', 'multiplier', 'discount', 'joint_type', 'component_type',
        'dvh_role', 'cut_width', 'cut_height',
        'scheme_id.width_std', 'scheme_id.height_std', 'scheme_id.serie_id',
        'scheme_id.quotation_qty', 'scheme_id.has_bottom_threshold',
    )
    def _compute_calculated_value(self):
        super()._compute_calculated_value()
        for line in self:
            if line.dvh_role == 'dvh_spacer':
                qty = line.scheme_id.quotation_qty if (line.scheme_id and line.scheme_id.quotation_qty > 0) else 1
                real_mult = max(1, int(line.multiplier or 1)) * qty
                cw = float(line.cut_width or 0.0)
                ch = float(line.cut_height or 0.0)
                if cw > 0.0 and ch > 0.0:
                    line.calculated_value = round(((2.0 * (cw + ch)) / 1000.0) * real_mult, 3)


class ProductSchemeDesignDvhBridge(models.Model):
    _inherit = 'product.scheme.design'

    dvh_summary_html = fields.Html(
        string='Desglose de Termopaneles DVH (3 Capas MRP)',
        compute='_compute_dvh_summary_html',
        sanitize=False,
    )

    @api.depends(
        'line_ids', 'line_ids.dvh_role', 'line_ids.product_id',
        'line_ids.cut_width', 'line_ids.cut_height', 'line_ids.multiplier',
        'line_ids.calculated_value', 'line_ids.subtotal_cost',
    )
    def _compute_dvh_summary_html(self):
        for rec in self:
            dvh_lines = rec.line_ids.filtered(lambda l: l.dvh_role in ('dvh_outer', 'dvh_spacer', 'dvh_inner'))
            if not dvh_lines:
                rec.dvh_summary_html = False
                continue

            role_labels = {
                'dvh_outer': '<span class="badge text-bg-primary">1. Cristal Exterior (m²)</span>',
                'dvh_spacer': '<span class="badge text-bg-warning">2. Separador + Desecante + Sellado (m)</span>',
                'dvh_inner': '<span class="badge text-bg-info">3. Cristal Interior (m²)</span>',
            }
            rows = []
            for ln in dvh_lines:
                dim_str = (
                    f"Perímetro 2×({int(round(ln.cut_width))} + {int(round(ln.cut_height))}) mm"
                    if ln.dvh_role == 'dvh_spacer'
                    else f"{int(round(ln.cut_width))} × {int(round(ln.cut_height))} mm"
                )
                uom_str = 'm' if ln.dvh_role == 'dvh_spacer' else 'm²'
                rows.append(
                    f"<tr><td>{role_labels.get(ln.dvh_role, '')}</td>"
                    f"<td><b>{ln.product_id.display_name}</b></td>"
                    f"<td>{dim_str}</td>"
                    f"<td class='text-center'>{ln.multiplier}</td>"
                    f"<td class='text-end'><b>{ln.calculated_value:.3f} {uom_str}</b></td>"
                    f"<td class='text-end'>{ln.subtotal_cost:.2f}</td></tr>"
                )

            html = (
                '<div class="p-2 border rounded bg-white" style="font-family:sans-serif; font-size:12px;">'
                '<div class="fw-bold text-primary mb-2"><i class="fa fa-clone me-1"/> Explosión DVH en 3 Componentes Independientes para MRP / BoM</div>'
                '<table class="table table-sm table-bordered mb-0">'
                '<thead class="table-light"><tr><th>Capa DVH</th><th>Insumo MRP</th><th>Cota Corte</th><th>Cant.</th><th class="text-end">Consumo Neto</th><th class="text-end">Costo</th></tr></thead>'
                f'<tbody>{"".join(rows)}</tbody></table></div>'
            )
            rec.dvh_summary_html = Markup(html)

    def _get_or_create_dvh_piece(self, piece_name):
        Piece = self.env['innova.piece'].sudo()
        p = Piece.search([('name', '=ilike', piece_name)], limit=1)
        if not p:
            p = Piece.create({'name': piece_name})
        return p

    def _expand_dvh_lines_to_three_components(self):
        """Explode any DVH cell (`innova.scheme.cell.is_dvh_composite`) or DVH scheme line into 3 independent MRP recipe lines:
        1. Outer Glass (`dvh_outer`, m²)
        2. Spacer + Desiccant + Sealant (`dvh_spacer`, linear meters = 2*(W+H)/1000)
        3. Inner Glass (`dvh_inner`, m²)
        """
        SchemeLine = self.env['product.scheme.line']
        self.env['innova.dvh.composition'].sudo()._ensure_default_dvh_compositions()
        def_comp = self.env['innova.dvh.composition'].sudo().search([], limit=1)

        p_outer = self._get_or_create_dvh_piece('DVH — Cristal Exterior')
        p_spacer = self._get_or_create_dvh_piece('DVH — Separador + Desecante + Sellado')
        p_inner = self._get_or_create_dvh_piece('DVH — Cristal Interior')

        for rec in self:
            # Case A: Compound design with DVH cells in cell_ids
            if getattr(rec, 'is_compound_design', False) and getattr(rec, 'cell_ids', False):
                dvh_cells = rec.cell_ids.filtered(lambda c: c.is_dvh_composite and not (c.cell_type_id and c.cell_type_id.is_blind_panel))
                if dvh_cells:
                    # Remove previously exploded DVH lines to rebuild cleanly
                    old_dvh = rec.line_ids.filtered(lambda l: l.dvh_role in ('dvh_outer', 'dvh_spacer', 'dvh_inner') or l.is_dvh_composite)
                    if old_dvh:
                        old_dvh.unlink()

                    # If all glass cells in this compound design are DVH, remove generic single-pane glass line
                    non_dvh_cells = rec.cell_ids.filtered(lambda c: not c.is_dvh_composite and not (c.cell_type_id and c.cell_type_id.is_blind_panel))
                    if not non_dvh_cells:
                        generic_glass = rec.line_ids.filtered(lambda l: l.component_type == 'vidrio' and l.dvh_role == 'none')
                        if generic_glass:
                            generic_glass.unlink()

                    new_cmds = []
                    for c in dvh_cells:
                        outer_prod = c.dvh_outer_glass_id or (def_comp.outer_glass_id if def_comp else False)
                        spacer_prod = c.dvh_spacer_product_id or (def_comp.spacer_product_id if def_comp else False)
                        inner_prod = c.dvh_inner_glass_id or (def_comp.inner_glass_id if def_comp else False)
                        if not (outer_prod and spacer_prod and inner_prod):
                            continue

                        cw = float(c.glass_cut_width_mm or max(100.0, (c.width_mm or 800.0) - 45.0))
                        ch = float(c.glass_cut_height_mm or max(100.0, (c.height_mm or 900.0) - 45.0))
                        panes = max(1, int(c.glass_panes_count or 1))
                        gkey = f"CELL-{c.row_index}-{c.col_index}"
                        tag_lbl = f"F{c.row_index}-C{c.col_index}"
                        f_glass = f"{cw:.1f} * {ch:.1f}"

                        # 1. Outer Glass (m²)
                        new_cmds.append((0, 0, {
                            'product_id': outer_prod.id,
                            'component_type': 'vidrio',
                            'piece_id': p_outer.id,
                            'tag': tag_lbl,
                            'formula': f_glass,
                            'multiplier': panes,
                            'cut_width': cw,
                            'cut_height': ch,
                            'glass_thickness_mm': float(c.dvh_outer_thickness_mm or 6.0),
                            'dvh_role': 'dvh_outer',
                            'dvh_group_key': gkey,
                            'cost_price': outer_prod.standard_price or 0.0,
                        }))
                        # 2. Spacer + Desiccant + Sealant (m)
                        new_cmds.append((0, 0, {
                            'product_id': spacer_prod.id,
                            'component_type': 'otro',
                            'piece_id': p_spacer.id,
                            'tag': tag_lbl,
                            'formula': f"2 * ({cw:.1f} + {ch:.1f}) / 1000",
                            'multiplier': panes,
                            'cut_width': cw,
                            'cut_height': ch,
                            'dvh_role': 'dvh_spacer',
                            'dvh_group_key': gkey,
                            'cost_price': spacer_prod.standard_price or 0.0,
                        }))
                        # 3. Inner Glass (m²)
                        new_cmds.append((0, 0, {
                            'product_id': inner_prod.id,
                            'component_type': 'vidrio',
                            'piece_id': p_inner.id,
                            'tag': tag_lbl,
                            'formula': f_glass,
                            'multiplier': panes,
                            'cut_width': cw,
                            'cut_height': ch,
                            'glass_thickness_mm': float(c.dvh_inner_thickness_mm or 6.0),
                            'dvh_role': 'dvh_inner',
                            'dvh_group_key': gkey,
                            'cost_price': inner_prod.standard_price or 0.0,
                        }))
                    if new_cmds:
                        rec.write({'line_ids': new_cmds})

            # Case B: Direct DVH lines in product.scheme.line (is_dvh_composite=True and dvh_role='none')
            direct_dvh_lines = rec.line_ids.filtered(lambda l: l.is_dvh_composite and l.dvh_role == 'none')
            for dline in direct_dvh_lines:
                outer_prod = dline.dvh_outer_glass_id or (dline.dvh_composition_id.outer_glass_id if dline.dvh_composition_id else (def_comp.outer_glass_id if def_comp else False))
                spacer_prod = dline.dvh_spacer_product_id or (dline.dvh_composition_id.spacer_product_id if dline.dvh_composition_id else (def_comp.spacer_product_id if def_comp else False))
                inner_prod = dline.dvh_inner_glass_id or (dline.dvh_composition_id.inner_glass_id if dline.dvh_composition_id else (def_comp.inner_glass_id if def_comp else False))
                if not (outer_prod and spacer_prod and inner_prod):
                    continue

                dline._compute_calculated_value()
                cw = float(dline.cut_width or 0.0)
                ch = float(dline.cut_height or 0.0)
                mult = max(1, int(dline.multiplier or 1))
                form_str = dline.formula or f"{cw:.1f} * {ch:.1f}"
                gkey = f"LINE-{dline.id}"
                t_out = dline.dvh_composition_id.outer_thickness_mm if dline.dvh_composition_id else 6.0
                t_in = dline.dvh_composition_id.inner_thickness_mm if dline.dvh_composition_id else 6.0

                SchemeLine.create([
                    {
                        'scheme_id': rec.id,
                        'product_id': outer_prod.id,
                        'component_type': 'vidrio',
                        'piece_id': p_outer.id,
                        'tag': dline.tag or 'DVH',
                        'formula': form_str,
                        'multiplier': mult,
                        'discount': dline.discount,
                        'cut_width': cw,
                        'cut_height': ch,
                        'glass_thickness_mm': t_out,
                        'dvh_role': 'dvh_outer',
                        'dvh_group_key': gkey,
                        'cost_price': outer_prod.standard_price or 0.0,
                    },
                    {
                        'scheme_id': rec.id,
                        'product_id': spacer_prod.id,
                        'component_type': 'otro',
                        'piece_id': p_spacer.id,
                        'tag': dline.tag or 'DVH',
                        'formula': f"2 * ({cw:.1f} + {ch:.1f}) / 1000",
                        'multiplier': mult,
                        'cut_width': cw,
                        'cut_height': ch,
                        'dvh_role': 'dvh_spacer',
                        'dvh_group_key': gkey,
                        'cost_price': spacer_prod.standard_price or 0.0,
                    },
                    {
                        'scheme_id': rec.id,
                        'product_id': inner_prod.id,
                        'component_type': 'vidrio',
                        'piece_id': p_inner.id,
                        'tag': dline.tag or 'DVH',
                        'formula': form_str,
                        'multiplier': mult,
                        'discount': dline.discount,
                        'cut_width': cw,
                        'cut_height': ch,
                        'glass_thickness_mm': t_in,
                        'dvh_role': 'dvh_inner',
                        'dvh_group_key': gkey,
                        'cost_price': inner_prod.standard_price or 0.0,
                    },
                ])
                dline.unlink()

    def action_explode_dvh_components(self):
        self._expand_dvh_lines_to_three_components()
        self.action_recalculate()
        return True

    def action_recalculate(self):
        self._expand_dvh_lines_to_three_components()
        return super().action_recalculate()

    def _sync_compound_scheme_proper_recipe(self, force_rename=False):
        res = super()._sync_compound_scheme_proper_recipe(force_rename=force_rename)
        self._expand_dvh_lines_to_three_components()
        return res
