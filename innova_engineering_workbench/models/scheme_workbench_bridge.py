# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import json
from odoo import api, fields, models, _


class ProductSchemeDesignWorkbench(models.Model):
    _inherit = 'product.scheme.design'

    workbench_state_json = fields.Text(
        string='Estado Unificado Workbench 3 Paneles (JSON)',
        compute='_compute_workbench_state_json',
    )

    @api.model
    def get_view(self, view_id=None, view_type='form', **options):
        """Route default form views dynamically by user role:
        - Commercial / standard users -> 3-Panel Unified Workbench (`view_product_scheme_workbench_form`)
        - Advanced Engineering group -> Classic Multi-Tab Sheet (`view_product_scheme_form`)
        Explicit `view_id` requests (1-click switcher buttons) are always honored.
        """
        if view_type == 'form' and not view_id:
            if self.env.user._should_use_3d_workbench_by_default():
                wb_view = self.env.ref(
                    'innova_engineering_workbench.view_product_scheme_workbench_form',
                    raise_if_not_found=False,
                )
                if wb_view:
                    view_id = wb_view.id
            else:
                classic_view = self.env.ref(
                    'innova_pro_enterprise.view_product_scheme_form',
                    raise_if_not_found=False,
                )
                if classic_view:
                    view_id = classic_view.id
        return super().get_view(view_id=view_id, view_type=view_type, **options)

    @api.depends(
        'name', 'code', 'serie_id', 'material_type', 'innova_color_id',
        'opening_type', 'opening_dir', 'has_bottom_threshold',
        'width_std', 'height_std', 'leaf_count', 'quotation_qty',
        'div_h_config', 'div_v_config',
        'quadrilateral_shape', 'trapezoid_left_height_mm', 'trapezoid_right_height_mm',
        'glazing_spec_mode', 'effective_glass_thickness_mm', 'bead_edge_style',
        'auto_glazing_beads', 'required_wedge_mm',
        'divided_light_mode', 'divided_cols', 'divided_rows',
        'auto_cascade_profiles', 'master_meeting_stile_id',
        'trim_mode', 'subframe_mode', 'use_direct_anchors',
        'mosquito_mode', 'has_roller_shutter', 'roller_slat_height_mm',
        'material_cost', 'labor_cost', 'total_cost', 'suggested_price',
        'technical_svg', 'geometry_3d_json', 'cascade_log_html',
        'is_compound_design', 'cell_ids', 'line_ids',
    )
    def _compute_workbench_state_json(self):
        Serie = self.env['product.serie'].sudo()
        Color = self.env['innova.color'].sudo()
        DvhComp = self.env['innova.dvh.composition'].sudo()
        Product = self.env['product.product'].sudo()

        series_opts = [
            {
                'id': s.id,
                'name': s.name,
                'code': s.code or '',
                'ee_mm': float(s.glazing_channel_depth_mm or 20.0),
            }
            for s in Serie.search([], order='id asc')
        ]
        colors_opts = [
            {
                'id': c.id,
                'name': c.name,
                'hex': c.hex_value or '#1e293b',
            }
            for c in Color.search([], order='id asc')
        ]
        dvh_opts = [
            {
                'id': d.id,
                'name': d.name,
                'short_label': d.short_label or d.code,
                'outer_name': d.outer_glass_id.display_name if d.outer_glass_id else '',
                'spacer_name': d.spacer_product_id.display_name if d.spacer_product_id else '',
                'inner_name': d.inner_glass_id.display_name if d.inner_glass_id else '',
                'total_mm': float(d.total_thickness_mm or 24.0),
                'weight_kg_m2': float(d.weight_kg_m2 or 30.0),
            }
            for d in DvhComp.search([('active', '=', True)], order='sequence asc, id asc')
        ]
        stile_prods = Product.search([
            '|', '|',
            ('name', 'ilike', 'Parante'),
            ('name', 'ilike', 'Batiente'),
            ('is_structural_profile', '=', True),
        ], limit=40)
        stile_opts = [{'id': p.id, 'name': p.display_name} for p in stile_prods]

        for rec in self:
            qty = max(1, int(rec.quotation_qty or 1))
            wind_status = getattr(rec, 'wind_check_status', 'ok') or 'ok'
            ix_prov = float(getattr(rec, 'provided_ix_cm4', 0.0) or (rec.serie_id.default_ix_cm4 if rec.serie_id else 0.0) or 0.0)
            ix_req = float(getattr(rec, 'required_ix_cm4', 0.0) or 0.0)
            ee_mm = float(rec.serie_id.glazing_channel_depth_mm if rec.serie_id else 20.0)

            dvh_lines = rec.line_ids.filtered(lambda l: getattr(l, 'dvh_role', 'none') in ('dvh_outer', 'dvh_spacer', 'dvh_inner'))
            selected_dvh_id = False
            if getattr(rec, 'is_compound_design', False) and getattr(rec, 'cell_ids', False):
                dvh_c = rec.cell_ids.filtered(lambda c: getattr(c, 'dvh_composition_id', False))
                if dvh_c:
                    selected_dvh_id = dvh_c[0].dvh_composition_id.id
            if not selected_dvh_id and dvh_opts:
                selected_dvh_id = dvh_opts[0]['id']

            cells_data = []
            if getattr(rec, 'is_compound_design', False) and getattr(rec, 'cell_ids', False):
                for c in rec.cell_ids.sorted(key=lambda x: (x.row_index or 1, x.col_index or 1, x.id)):
                    cells_data.append({
                        'id': c.id,
                        'row': c.row_index,
                        'col': c.col_index,
                        'cell_type': c.cell_type or 'fijo_x',
                        'width_mm': float(c.width_mm or 0.0),
                        'height_mm': float(c.height_mm or 0.0),
                        'sub_leaf_count': int(c.sub_leaf_count or 1),
                        'is_dvh': bool(getattr(c, 'is_dvh_composite', False)),
                        'glass_label': c.glass_label or '',
                    })

            state = {
                'id': rec.id or 0,
                'name': rec.name or 'Nuevo Diseño',
                'code': rec.code or '',
                'currency_symbol': rec.currency_id.symbol if rec.currency_id else 'Bs',
                'values': {
                    'serie_id': rec.serie_id.id if rec.serie_id else False,
                    'material_type': rec.material_type or 'aluminio',
                    'innova_color_id': rec.innova_color_id.id if rec.innova_color_id else False,
                    'opening_type': rec.opening_type or 'fijo',
                    'opening_dir': rec.opening_dir or 'none',
                    'has_bottom_threshold': bool(rec.has_bottom_threshold),
                    'width_std': float(rec.width_std or 1200.0),
                    'height_std': float(rec.height_std or 1200.0),
                    'leaf_count': int(rec.leaf_count or 1),
                    'quotation_qty': qty,
                    'div_h_config': rec.div_h_config or '',
                    'div_v_config': rec.div_v_config or '',
                    'quadrilateral_shape': getattr(rec, 'quadrilateral_shape', 'rectangle') or 'rectangle',
                    'trapezoid_left_height_mm': float(getattr(rec, 'trapezoid_left_height_mm', 1000.0) or 1000.0),
                    'trapezoid_right_height_mm': float(getattr(rec, 'trapezoid_right_height_mm', 1400.0) or 1400.0),
                    'glazing_spec_mode': getattr(rec, 'glazing_spec_mode', 'simple') or 'simple',
                    'effective_glass_thickness_mm': float(getattr(rec, 'effective_glass_thickness_mm', 6.0) or 6.0),
                    'bead_edge_style': getattr(rec, 'bead_edge_style', 'recto') or 'recto',
                    'auto_glazing_beads': bool(getattr(rec, 'auto_glazing_beads', False)),
                    'required_wedge_mm': float(getattr(rec, 'required_wedge_mm', 0.0) or 0.0),
                    'divided_light_mode': getattr(rec, 'divided_light_mode', 'none') or 'none',
                    'divided_cols': int(getattr(rec, 'divided_cols', 2) or 2),
                    'divided_rows': int(getattr(rec, 'divided_rows', 3) or 3),
                    'dvh_composition_id': selected_dvh_id,
                    'auto_cascade_profiles': bool(getattr(rec, 'auto_cascade_profiles', True)),
                    'master_meeting_stile_id': rec.master_meeting_stile_id.id if getattr(rec, 'master_meeting_stile_id', False) else False,
                    'trim_mode': getattr(rec, 'trim_mode', 'none') or 'none',
                    'subframe_mode': getattr(rec, 'subframe_mode', 'none') or 'none',
                    'use_direct_anchors': bool(getattr(rec, 'use_direct_anchors', False)),
                    'mosquito_mode': getattr(rec, 'mosquito_mode', 'none') or 'none',
                    'has_roller_shutter': bool(getattr(rec, 'has_roller_shutter', False)),
                    'roller_slat_height_mm': float(getattr(rec, 'roller_slat_height_mm', 45.0) or 45.0),
                    'aerator_mode': getattr(rec, 'aerator_mode', 'none') or 'none',
                    'panic_hardware_mode': getattr(rec, 'panic_hardware_mode', 'none') or 'none',
                },
                'kpis': {
                    'material_cost': round(float(rec.material_cost or 0.0), 2),
                    'labor_cost': round(float(rec.labor_cost or 0.0), 2),
                    'total_cost': round(float(rec.total_cost or 0.0), 2),
                    'suggested_price': round(float(rec.suggested_price or 0.0), 2),
                    'total_lot_price': round(float(rec.suggested_price or 0.0) * qty, 2),
                    'wind_status': wind_status,
                    'ix_provided': round(ix_prov, 2),
                    'ix_required': round(ix_req, 2),
                    'channel_ee_mm': round(ee_mm, 1),
                    'profile_lines_count': len(rec.line_ids.filtered(lambda l: l.component_type == 'perfil')),
                    'glass_lines_count': len(rec.line_ids.filtered(lambda l: l.component_type == 'vidrio')),
                    'hardware_lines_count': len(rec.line_ids.filtered(lambda l: l.component_type == 'herraje')),
                    'dvh_exploded_count': len(dvh_lines),
                    'guillotine_sash_weight_kg': round(float(getattr(rec, 'guillotine_sash_weight_kg', 0.0) or 0.0), 2),
                    'spiral_balance_color_code': getattr(rec, 'spiral_balance_color_code', 'none') or 'none',
                    'spiral_balance_qty': int(getattr(rec, 'spiral_balance_qty', 0) or 0),
                    'facade_slab_count': int(getattr(rec, 'facade_slab_count', 0) or 0),
                    'has_niche_pack': 'aerator_mode' in rec._fields,
                },
                'options': {
                    'series': series_opts,
                    'colors': colors_opts,
                    'dvh_compositions': dvh_opts,
                    'meeting_stiles': stile_opts,
                },
                'is_compound': bool(getattr(rec, 'is_compound_design', False)),
                'cells': cells_data,
                'technical_svg': str(rec.technical_svg or ''),
                'geometry_3d_json': rec.geometry_3d_json or '{}',
                'cascade_log_html': str(getattr(rec, 'cascade_log_html', '') or ''),
            }
            rec.workbench_state_json = json.dumps(state)

    def _prepare_workbench_clean_vals(self, vals_dict):
        vals = dict(vals_dict or {})
        dvh_comp_id = vals.pop('dvh_composition_id', None)

        allowed_fields = {
            'name', 'serie_id', 'material_type', 'innova_color_id',
            'opening_type', 'opening_dir', 'has_bottom_threshold',
            'width_std', 'height_std', 'leaf_count', 'quotation_qty',
            'div_h_config', 'div_v_config',
            'quadrilateral_shape', 'trapezoid_left_height_mm', 'trapezoid_right_height_mm',
            'glazing_spec_mode', 'effective_glass_thickness_mm', 'bead_edge_style',
            'auto_glazing_beads', 'divided_light_mode', 'divided_cols', 'divided_rows',
            'auto_cascade_profiles', 'master_meeting_stile_id',
            'trim_mode', 'subframe_mode', 'use_direct_anchors',
            'mosquito_mode', 'has_roller_shutter', 'roller_slat_height_mm',
            'aerator_mode', 'panic_hardware_mode',
        }
        clean_vals = {k: v for k, v in vals.items() if k in allowed_fields and k in self._fields}

        if clean_vals.get('subframe_mode') and clean_vals['subframe_mode'] != 'none':
            clean_vals['use_direct_anchors'] = False
        elif clean_vals.get('use_direct_anchors'):
            clean_vals['subframe_mode'] = 'none'

        base_thick = float(self.effective_glass_thickness_mm or 0.0) if self else 6.0
        if clean_vals.get('glazing_spec_mode') == 'dvh':
            if float(clean_vals.get('effective_glass_thickness_mm', base_thick)) <= 8.0:
                clean_vals['effective_glass_thickness_mm'] = 24.0
            clean_vals['auto_glazing_beads'] = True
        elif clean_vals.get('glazing_spec_mode') == 'simple':
            if float(clean_vals.get('effective_glass_thickness_mm', base_thick)) > 8.0:
                clean_vals['effective_glass_thickness_mm'] = 6.0

        return clean_vals, dvh_comp_id

    @api.model
    def action_workbench_create_draft_and_recalc(self, vals_dict=None):
        """Instant draft auto-save when a user modifies any control on a brand-new unsaved record in the 3-Panel Workbench."""
        clean_vals, dvh_comp_id = self._prepare_workbench_clean_vals(vals_dict)
        if not clean_vals.get('name'):
            clean_vals['name'] = _('Diseño Rápido Workbench 540')
        new_rec = self.create(clean_vals)
        return new_rec.action_workbench_patch_and_recalc({'dvh_composition_id': dvh_comp_id} if dvh_comp_id else {})

    def action_workbench_patch_and_recalc(self, vals_dict=None):
        """Apply field updates from the 3-panel OWL Workbench, run cascade/complements/DVH, and recalculate in one RPC call."""
        self.ensure_one()
        clean_vals, dvh_comp_id = self._prepare_workbench_clean_vals(vals_dict)

        if clean_vals:
            self.write(clean_vals)

        if dvh_comp_id and 'innova.dvh.composition' in self.env:
            comp = self.env['innova.dvh.composition'].sudo().browse(int(dvh_comp_id))
            if comp.exists():
                self.write({
                    'glazing_spec_mode': 'dvh',
                    'effective_glass_thickness_mm': comp.total_thickness_mm,
                    'auto_glazing_beads': True,
                })
                if getattr(self, 'is_compound_design', False) and getattr(self, 'cell_ids', False):
                    for c in self.cell_ids:
                        c.write({
                            'is_dvh_composite': True,
                            'dvh_composition_id': comp.id,
                            'dvh_outer_glass_id': comp.outer_glass_id.id,
                            'dvh_outer_thickness_mm': comp.outer_thickness_mm,
                            'dvh_spacer_product_id': comp.spacer_product_id.id,
                            'dvh_air_gap_mm': comp.air_gap_mm,
                            'dvh_inner_glass_id': comp.inner_glass_id.id,
                            'dvh_inner_thickness_mm': comp.inner_thickness_mm,
                            'glass_label': comp.short_label,
                        })
                else:
                    old_glass = self.line_ids.filtered(lambda l: l.component_type == 'vidrio')
                    if old_glass:
                        old_glass.unlink()
                    self.write({
                        'line_ids': [(0, 0, {
                            'product_id': comp.outer_glass_id.id,
                            'component_type': 'vidrio',
                            'formula': '(W - 50) * (H - 50)',
                            'multiplier': max(1, int(self.leaf_count or 1)),
                            'is_dvh_composite': True,
                            'dvh_composition_id': comp.id,
                            'dvh_outer_glass_id': comp.outer_glass_id.id,
                            'dvh_spacer_product_id': comp.spacer_product_id.id,
                            'dvh_inner_glass_id': comp.inner_glass_id.id,
                        })],
                    })

        self.action_recalculate()
        return json.loads(self.workbench_state_json)

    def action_workbench_update_cell(self, cell_id, cell_vals):
        self.ensure_one()
        cell = self.env['innova.scheme.cell'].browse(int(cell_id))
        if cell.exists() and cell.scheme_design_id == self:
            allowed = {'cell_type', 'width_mm', 'height_mm', 'sub_leaf_count', 'is_dvh_composite'}
            clean = {k: v for k, v in (cell_vals or {}).items() if k in allowed}
            if clean:
                cell.write(clean)
            self.action_recalculate()
        return json.loads(self.workbench_state_json)


    def action_workbench_run_ai_prompt(self, prompt_text):
        """Puente RPC directo desde el widget OWL hacia el Copiloto IA Paramétrico y Multicelda."""
        self.ensure_one()
        if prompt_text:
            self.wb_ai_prompt = prompt_text.strip()
        if hasattr(self, 'action_workbench_ai_assist'):
            self.action_workbench_ai_assist()
        self._compute_workbench_state_json()
        return json.loads(self.workbench_state_json or '{}')

    def action_open_engineering_workbench(self):
        self.ensure_one()
        wb_view = self.env.ref('innova_engineering_workbench.view_product_scheme_workbench_form')
        return {
            'type': 'ir.actions.act_window',
            'name': _('Workbench de Ingeniería 540 — %s') % (self.name or ''),
            'res_model': 'product.scheme.design',
            'res_id': self.id,
            'view_mode': 'form',
            'view_id': wb_view.id,
            'views': [(wb_view.id, 'form')],
            'target': 'current',
        }

    def action_open_classic_scheme_form(self):
        self.ensure_one()
        classic_view = self.env.ref('innova_pro_enterprise.view_product_scheme_form')
        return {
            'type': 'ir.actions.act_window',
            'name': _('Formulario Técnico Detallado — %s') % (self.name or ''),
            'res_model': 'product.scheme.design',
            'res_id': self.id,
            'view_mode': 'form',
            'view_id': classic_view.id,
            'views': [(classic_view.id, 'form')],
            'target': 'current',
        }
