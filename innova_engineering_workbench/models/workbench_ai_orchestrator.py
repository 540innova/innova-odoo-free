# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import json
import re
from markupsafe import Markup
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ProductSchemeWorkbenchOrchestrator(models.Model):
    _inherit = 'product.scheme.design'

    wb_ai_prompt = fields.Char(
        string='Instrucción IA Paramétrica',
        help='Ej: Ventana corrediza Línea 25 de 2400x1800 con banderola superior proyectante y fijos laterales',
    )
    wb_ai_status_html = fields.Html(
        string='Diagnóstico Copiloto IA y Semáforo Técnico',
        compute='_compute_wb_ai_status_html',
        sanitize=False,
    )
    wb_quick_archetype = fields.Selection([
        ('corrediza_2h', 'Corrediza 2 Hojas'),
        ('corrediza_3h', 'Corrediza 3 Hojas'),
        ('corrediza_4h', 'Corrediza 4 Hojas'),
        ('batiente_1h', 'Batiente 1 Hoja'),
        ('batiente_2h', 'Batiente Doble Hoja'),
        ('proyectante', 'Proyectante / Banderola'),
        ('fijo', 'Paño Fijo Panorámico'),
        ('guillotina', 'Guillotina'),
        ('puerta_1h', 'Puerta Batiente / Mampara'),
        ('compuesta_banderola', 'Compuesta: Ventana + Banderola Sup.'),
        ('compuesta_sidelights', 'Compuesta: Mampara + Fijos Laterales'),
    ], string='Arquetipo Rápido 1-Clic')

    @api.depends(
        'serie_id', 'width_std', 'height_std', 'leaf_count', 'opening_type',
        'is_compound_design', 'cell_ids',
        'glazing_spec_mode', 'effective_glass_thickness_mm', 'total_glass_weight_kg',
        'provided_ix_cm4', 'required_ix_cm4', 'total_cost', 'suggested_price',
    )
    def _compute_wb_ai_status_html(self):
        for rec in self:
            ix_prov = float(getattr(rec, 'provided_ix_cm4', 0.0) or 0.0)
            ix_req = float(getattr(rec, 'required_ix_cm4', 0.0) or 0.0)
            struct_ok = (ix_prov >= ix_req) or ix_req <= 0.0
            struct_badge = (
                f'<span class="badge text-bg-success">Viento Ix OK ({ix_prov:.1f} ≥ {ix_req:.1f} cm⁴)</span>'
                if struct_ok else
                f'<span class="badge text-bg-danger">Alerta Ix ({ix_prov:.1f} &lt; {ix_req:.1f} cm⁴)</span>'
            )

            mode_badge = (
                f'<span class="badge text-bg-dark">Multicelda ({len(rec.cell_ids)} vanos)</span>'
                if getattr(rec, 'is_compound_design', False) else
                '<span class="badge text-bg-light border text-dark">Abertura Simple</span>'
            )

            g_mode = getattr(rec, 'glazing_spec_mode', 'simple') or 'simple'
            g_thick = float(getattr(rec, 'effective_glass_thickness_mm', 6.0) or 6.0)
            ee = float(rec.serie_id.glazing_channel_depth_mm if rec.serie_id else 20.0) or 20.0
            gasket = float(rec.serie_id.compressed_gasket_thickness_mm if rec.serie_id else 3.0) or 3.0
            chan_ok = (g_thick + 2.0 * gasket) <= ee or ee <= 0.0
            glass_badge = (
                f'<span class="badge text-bg-info">Vidrio {g_mode.upper()} {g_thick:.0f}mm (Canal Ee={ee:.0f}mm)</span>'
                if chan_ok else
                f'<span class="badge text-bg-warning">Canaleta Ee={ee:.0f}mm Ajustada para {g_thick:.0f}mm</span>'
            )

            leaves = max(1, int(rec.leaf_count or 1))
            w_leaf = float(rec.total_glass_weight_kg or 0.0) / leaves
            weight_badge = (
                f'<span class="badge text-bg-secondary">{w_leaf:.1f} kg/hoja</span>'
                if w_leaf <= 65.0 else
                f'<span class="badge text-bg-warning">Hoja Pesada: {w_leaf:.1f} kg/hoja</span>'
            )

            rec.wb_ai_status_html = Markup(
                '<div class="d-flex flex-wrap align-items-center justify-content-between gap-2 p-2 rounded border bg-white">'
                f'<div class="d-flex flex-wrap gap-1">{mode_badge} {struct_badge} {glass_badge} {weight_badge}</div>'
                f'<div class="small text-muted">Costo: <b>{rec.total_cost:.2f}</b> · Venta Sug.: <b class="text-primary">{rec.suggested_price:.2f}</b></div>'
                '</div>'
            )

    @api.onchange('render_mode')
    def _onchange_render_mode_3d(self):
        if self.render_mode == '3d' and hasattr(self, '_compute_technical_svg'):
            self._compute_technical_svg()

    def _get_wb_cell_type(self, code_str, fallback='fijo_x'):
        CellType = self.env['innova.scheme.cell.type'].sudo()
        ct = CellType.search([('code', '=', code_str)], limit=1)
        if not ct and fallback:
            ct = CellType.search([('code', '=', fallback)], limit=1)
        return ct or CellType.search([], limit=1)

    def _build_compound_cells_from_spec(self, rows_spec):
        """Materializa filas y columnas reales en `cell_ids` y sincroniza la receta compuesta."""
        self.ensure_one()
        W = max(300.0, float(self.width_std or 2400.0))
        H = max(300.0, float(self.height_std or 1800.0))
        g_prod = self.default_glass_product_id
        is_dvh = (getattr(self, 'glazing_spec_mode', 'simple') == 'dvh')
        dvh_comp = self.env['innova.dvh.composition'].sudo().search([], limit=1) if (is_dvh and 'innova.dvh.composition' in self.env) else False

        cmds = [(5, 0, 0)]
        seq = 10
        for r_idx, h_pct, cols_list in rows_spec:
            row_h = round(H * (h_pct / 100.0), 1)
            for c_idx, w_pct, ct_code in cols_list:
                ct = self._get_wb_cell_type(ct_code)
                is_blind = bool(ct and ct.is_blind_panel)
                col_w = round(W * (w_pct / 100.0), 1)
                c_vals = {
                    'sequence': seq,
                    'row_index': r_idx,
                    'col_index': c_idx,
                    'width_mm': col_w,
                    'height_mm': row_h,
                    'cell_type_id': ct.id if ct else False,
                    'cell_type': (ct.legacy_cell_type if ct and ct.legacy_cell_type else 'fijo_x'),
                    'sub_leaf_count': ct.default_sub_leaves if ct else 1,
                    'show_x_symbol': ct.default_show_x if ct else True,
                    'glass_product_id': g_prod.id if (g_prod and not is_blind) else False,
                }
                if is_dvh and not is_blind and 'is_dvh_composite' in self.env['innova.scheme.cell']._fields:
                    c_vals['is_dvh_composite'] = True
                    if dvh_comp:
                        c_vals['dvh_composition_id'] = dvh_comp.id
                        c_vals['dvh_outer_glass_id'] = dvh_comp.outer_glass_id.id
                        c_vals['dvh_outer_thickness_mm'] = dvh_comp.outer_thickness_mm
                        c_vals['dvh_spacer_product_id'] = dvh_comp.spacer_product_id.id
                        c_vals['dvh_air_gap_mm'] = dvh_comp.air_gap_mm
                        c_vals['dvh_inner_glass_id'] = dvh_comp.inner_glass_id.id
                        c_vals['dvh_inner_thickness_mm'] = dvh_comp.inner_thickness_mm
                cmds.append((0, 0, c_vals))
                seq += 10

        self.write({
            'is_compound_design': True,
            'auto_sync_geometry': True,
            'cell_ids': cmds,
        })
        if hasattr(self, '_sync_compound_scheme_proper_recipe'):
            self._sync_compound_scheme_proper_recipe(force_rename=False)

    @api.onchange('wb_quick_archetype')
    def _onchange_wb_quick_archetype(self):
        arc = self.wb_quick_archetype
        if not arc:
            return
        if arc == 'compuesta_banderola':
            self.is_compound_design = True
            self.opening_type = 'corrediza'
            self.leaf_count = 2
            self.has_bottom_threshold = True
            self._build_compound_cells_from_spec([
                (1, 28.0, [(1, 33.33, 'proyectante'), (2, 33.33, 'fijo_x'), (3, 33.34, 'proyectante')]),
                (2, 72.0, [(1, 33.33, 'fijo_x'), (2, 33.33, 'corrediza_2h'), (3, 33.34, 'fijo_x')]),
            ])
            self._workbench_run_pipeline(in_memory=True)
            return
        if arc == 'compuesta_sidelights':
            self.is_compound_design = True
            self.opening_type = 'corrediza'
            self.leaf_count = 4
            self.has_bottom_threshold = True
            self._build_compound_cells_from_spec([
                (1, 100.0, [(1, 25.0, 'fijo_x'), (2, 50.0, 'corrediza_4h'), (3, 25.0, 'fijo_x')]),
            ])
            self._workbench_run_pipeline(in_memory=True)
            return

        mapping = {
            'corrediza_2h': ('corrediza', 'slide_all', 2, True),
            'corrediza_3h': ('corrediza', 'slide_all', 3, True),
            'corrediza_4h': ('corrediza', 'slide_all', 4, True),
            'batiente_1h': ('batiente', 'casement_left', 1, True),
            'batiente_2h': ('batiente', 'casement_double', 2, True),
            'proyectante': ('proyectante', 'projecting_top', 1, True),
            'fijo': ('fijo', 'none', 1, True),
            'guillotina': ('guillotina', 'slide_vertical', 2, True),
            'puerta_1h': ('batiente', 'casement_left', 1, False),
        }
        if arc in mapping:
            otype, odir, leaves, thresh = mapping[arc]
            self.is_compound_design = False
            self.opening_type = otype
            if odir in dict(self._fields['opening_dir'].selection):
                self.opening_dir = odir
            self.leaf_count = leaves
            self.has_bottom_threshold = thresh
            self._workbench_run_pipeline(in_memory=True)

    def _workbench_run_pipeline(self, in_memory=False):
        """Orquestador Único Reactivo: Cascada -> DVH 3 Capas -> Compuesto -> Recálculo y SVG/3D."""
        for rec in self:
            if getattr(rec, 'auto_cascade_profiles', False) and hasattr(rec, '_apply_property_cascade_in_memory'):
                rec._apply_property_cascade_in_memory()
            if not in_memory:
                if hasattr(rec, '_expand_dvh_lines_to_three_components'):
                    rec._expand_dvh_lines_to_three_components()
                if getattr(rec, 'is_compound_design', False) and hasattr(rec, 'action_recalculate_compound_dimensions'):
                    rec.action_recalculate_compound_dimensions()
                if hasattr(rec, 'action_recalculate'):
                    rec.with_context(innova_preserve_multipliers=True).action_recalculate()
                state_payload = {
                    'id': rec.id,
                    'name': rec.name,
                    'is_compound_design': bool(getattr(rec, 'is_compound_design', False)),
                    'cell_count': len(rec.cell_ids),
                    'serie_id': rec.serie_id.id if rec.serie_id else False,
                    'width_std': rec.width_std,
                    'height_std': rec.height_std,
                    'leaf_count': rec.leaf_count,
                    'opening_type': rec.opening_type,
                    'glazing_spec_mode': getattr(rec, 'glazing_spec_mode', 'simple'),
                    'total_cost': rec.total_cost,
                    'suggested_price': rec.suggested_price,
                }
                rec.workbench_state_json = json.dumps(state_payload)

    def action_workbench_sync_all(self):
        self._workbench_run_pipeline(in_memory=False)
        return True

    def action_workbench_ai_assist(self):
        """Copiloto IA Paramétrico: soporta tanto aberturas simples como cerramientos multicelda (banderolas, fijos laterales, zócalos y muros cortina)."""
        Serie = self.env['product.serie'].sudo()
        Color = self.env['innova.color'].sudo()
        DvhComp = self.env['innova.dvh.composition'].sudo() if 'innova.dvh.composition' in self.env else False

        for rec in self:
            prompt = (rec.wb_ai_prompt or rec.ai_prompt or '').strip()
            if not prompt:
                raise UserError(_('Escriba una instrucción técnica en el Copiloto IA (ej. "Ventana corrediza Línea 25 de 2400x1800 con banderola superior proyectante").'))
            low = prompt.lower()
            notes = []

            # 1. Dimensiones W x H (mm o m)
            dim = re.search(r'(\d+(?:[.,]\d+)?)\s*[x×\*]\s*(\d+(?:[.,]\d+)?)', low)
            if dim:
                w_val = float(dim.group(1).replace(',', '.'))
                h_val = float(dim.group(2).replace(',', '.'))
                if w_val < 25.0:
                    w_val *= 1000.0
                if h_val < 25.0:
                    h_val *= 1000.0
                rec.width_std = round(w_val, 0)
                rec.height_std = round(h_val, 0)
                notes.append(f"Dimensiones: {rec.width_std:.0f} × {rec.height_std:.0f} mm")

            # 2. Serie Comercial (Bolivia / Regional)
            serie_aliases = [
                ('línea 20', 'BO-L20'), ('linea 20', 'BO-L20'), ('l20', 'BO-L20'),
                ('línea 25', 'BO-L25'), ('linea 25', 'BO-L25'), ('l25', 'BO-L25'),
                ('línea 30', 'BO-L30'), ('linea 30', 'BO-L30'), ('l30', 'BO-L30'),
                ('suprema', 'BO-SUP'), ('colonial', 'BO-COL'),
                ('piel de vidrio', 'BO-PV50'), ('pv50', 'BO-PV50'),
                ('muro cortina', 'BO-MC60'), ('mc60', 'BO-MC60'),
                ('alumina 2000', 'BO-ALM-2000'), ('alumina 2500', 'BO-ALM-2500'),
                ('herrero', 'ALUAR-HER'), ('módena', 'ALUAR-MOD'), ('modena', 'ALUAR-MOD'),
                ('a30', 'ALUAR-A30'), ('a40', 'ALUAR-A40'),
                ('rotonda 640', 'HYDRO-R640'), ('rotonda 750', 'HYDRO-R750'), ('ha62', 'HYDRO-HA62'),
                ('pvc', 'TECNO-PRIME'), ('tecnoperfiles', 'TECNO-PRIME'), ('ecolife', 'TECNO-ECOLIFE'),
                ('templado', 'BO-TMP-10'), ('box', 'BO-TMP-BOX'), ('baranda', 'BO-BAR-AL'),
            ]
            matched_serie = False
            for kw, scode in serie_aliases:
                if kw in low:
                    matched_serie = Serie.search([('code', '=', scode)], limit=1)
                    if matched_serie:
                        break
            if not matched_serie:
                for s in Serie.search([]):
                    if s.name.lower() in low or (s.code and s.code.lower() in low):
                        matched_serie = s
                        break
            if matched_serie:
                rec.serie_id = matched_serie.id
                notes.append(f"Serie: {matched_serie.name}")

            # 3. Color / Acabado
            for col in Color.search([]):
                if col.name.lower() in low:
                    rec.innova_color_id = col.id
                    notes.append(f"Acabado: {col.name}")
                    break

            # 4. Vidrio Simple vs Termopanel DVH
            if 'dvh' in low or 'termopanel' in low or 'doble vidrio' in low or 'cámara' in low:
                rec.glazing_spec_mode = 'dvh'
                rec.effective_glass_thickness_mm = 24.0
                if DvhComp:
                    comp = DvhComp.search([], limit=1)
                    if comp and 'dvh_composition_id' in rec._fields:
                        rec.dvh_composition_id = comp.id
                notes.append("Acristalamiento: Termopanel DVH (3 Capas MRP)")
            elif 'templado' in low or 'laminado' in low or 'simple' in low:
                rec.glazing_spec_mode = 'simple'
                rec.effective_glass_thickness_mm = 8.0 if '8mm' in low or '4+4' in low else (10.0 if '10mm' in low or '5+5' in low else 6.0)
                notes.append(f"Acristalamiento: Simple {rec.effective_glass_thickness_mm:.0f} mm")

            # 5. Tipo de apertura principal y hojas
            h_match = re.search(r'(\d+)\s*hojas?', low)
            if h_match:
                rec.leaf_count = max(1, min(8, int(h_match.group(1))))
            main_cell_code = 'corrediza_2h'
            if 'corrediza' in low or 'mampara' in low:
                rec.opening_type = 'corrediza'
                rec.has_bottom_threshold = True
                if rec.leaf_count >= 4 or '4 hojas' in low or '4h' in low:
                    rec.leaf_count = 4
                    main_cell_code = 'corrediza_4h'
                elif rec.leaf_count == 3 or '3 hojas' in low or '3h' in low:
                    rec.leaf_count = 3
                    main_cell_code = 'corrediza_3h'
                else:
                    rec.leaf_count = 2
                    main_cell_code = 'corrediza_2h'
            elif 'puerta' in low:
                rec.opening_type = 'batiente'
                rec.has_bottom_threshold = False
                rec.leaf_count = 2 if 'doble' in low else 1
                main_cell_code = 'batiente_2h' if rec.leaf_count == 2 else 'puerta_1h'
            elif 'oscilobatiente' in low:
                rec.opening_type = 'batiente'
                rec.has_bottom_threshold = True
                rec.leaf_count = 2 if 'doble' in low else 1
                main_cell_code = 'oscilobatiente_2h' if rec.leaf_count == 2 else 'oscilobatiente_1h'
            elif 'batiente' in low or 'practicable' in low:
                rec.opening_type = 'batiente'
                rec.has_bottom_threshold = True
                rec.leaf_count = 2 if 'doble' in low else 1
                main_cell_code = 'batiente_2h' if rec.leaf_count == 2 else 'batiente_izq'
            elif 'proyectante' in low:
                rec.opening_type = 'proyectante'
                rec.has_bottom_threshold = True
                rec.leaf_count = 1
                main_cell_code = 'proyectante'
            elif 'guillotina' in low:
                rec.opening_type = 'guillotina'
                rec.has_bottom_threshold = True
                rec.leaf_count = 2
                main_cell_code = 'double_hung'
            elif 'fijo' in low or 'paño fijo' in low:
                rec.opening_type = 'fijo'
                rec.has_bottom_threshold = True
                rec.leaf_count = 1
                main_cell_code = 'fijo_x'

            # 6. Detección Multicelda (Banderolas, Fijos Laterales, Antepecho/Zócalo, Muro Cortina)
            has_transom = any(k in low for k in ('banderola', 'montante superior', 'transom'))
            has_sidelights = any(k in low for k in ('fijos laterales', 'fijo lateral', 'con fijos', '3 cuerpos', 'tres cuerpos'))
            has_sill = any(k in low for k in ('zócalo', 'zocalo', 'antepecho', 'kickplate'))
            is_curtain_grid = any(k in low for k in ('muro cortina', 'piel de vidrio', 'grilla', 'retícula', 'reticula'))

            if has_transom or has_sidelights or has_sill or is_curtain_grid:
                H_tot = max(300.0, float(rec.height_std or 1800.0))
                top_pct = 0.0
                bot_pct = 0.0

                if has_transom:
                    b_mm = re.search(r'(?:banderola|montante|transom)[^\d]{0,18}(\d+(?:[.,]\d+)?)\s*mm', low)
                    if b_mm:
                        top_pct = round(min(55.0, max(12.0, (float(b_mm.group(1).replace(',', '.')) / H_tot) * 100.0)), 2)
                    else:
                        top_pct = 26.0

                if has_sill:
                    z_mm = re.search(r'(?:z[oó]calo|antepecho|kickplate)[^\d]{0,18}(\d+(?:[.,]\d+)?)\s*mm', low)
                    if z_mm:
                        bot_pct = round(min(45.0, max(12.0, (float(z_mm.group(1).replace(',', '.')) / H_tot) * 100.0)), 2)
                    else:
                        bot_pct = 24.0

                main_pct = round(100.0 - top_pct - bot_pct, 2)
                n_cols = 3 if has_sidelights else 1
                col_m = re.search(r'(\d+)\s*(?:pa[ñn]os?|cuerpos?|columnas?|m[oó]dulos?)', low)
                if col_m:
                    n_cols = max(1, min(6, int(col_m.group(1))))

                def _make_cols(role_kind):
                    if role_kind == 'top':
                        t_code = 'proyectante' if ('banderola proyectante' in low or 'proyectante superior' in low) else 'fijo_x'
                        if n_cols == 3:
                            return [(1, 25.0, 'fijo_x'), (2, 50.0, t_code), (3, 25.0, 'fijo_x')]
                        if n_cols > 1:
                            w_each = round(100.0 / n_cols, 2)
                            cols = [(i + 1, w_each, t_code) for i in range(n_cols)]
                            cols[-1] = (n_cols, round(100.0 - sum(c[1] for c in cols[:-1]), 2), t_code)
                            return cols
                        return [(1, 100.0, t_code)]
                    if role_kind == 'bottom':
                        b_code = 'panel_ciego' if any(k in low for k in ('ciego', 'alucobond', 'acp', 'panel')) else 'fijo_x'
                        if n_cols == 3:
                            return [(1, 25.0, b_code), (2, 50.0, b_code), (3, 25.0, b_code)]
                        return [(1, 100.0, b_code)]
                    # Cuerpo principal
                    if n_cols == 3:
                        return [(1, 25.0, 'fijo_x'), (2, 50.0, main_cell_code), (3, 25.0, 'fijo_x')]
                    if n_cols == 2 and 'fijo lateral' in low:
                        return [(1, 65.0, main_cell_code), (2, 35.0, 'fijo_x')]
                    return [(1, 100.0, main_cell_code)]

                rows_spec = []
                r_cursor = 1
                if is_curtain_grid:
                    rows_spec = [
                        (1, 33.33, [(1, 33.33, 'fijo_limpio'), (2, 33.33, 'fijo_limpio'), (3, 33.34, 'fijo_limpio')]),
                        (2, 33.33, [(1, 33.33, 'curtain_wall_proj'), (2, 33.33, 'fijo_limpio'), (3, 33.34, 'curtain_wall_proj')]),
                        (3, 33.34, [(1, 33.33, 'fijo_limpio'), (2, 33.33, 'fijo_limpio'), (3, 33.34, 'fijo_limpio')]),
                    ]
                else:
                    if top_pct > 0:
                        rows_spec.append((r_cursor, top_pct, _make_cols('top')))
                        r_cursor += 1
                    rows_spec.append((r_cursor, main_pct, _make_cols('main')))
                    r_cursor += 1
                    if bot_pct > 0:
                        rows_spec.append((r_cursor, bot_pct, _make_cols('bottom')))

                rec._build_compound_cells_from_spec(rows_spec)
                total_vanos = sum(len(r[2]) for r in rows_spec)
                notes.append(f"Cerramiento Multicelda: {len(rows_spec)} fila(s), {total_vanos} vanos")
            else:
                rec.is_compound_design = False
                notes.append(f"Apertura Simple: {rec.opening_type} ({rec.leaf_count} hoja/s)")

            # 7. Ejecutar Orquestador Único y guardar aprendizaje en Cerebro IA
            rec._workbench_run_pipeline(in_memory=False)
            rec.ai_feedback = Markup(
                '<div class="alert alert-success py-2 px-3 mb-0 small">'
                f'<strong>✔ Copiloto IA Aplicado:</strong> {" · ".join(notes)}'
                '</div>'
            )
            if 'product.scheme.ai.knowledge' in self.env:
                AIKnow = self.env['product.scheme.ai.knowledge'].sudo()
                payload = json.dumps({
                    'serie_code': rec.serie_id.code if rec.serie_id else '',
                    'is_compound_design': bool(rec.is_compound_design),
                    'cell_count': len(rec.cell_ids),
                    'opening_type': rec.opening_type,
                    'leaf_count': rec.leaf_count,
                    'width_std': rec.width_std,
                    'height_std': rec.height_std,
                    'glazing_spec_mode': getattr(rec, 'glazing_spec_mode', 'simple'),
                })
                k_name = prompt[:80]
                existing_ai = AIKnow.search([('name', '=', k_name)], limit=1)
                if existing_ai:
                    existing_ai.write({'learned_recipe_json': payload, 'usage_count': existing_ai.usage_count + 1})
                else:
                    AIKnow.create({
                        'name': k_name,
                        'trigger_words': ', '.join(w for w in re.findall(r'[a-záéíóúñ0-9]{3,}', low)[:8]),
                        'learned_recipe_json': payload,
                        'usage_count': 1,
                    })
        return True

    def action_open_formula_studio_from_workbench(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Laboratorio de Fórmulas Paramétricas (540 Innova)'),
            'res_model': 'innova.formula.studio.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_target_mode': 'scheme_line',
                'default_scheme_id': self.id,
                'default_serie_id': self.serie_id.id if self.serie_id else False,
                'default_width_mm': self.width_std or 1500.0,
                'default_height_mm': self.height_std or 1200.0,
            },
        }
