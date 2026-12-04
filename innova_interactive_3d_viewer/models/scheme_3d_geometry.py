# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import json
from odoo import api, fields, models, _


class ProductSchemeDesignInteractive3D(models.Model):
    _inherit = 'product.scheme.design'

    geometry_3d_json = fields.Text(
        string='Geometría Paramétrica 3D (JSON)',
        compute='_compute_geometry_3d_json',
    )
    snapshot_3d_png = fields.Binary(
        string='Captura Render 3D (PNG)',
        attachment=True,
        copy=False,
    )
    snapshot_3d_filename = fields.Char(
        string='Nombre Captura 3D',
        compute='_compute_snapshot_3d_filename',
    )

    @api.depends('code', 'name')
    def _compute_snapshot_3d_filename(self):
        for rec in self:
            tok = (rec.code or f"DSN-{rec.id or 'NEW'}").replace(' ', '_')
            rec.snapshot_3d_filename = f"{tok}_3D.png"

    @api.depends(
        'name', 'code', 'width_std', 'height_std', 'leaf_count',
        'opening_type', 'opening_dir', 'has_bottom_threshold',
        'material_type', 'innova_color_id', 'innova_color_id.hex_value',
        'serie_id', 'serie_id.frame_thickness', 'serie_id.profile_depth',
        'serie_id.overlap_mm', 'serie_id.color_hex',
        'is_compound_design', 'cell_ids', 'cell_ids.row_index', 'cell_ids.col_index',
        'cell_ids.width_mm', 'cell_ids.height_mm', 'cell_ids.cell_type',
        'cell_ids.sub_leaf_count', 'cell_ids.is_dvh_composite',
        'cell_ids.dvh_outer_thickness_mm', 'cell_ids.dvh_air_gap_mm', 'cell_ids.dvh_inner_thickness_mm',
        'trim_mode', 'subframe_mode', 'auto_glazing_beads', 'effective_glass_thickness_mm',
        'quadrilateral_shape', 'trapezoid_left_height_mm', 'trapezoid_right_height_mm',
    )
    def _compute_geometry_3d_json(self):
        for rec in self:
            W = max(250.0, float(rec.width_std or 1200.0))
            H = max(250.0, float(rec.height_std or 1200.0))
            serie = rec.serie_id
            frame_t = max(25.0, float(serie.frame_thickness if serie and serie.frame_thickness else 45.0))
            prof_depth = max(40.0, float(serie.profile_depth if serie and serie.profile_depth else 75.0))
            overlap = float(serie.overlap_mm if serie and serie.overlap_mm else 25.0)
            color_hex = (
                (rec.innova_color_id.hex_value if rec.innova_color_id else '')
                or (serie.color_hex if serie and serie.color_hex else '#1e293b')
            )
            mat_type = rec.material_type or 'aluminio'
            has_thresh = bool(rec.has_bottom_threshold)
            leaves = max(1, int(rec.leaf_count or 1))
            otype = rec.opening_type or 'fijo'
            odir = rec.opening_dir or 'none'

            # Build cells list (either explicit compound cells or single/multi-leaf opening)
            cells_payload = []
            if getattr(rec, 'is_compound_design', False) and getattr(rec, 'cell_ids', False):
                rows_map = {}
                for c in rec.cell_ids:
                    rows_map.setdefault(int(c.row_index or 1), []).append(c)

                y_cursor = H
                for r_idx in sorted(rows_map.keys()):
                    r_cells = sorted(rows_map[r_idx], key=lambda x: x.col_index or 1)
                    row_h = max(150.0, float(r_cells[0].height_mm or (H / max(1, len(rows_map)))))
                    y_cursor -= row_h
                    x_cursor = 0.0
                    for c in r_cells:
                        cw = max(150.0, float(c.width_mm or (W / max(1, len(r_cells)))))
                        ctype = c.cell_type or 'fijo_x'
                        sub_leaves = max(1, int(c.sub_leaf_count or 1))
                        c_otype = 'fijo'
                        c_odir = 'none'
                        if 'corrediza' in ctype:
                            c_otype = 'corrediza'
                            c_odir = 'slide_all' if sub_leaves >= 2 else 'slide_right'
                        elif 'casement_left' in ctype or 'tilt_turn_left' in ctype:
                            c_otype = 'batiente'
                            c_odir = 'left'
                        elif 'casement_right' in ctype or 'tilt_turn_right' in ctype:
                            c_otype = 'batiente'
                            c_odir = 'right'
                        elif 'proyectante' in ctype or 'banderola' in ctype:
                            c_otype = 'proyectante'
                            c_odir = 'top'
                        elif 'blind' in ctype:
                            c_otype = 'blind'

                        is_dvh = bool(getattr(c, 'is_dvh_composite', False))
                        cells_payload.append({
                            'x': round(x_cursor, 1),
                            'y': round(max(0.0, y_cursor), 1),
                            'w': round(cw, 1),
                            'h': round(row_h, 1),
                            'opening_type': c_otype,
                            'opening_dir': c_odir,
                            'leaf_count': sub_leaves,
                            'is_dvh': is_dvh,
                            'glass_out_mm': float(getattr(c, 'dvh_outer_thickness_mm', 6.0) or 6.0),
                            'glass_gap_mm': float(getattr(c, 'dvh_air_gap_mm', 12.0) or 12.0) if is_dvh else 0.0,
                            'glass_in_mm': float(getattr(c, 'dvh_inner_thickness_mm', 6.0) or 6.0) if is_dvh else 0.0,
                        })
                        x_cursor += cw
            else:
                has_dvh_lines = bool(rec.line_ids.filtered(lambda l: getattr(l, 'dvh_role', 'none') in ('dvh_outer', 'dvh_spacer', 'dvh_inner')))
                g_thick = float(getattr(rec, 'effective_glass_thickness_mm', 6.0) or 6.0)
                cells_payload.append({
                    'x': 0.0,
                    'y': 0.0,
                    'w': W,
                    'h': H,
                    'opening_type': otype,
                    'opening_dir': odir,
                    'leaf_count': leaves,
                    'is_dvh': has_dvh_lines,
                    'glass_out_mm': 6.0 if has_dvh_lines else g_thick,
                    'glass_gap_mm': 12.0 if has_dvh_lines else 0.0,
                    'glass_in_mm': 6.0 if has_dvh_lines else 0.0,
                })

            payload = {
                'name': rec.name or 'Esquema 540 Innova',
                'code': rec.code or '',
                'width_mm': W,
                'height_mm': H,
                'frame_thickness_mm': frame_t,
                'profile_depth_mm': prof_depth,
                'overlap_mm': overlap,
                'material_type': mat_type,
                'color_hex': color_hex,
                'has_bottom_threshold': has_thresh,
                'has_trim': (getattr(rec, 'trim_mode', 'none') or 'none') != 'none',
                'has_subframe': (getattr(rec, 'subframe_mode', 'none') or 'none') != 'none',
                'has_glazing_beads': bool(getattr(rec, 'auto_glazing_beads', False)),
                'quadrilateral_shape': getattr(rec, 'quadrilateral_shape', 'rectangle') or 'rectangle',
                'trap_h1_mm': float(getattr(rec, 'trapezoid_left_height_mm', H) or H),
                'trap_h2_mm': float(getattr(rec, 'trapezoid_right_height_mm', H) or H),
                'cells': cells_payload,
            }
            rec.geometry_3d_json = json.dumps(payload)

    def action_save_3d_snapshot(self, base64_png=''):
        self.ensure_one()
        if base64_png:
            clean_b64 = base64_png.split(',', 1)[-1]
            self.write({'snapshot_3d_png': clean_b64})
        return True


class SaleOrderLine3DViewerInherit(models.Model):
    _inherit = 'sale.order.line'

    def action_open_line_3d_viewer(self):
        self.ensure_one()
        if not self.innova_scheme_id:
            return False
        return {
            'type': 'ir.actions.act_window',
            'name': _('Visor CAD 3D Interactivo — %s') % (self.innova_scheme_id.name or ''),
            'res_model': 'product.scheme.design',
            'res_id': self.innova_scheme_id.id,
            'view_mode': 'form',
            'view_id': self.env.ref('innova_interactive_3d_viewer.view_product_scheme_3d_modal_form').id,
            'target': 'new',
        }
