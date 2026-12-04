# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import json
import re
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from odoo.addons.innova_pro_enterprise.models.innova_compound_window_designer import (
    _render_compound_window_svg,
    _short_glass_label_from_product,
)
from ..models.compound_template_inherit import (
    ARCHITECTURAL_FAMILY_SELECTION,
    MARKET_REGION_SELECTION,
    estimate_glass_thickness_from_product,
    evaluate_compound_engineering_warnings,
)


class InnovaCompoundTemplateGeneratorLine(models.TransientModel):
    _name = 'innova.compound.template.generator.line'
    _description = 'Celda Editable en Vivo del Generador de Plantillas'
    _order = 'row_index asc, col_index asc, sequence asc, id asc'

    wizard_id = fields.Many2one(
        'innova.compound.template.generator',
        string='Asistente',
        required=True,
        ondelete='cascade',
    )
    sequence = fields.Integer(string='Sec.', default=10)
    row_index = fields.Integer(string='Fila', required=True, default=1)
    col_index = fields.Integer(string='Col.', required=True, default=1)
    cell_code_label = fields.Char(string='Vano', compute='_compute_cell_metrics')

    cell_type_id = fields.Many2one('innova.scheme.cell.type', string='Tipología', required=True)
    sub_leaf_count = fields.Integer(string='Hojas', default=1, required=True)
    show_x_symbol = fields.Boolean(string='Cruz X', default=True)
    width_ratio = fields.Float(string='Ancho (%)', required=True, default=33.33)
    height_ratio = fields.Float(string='Alto (%)', required=True, default=50.0)
    glass_product_id = fields.Many2one('product.product', string='Vidrio Específico')

    computed_width_mm = fields.Float(string='Ancho (mm)', compute='_compute_cell_metrics', digits=(10, 0))
    computed_height_mm = fields.Float(string='Alto (mm)', compute='_compute_cell_metrics', digits=(10, 0))
    computed_glass_m2 = fields.Float(string='Vidrio (m²)', compute='_compute_cell_metrics', digits=(10, 3))
    computed_leaf_weight_kg = fields.Float(string='Peso/Hoja (kg)', compute='_compute_cell_metrics', digits=(10, 1))

    @api.onchange('cell_type_id')
    def _onchange_cell_type_id(self):
        if self.cell_type_id:
            self.sub_leaf_count = self.cell_type_id.default_sub_leaves or 1
            self.show_x_symbol = self.cell_type_id.default_show_x
            if self.cell_type_id.is_blind_panel:
                self.glass_product_id = False

    @api.depends(
        'row_index', 'col_index', 'width_ratio', 'height_ratio',
        'cell_type_id', 'sub_leaf_count', 'glass_product_id',
        'wizard_id.total_width_mm', 'wizard_id.total_height_mm', 'wizard_id.default_glass_product_id',
    )
    def _compute_cell_metrics(self):
        for rec in self:
            rec.cell_code_label = f"F{rec.row_index or 1}-C{rec.col_index or 1}"
            W = max(300.0, float(rec.wizard_id.total_width_mm or 2400.0))
            H = max(300.0, float(rec.wizard_id.total_height_mm or 1800.0))
            cw = W * (float(rec.width_ratio or 0.0) / 100.0)
            ch = H * (float(rec.height_ratio or 0.0) / 100.0)
            rec.computed_width_mm = round(cw, 0)
            rec.computed_height_mm = round(ch, 0)

            ct = rec.cell_type_id
            if ct and ct.is_blind_panel:
                rec.computed_glass_m2 = 0.0
                rec.computed_leaf_weight_kg = 0.0
                continue

            dw = float(ct.deduction_width_mm if ct else 45.0)
            dh = float(ct.deduction_height_mm if ct else 45.0)
            leaves = max(1, int(rec.sub_leaf_count or 1))
            net_w_m = max(0.05, (cw - dw) / 1000.0)
            net_h_m = max(0.05, (ch - dh) / 1000.0)
            area_m2 = net_w_m * net_h_m
            rec.computed_glass_m2 = round(area_m2, 3)

            g_prod = rec.glass_product_id or rec.wizard_id.default_glass_product_id
            thick = estimate_glass_thickness_from_product(g_prod)
            rec.computed_leaf_weight_kg = round((area_m2 / leaves) * thick * 2.5, 1)


class InnovaCompoundTemplateGenerator(models.TransientModel):
    _name = 'innova.compound.template.generator'
    _description = 'Generador Inteligente de Plantillas de Cerramiento Compuesto'

    # Step 1: Natural Language Technical Parser & AI Knowledge
    nlp_description = fields.Text(
        string='Descripción Técnica en Lenguaje Natural',
        placeholder='Ej. Mampara corrediza de 4 hojas de 3600x2400 mm con banderola superior de 450 mm y centro amplio...',
    )
    save_to_ai_knowledge = fields.Boolean(
        string='Guardar Patrón en Cerebro IA (product.scheme.ai.knowledge)',
        default=True,
    )

    # Step 2: Identification, Dimensions & Distribution
    name = fields.Char(
        string='Nombre de la Nueva Plantilla',
        required=True,
        default='Ventana 3 Paños con Banderola Superior',
    )
    code = fields.Char(
        string='Código Técnico (Opcional)',
        help='Si se deja vacío se generará un código único automáticamente.',
    )
    duplicate_code_alert = fields.Boolean(
        string='Alerta Código Duplicado',
        compute='_compute_duplicate_code_alert',
    )
    duplicate_code_msg = fields.Char(
        string='Detalle Código Duplicado',
        compute='_compute_duplicate_code_alert',
    )

    market_region = fields.Selection(
        MARKET_REGION_SELECTION,
        string='Mercado / Norma',
        default='bolivia_latam',
        required=True,
    )
    architectural_family = fields.Selection(
        ARCHITECTURAL_FAMILY_SELECTION,
        string='Arquetipo Arquitectónico',
        default='window_transom',
        required=True,
    )

    total_width_mm = fields.Float(string='Ancho Total (mm)', default=2400.0, required=True)
    total_height_mm = fields.Float(string='Alto Total (mm)', default=1800.0, required=True)
    num_columns = fields.Integer(string='Columnas / Cuerpos (1–8)', default=3, required=True)
    grid_rows = fields.Integer(string='Filas de Grilla (Muro Cortina / Matriz)', default=2, required=True)

    symmetry_mode = fields.Selection([
        ('equal', 'Equitativo (Todas las columnas iguales)'),
        ('center_wide', 'Centro Amplio (25% / 50% / 25%)'),
        ('sides_wide', 'Laterales Amplios (37.5% / 25% / 37.5%)'),
        ('asymmetric_left', 'Asimétrica — Principal Izquierda (65% / 35%)'),
        ('asymmetric_right', 'Asimétrica — Principal Derecha (35% / 65%)'),
    ], string='Distribución Horizontal', default='equal', required=True)

    # Top Transom (Banderola Superior)
    has_top_transom = fields.Boolean(string='Banderola / Montante Superior', default=True)
    top_transom_mode = fields.Selection([
        ('pct', 'Porcentaje (%)'),
        ('mm', 'Milímetros (mm)'),
    ], string='Unidad Banderola', default='pct', required=True)
    top_transom_pct = fields.Float(string='Altura Banderola (%)', default=28.0)
    top_transom_height_mm = fields.Float(string='Altura Banderola (mm)', default=450.0)
    top_cell_type_id = fields.Many2one('innova.scheme.cell.type', string='Tipología Fila Superior')

    # Bottom Sill / Kickplate (Antepecho / Zócalo Inferior)
    has_bottom_sill = fields.Boolean(string='Antepecho / Zócalo Inferior', default=False)
    bottom_sill_mode = fields.Selection([
        ('mm', 'Milímetros (mm)'),
        ('pct', 'Porcentaje (%)'),
    ], string='Unidad Zócalo', default='mm', required=True)
    bottom_sill_height_mm = fields.Float(string='Altura Zócalo (mm)', default=350.0)
    bottom_sill_pct = fields.Float(string='Altura Zócalo (%)', default=20.0)
    bottom_cell_type_id = fields.Many2one('innova.scheme.cell.type', string='Tipología Fila Inferior')

    # Main & Side Cell Typologies
    main_cell_type_id = fields.Many2one('innova.scheme.cell.type', string='Tipología Cuerpo Principal')
    side_cell_type_id = fields.Many2one('innova.scheme.cell.type', string='Tipología Paños Laterales')

    default_glass_product_id = fields.Many2one('product.product', string='Vidrio por Defecto')
    preview_color_id = fields.Many2one('innova.color', string='Color Perfil (Vista Previa)')

    # Step 3: Bidirectional Live Editable Grid
    line_ids = fields.One2many(
        'innova.compound.template.generator.line',
        'wizard_id',
        string='Celdas Editables en Vivo',
    )

    # Live SVG, KPIs & Constructive Warnings
    live_svg_preview = fields.Html(
        string='Plano Vectorial Multicelda en Vivo',
        compute='_compute_live_preview',
        sanitize=False,
    )
    has_engineering_warnings = fields.Boolean(
        string='Alertas Técnicas',
        compute='_compute_live_preview',
    )
    engineering_warnings = fields.Text(
        string='Advertencias de Ingeniería',
        compute='_compute_live_preview',
    )

    kpi_glass_m2 = fields.Float(string='Vidrio Total (m²)', compute='_compute_live_preview', digits=(10, 2))
    kpi_glass_weight_kg = fields.Float(string='Peso Vidrio Est. (kg)', compute='_compute_live_preview', digits=(10, 1))
    kpi_frame_perimeter_m = fields.Float(string='Marco Perim. (m)', compute='_compute_live_preview', digits=(10, 2))
    kpi_dividers_m = fields.Float(string='Montantes/Trav. (m)', compute='_compute_live_preview', digits=(10, 2))
    kpi_total_panes = fields.Integer(string='Total Paños', compute='_compute_live_preview')
    kpi_max_leaf_weight_kg = fields.Float(string='Máx. Peso/Hoja (kg)', compute='_compute_live_preview', digits=(10, 1))

    @api.constrains('total_width_mm', 'total_height_mm', 'num_columns')
    def _check_valid_dimensions(self):
        for rec in self:
            if rec.total_width_mm < 300.0 or rec.total_width_mm > 15000.0:
                raise ValidationError(_('El Ancho Total debe estar entre 300 mm y 15,000 mm.'))
            if rec.total_height_mm < 300.0 or rec.total_height_mm > 8000.0:
                raise ValidationError(_('El Alto Total debe estar entre 300 mm y 8,000 mm.'))
            if rec.num_columns < 1 or rec.num_columns > 12:
                raise ValidationError(_('El número de columnas debe estar entre 1 y 12.'))

    @api.depends('code')
    def _compute_duplicate_code_alert(self):
        Template = self.env['innova.compound.template'].sudo()
        for rec in self:
            c = (rec.code or '').strip()
            if c and Template.search_count([('code', '=', c)]) > 0:
                rec.duplicate_code_alert = True
                rec.duplicate_code_msg = _(
                    'El código "%s" ya existe en el catálogo; al guardar se agregará un sufijo único automáticamente.'
                ) % c
            else:
                rec.duplicate_code_alert = False
                rec.duplicate_code_msg = ''

    @api.model
    def _get_cell_type_by_code(self, code_str, fallback_code='fijo_x'):
        CellType = self.env['innova.scheme.cell.type'].sudo()
        rec = CellType.search([('code', '=', code_str)], limit=1)
        if not rec and fallback_code:
            rec = CellType.search([('code', '=', fallback_code)], limit=1)
        if not rec:
            rec = CellType.search([], limit=1)
        return rec

    @api.model
    def default_get(self, fields_list):
        self.env['innova.scheme.cell.type'].sudo()._ensure_multimarket_cell_types()
        res = super().default_get(fields_list)
        ct_fijo = self._get_cell_type_by_code('fijo_x')
        ct_corr = self._get_cell_type_by_code('corrediza_2h')
        if ct_fijo:
            res.setdefault('top_cell_type_id', ct_fijo.id)
            res.setdefault('bottom_cell_type_id', ct_fijo.id)
            res.setdefault('side_cell_type_id', ct_fijo.id)
        if ct_corr:
            res.setdefault('main_cell_type_id', ct_corr.id)
        glass = self.env['product.product'].sudo().search([
            '|', ('default_code', 'ilike', 'VID-'), ('name', 'ilike', 'Vidrio')
        ], limit=1)
        if glass:
            res.setdefault('default_glass_product_id', glass.id)

        if 'line_ids' in fields_list and not res.get('line_ids'):
            dummy = self.new(res)
            res['line_ids'] = dummy._rebuild_lines_commands()
        return res

    def _apply_family_defaults(self):
        self.ensure_one()
        fam = self.architectural_family
        ct_fijo = self._get_cell_type_by_code('fijo_x')
        ct_fijo_clean = self._get_cell_type_by_code('fijo_limpio')
        ct_corr2 = self._get_cell_type_by_code('corrediza_2h')
        ct_proj = self._get_cell_type_by_code('proyectante')
        ct_door = self._get_cell_type_by_code('puerta_1h')
        ct_osc = self._get_cell_type_by_code('oscilobatiente_1h')
        ct_hung = self._get_cell_type_by_code('double_hung')
        ct_cw = self._get_cell_type_by_code('curtain_wall_proj')

        if fam == 'window_transom':
            self.has_top_transom = True
            self.has_bottom_sill = False
            self.num_columns = 3
            self.symmetry_mode = 'equal'
            self.top_cell_type_id = ct_proj or ct_fijo
            self.main_cell_type_id = ct_corr2
            self.side_cell_type_id = ct_fijo
            self.name = 'Ventana 3 Cuerpos con Banderola Superior'
        elif fam == 'window_sill_kickplate':
            self.has_top_transom = False
            self.has_bottom_sill = True
            self.num_columns = 3
            self.symmetry_mode = 'equal'
            self.main_cell_type_id = ct_corr2
            self.side_cell_type_id = ct_fijo
            self.bottom_cell_type_id = ct_fijo
            self.name = 'Ventana 3 Paños con Antepecho Inferior'
        elif fam == 'sliding_patio_sidelights':
            self.has_top_transom = False
            self.has_bottom_sill = False
            self.total_width_mm = 3200.0
            self.total_height_mm = 2200.0
            self.num_columns = 3
            self.symmetry_mode = 'center_wide'
            self.main_cell_type_id = ct_corr2
            self.side_cell_type_id = ct_fijo
            self.name = 'Mampara Corrediza Central con Fijos Laterales'
        elif fam == 'entrance_door_sidelights':
            self.has_top_transom = True
            self.has_bottom_sill = False
            self.total_width_mm = 1800.0
            self.total_height_mm = 2450.0
            self.num_columns = 3
            self.symmetry_mode = 'center_wide'
            self.top_cell_type_id = ct_fijo
            self.main_cell_type_id = ct_door
            self.side_cell_type_id = ct_fijo
            self.name = 'Puerta Principal con Montante y Fijos Laterales'
        elif fam == 'european_tilt_turn_combo':
            self.market_region = 'europe_en'
            self.has_top_transom = False
            self.has_bottom_sill = False
            self.num_columns = 3
            self.symmetry_mode = 'center_wide'
            self.main_cell_type_id = ct_fijo_clean or ct_fijo
            self.side_cell_type_id = ct_osc
            self.name = 'Cerramiento Europeo Oscilobatiente + Fijo Central'
        elif fam == 'american_hung_bay':
            self.market_region = 'north_america_nfrc'
            self.has_top_transom = False
            self.has_bottom_sill = False
            self.num_columns = 3
            self.symmetry_mode = 'center_wide'
            self.main_cell_type_id = self._get_cell_type_by_code('picture_window') or ct_fijo_clean
            self.side_cell_type_id = ct_hung
            self.name = 'Ventana Americana Picture Window + Double Hung'
        elif fam == 'curtain_wall_grid':
            self.market_region = 'global_facade'
            self.has_top_transom = False
            self.has_bottom_sill = False
            self.total_width_mm = 3600.0
            self.total_height_mm = 3000.0
            self.grid_rows = 3
            self.num_columns = 3
            self.symmetry_mode = 'equal'
            self.main_cell_type_id = ct_cw or ct_proj
            self.side_cell_type_id = ct_fijo_clean or ct_fijo
            self.name = 'Muro Cortina Modular 3×3 con Proyectantes'
        elif fam == 'custom_matrix':
            self.has_top_transom = False
            self.has_bottom_sill = False
            self.grid_rows = 2
            self.num_columns = 3
            self.main_cell_type_id = ct_fijo
            self.side_cell_type_id = ct_fijo

    @api.onchange('architectural_family')
    def _onchange_architectural_family(self):
        self._apply_family_defaults()
        self.line_ids = self._rebuild_lines_commands()

    @api.onchange(
        'num_columns', 'grid_rows', 'symmetry_mode',
        'has_top_transom', 'top_transom_mode', 'top_transom_pct', 'top_transom_height_mm', 'top_cell_type_id',
        'has_bottom_sill', 'bottom_sill_mode', 'bottom_sill_pct', 'bottom_sill_height_mm', 'bottom_cell_type_id',
        'main_cell_type_id', 'side_cell_type_id', 'default_glass_product_id',
    )
    def _onchange_grid_parameters_rebuild_lines(self):
        self.line_ids = self._rebuild_lines_commands()

    def _compute_column_width_ratios(self, n_cols, sym_mode):
        n = max(1, min(12, int(n_cols or 1)))
        if n == 1:
            return [100.0]
        if sym_mode == 'center_wide' and n >= 3:
            if n == 3:
                return [25.0, 50.0, 25.0]
            mid_count = 2 if n % 2 == 0 else 1
            side_count = n - mid_count
            side_each = round(50.0 / side_count, 2)
            mid_each = round(50.0 / mid_count, 2)
            left_n = side_count // 2
            right_n = side_count - left_n
            ratios = [side_each] * left_n + [mid_each] * mid_count + [side_each] * right_n
        elif sym_mode == 'sides_wide' and n >= 3:
            if n == 3:
                return [37.5, 25.0, 37.5]
            side_each = 35.0
            mid_n = n - 2
            mid_each = round(30.0 / mid_n, 2)
            ratios = [side_each] + [mid_each] * mid_n + [side_each]
        elif sym_mode == 'asymmetric_left':
            rest_each = round(35.0 / (n - 1), 2)
            ratios = [65.0] + [rest_each] * (n - 1)
        elif sym_mode == 'asymmetric_right':
            rest_each = round(35.0 / (n - 1), 2)
            ratios = [rest_each] * (n - 1) + [65.0]
        else:
            each = round(100.0 / n, 2)
            ratios = [each] * n

        diff = round(100.0 - sum(ratios), 2)
        ratios[-1] = round(ratios[-1] + diff, 2)
        return ratios

    def _compute_row_specs(self):
        self.ensure_one()
        H = max(300.0, float(self.total_height_mm or 1800.0))
        fam = self.architectural_family

        if fam in ('curtain_wall_grid', 'custom_matrix'):
            m_rows = max(1, min(8, int(self.grid_rows or 2)))
            each_h = round(100.0 / m_rows, 2)
            ratios = [each_h] * m_rows
            ratios[-1] = round(100.0 - sum(ratios[:-1]), 2)
            return [(idx + 1, 'matrix', ratios[idx]) for idx in range(m_rows)]

        rows = []
        top_pct = 0.0
        bot_pct = 0.0

        if self.has_top_transom:
            if self.top_transom_mode == 'mm':
                top_pct = round(min(60.0, max(10.0, (float(self.top_transom_height_mm or 450.0) / H) * 100.0)), 2)
            else:
                top_pct = round(min(60.0, max(10.0, float(self.top_transom_pct or 28.0))), 2)

        if self.has_bottom_sill:
            if self.bottom_sill_mode == 'mm':
                bot_pct = round(min(50.0, max(10.0, (float(self.bottom_sill_height_mm or 350.0) / H) * 100.0)), 2)
            else:
                bot_pct = round(min(50.0, max(10.0, float(self.bottom_sill_pct or 20.0))), 2)

        if top_pct + bot_pct >= 85.0:
            scale = 80.0 / (top_pct + bot_pct)
            top_pct = round(top_pct * scale, 2)
            bot_pct = round(bot_pct * scale, 2)

        main_pct = round(100.0 - top_pct - bot_pct, 2)
        r_idx = 1
        if top_pct > 0:
            rows.append((r_idx, 'top', top_pct))
            r_idx += 1
        rows.append((r_idx, 'main', main_pct))
        r_idx += 1
        if bot_pct > 0:
            rows.append((r_idx, 'bottom', bot_pct))
        return rows

    def _pick_cell_type_for_position(self, row_role, r_idx, c_idx, n_cols):
        self.ensure_one()
        ct_fijo = self._get_cell_type_by_code('fijo_x')
        ct_main = self.main_cell_type_id or ct_fijo
        ct_side = self.side_cell_type_id or ct_main
        ct_top = self.top_cell_type_id or ct_fijo
        ct_bot = self.bottom_cell_type_id or ct_fijo

        if row_role == 'top':
            return ct_top
        if row_role == 'bottom':
            return ct_bot
        if row_role == 'matrix':
            if self.architectural_family == 'curtain_wall_grid':
                if r_idx == 2 and (c_idx % 2 == 0 or n_cols == 1):
                    return ct_main
                return ct_side
            return ct_main

        if n_cols == 1:
            return ct_main
        if n_cols == 2:
            if self.symmetry_mode == 'asymmetric_left':
                return ct_main if c_idx == 1 else ct_side
            if self.symmetry_mode == 'asymmetric_right':
                return ct_main if c_idx == 2 else ct_side
            return ct_main
        if c_idx in (1, n_cols):
            return ct_side
        return ct_main

    def _build_spec_from_params(self):
        self.ensure_one()
        W = max(300.0, float(self.total_width_mm or 2400.0))
        H = max(300.0, float(self.total_height_mm or 1800.0))
        n_cols = max(1, min(12, int(self.num_columns or 3)))
        col_ratios = self._compute_column_width_ratios(n_cols, self.symmetry_mode)
        row_specs = self._compute_row_specs()
        g_lbl = _short_glass_label_from_product(self.default_glass_product_id) if self.default_glass_product_id else 'Lam 4+4'
        def_thick = estimate_glass_thickness_from_product(self.default_glass_product_id)

        rows_dict = {}
        flat_lines = []
        seq = 10
        for r_idx, row_role, h_ratio in row_specs:
            row_mm_h = round(H * (h_ratio / 100.0), 1)
            for c_idx in range(1, n_cols + 1):
                w_ratio = col_ratios[c_idx - 1]
                col_mm_w = round(W * (w_ratio / 100.0), 1)
                ct = self._pick_cell_type_for_position(row_role, r_idx, c_idx, n_cols)
                is_blind = bool(ct and ct.is_blind_panel)
                item = {
                    'sequence': seq,
                    'row_index': r_idx,
                    'col_index': c_idx,
                    'width_ratio': w_ratio,
                    'height_ratio': h_ratio,
                    'width_mm': col_mm_w,
                    'height_mm': row_mm_h,
                    'cell_type_id': ct.id if ct else False,
                    'cell_code': ct.code if ct else 'fijo_x',
                    'cell_name': ct.name if ct else 'Paño Fijo',
                    'cell_type': (ct.legacy_cell_type if ct and ct.legacy_cell_type else 'fijo_x'),
                    'svg_style': ct.svg_symbol_style if ct else 'cross_single',
                    'is_movable': ct.is_movable_sash if ct else False,
                    'is_movable_sash': ct.is_movable_sash if ct else False,
                    'is_blind_panel': is_blind,
                    'deduction_width_mm': ct.deduction_width_mm if ct else 45.0,
                    'deduction_height_mm': ct.deduction_height_mm if ct else 45.0,
                    'glass_thickness_mm': def_thick,
                    'sub_leaf_count': ct.default_sub_leaves if ct else 1,
                    'show_x_symbol': ct.default_show_x if ct else True,
                    'glass_product_id': self.default_glass_product_id.id if (self.default_glass_product_id and not is_blind) else False,
                    'glass_label': 'Ciego' if is_blind else g_lbl,
                }
                rows_dict.setdefault(r_idx, []).append(item)
                flat_lines.append(item)
                seq += 10
        return rows_dict, flat_lines

    def _rebuild_lines_commands(self):
        self.ensure_one()
        _rows_dict, flat_lines = self._build_spec_from_params()
        cmds = [(5, 0, 0)]
        for it in flat_lines:
            cmds.append((0, 0, {
                'sequence': it['sequence'],
                'row_index': it['row_index'],
                'col_index': it['col_index'],
                'cell_type_id': it['cell_type_id'],
                'sub_leaf_count': it['sub_leaf_count'],
                'show_x_symbol': it['show_x_symbol'],
                'width_ratio': it['width_ratio'],
                'height_ratio': it['height_ratio'],
                'glass_product_id': it['glass_product_id'],
            }))
        return cmds

    def _collect_active_spec(self):
        self.ensure_one()
        W = max(300.0, float(self.total_width_mm or 2400.0))
        H = max(300.0, float(self.total_height_mm or 1800.0))
        if not self.line_ids:
            return self._build_spec_from_params()

        rows_dict = {}
        flat_lines = []
        sorted_lines = sorted(self.line_ids, key=lambda l: (l.row_index or 1, l.col_index or 1, l.sequence or 10))
        for ln in sorted_lines:
            ct = ln.cell_type_id
            is_blind = bool(ct and ct.is_blind_panel)
            g_prod = ln.glass_product_id or self.default_glass_product_id
            g_lbl = 'Ciego' if is_blind else (_short_glass_label_from_product(g_prod) if g_prod else 'Lam 4+4')
            thick = estimate_glass_thickness_from_product(g_prod)
            w_mm = round(W * (float(ln.width_ratio or 0.0) / 100.0), 1)
            h_mm = round(H * (float(ln.height_ratio or 0.0) / 100.0), 1)
            item = {
                'sequence': ln.sequence or 10,
                'row_index': ln.row_index or 1,
                'col_index': ln.col_index or 1,
                'width_ratio': float(ln.width_ratio or 0.0),
                'height_ratio': float(ln.height_ratio or 0.0),
                'width_mm': max(50.0, w_mm),
                'height_mm': max(50.0, h_mm),
                'cell_type_id': ct.id if ct else False,
                'cell_code': ct.code if ct else 'fijo_x',
                'cell_name': ct.name if ct else 'Paño Fijo',
                'cell_type': (ct.legacy_cell_type if ct and ct.legacy_cell_type else 'fijo_x'),
                'svg_style': ct.svg_symbol_style if ct else 'cross_single',
                'is_movable': ct.is_movable_sash if ct else False,
                'is_movable_sash': ct.is_movable_sash if ct else False,
                'is_blind_panel': is_blind,
                'deduction_width_mm': ct.deduction_width_mm if ct else 45.0,
                'deduction_height_mm': ct.deduction_height_mm if ct else 45.0,
                'glass_thickness_mm': thick,
                'sub_leaf_count': max(1, int(ln.sub_leaf_count or (ct.default_sub_leaves if ct else 1))),
                'show_x_symbol': bool(ln.show_x_symbol),
                'glass_product_id': g_prod.id if (g_prod and not is_blind) else False,
                'glass_label': g_lbl,
            }
            rows_dict.setdefault(item['row_index'], []).append(item)
            flat_lines.append(item)
        return rows_dict, flat_lines

    @api.depends(
        'total_width_mm', 'total_height_mm', 'default_glass_product_id', 'preview_color_id',
        'line_ids', 'line_ids.row_index', 'line_ids.col_index',
        'line_ids.cell_type_id', 'line_ids.sub_leaf_count', 'line_ids.show_x_symbol',
        'line_ids.width_ratio', 'line_ids.height_ratio', 'line_ids.glass_product_id',
    )
    def _compute_live_preview(self):
        for rec in self:
            W = max(300.0, float(rec.total_width_mm or 2400.0))
            H = max(300.0, float(rec.total_height_mm or 1800.0))
            rows_dict, flat_lines = rec._collect_active_spec()
            frame_hex = (
                rec.preview_color_id.hex_value
                if rec.preview_color_id and rec.preview_color_id.hex_value
                else '#1e293b'
            )

            tot_m2 = 0.0
            tot_weight = 0.0
            max_leaf_w = 0.0
            tot_panes = 0
            sorted_r = sorted(rows_dict.keys())
            transoms_m = (max(0, len(sorted_r) - 1) * W) / 1000.0
            mullions_m = 0.0
            for rk in sorted_r:
                r_cells = rows_dict[rk]
                if not r_cells:
                    continue
                r_h = r_cells[0]['height_mm']
                mullions_m += (max(0, len(r_cells) - 1) * r_h) / 1000.0
                for it in r_cells:
                    if it['is_blind_panel']:
                        continue
                    leaves = max(1, int(it['sub_leaf_count'] or 1))
                    tot_panes += leaves
                    net_w = max(0.05, (it['width_mm'] - it['deduction_width_mm']) / 1000.0)
                    net_h = max(0.05, (it['height_mm'] - it['deduction_height_mm']) / 1000.0)
                    area = net_w * net_h
                    weight = area * it['glass_thickness_mm'] * 2.5
                    tot_m2 += area
                    tot_weight += weight
                    max_leaf_w = max(max_leaf_w, weight / leaves)

            perim_m = round((2.0 * W + 2.0 * H) / 1000.0, 2)
            div_m = round(transoms_m + mullions_m, 2)
            rec.kpi_glass_m2 = round(tot_m2, 2)
            rec.kpi_glass_weight_kg = round(tot_weight, 1)
            rec.kpi_frame_perimeter_m = perim_m
            rec.kpi_dividers_m = div_m
            rec.kpi_total_panes = tot_panes
            rec.kpi_max_leaf_weight_kg = round(max_leaf_w, 1)

            stats = {
                'glass_m2': round(tot_m2, 3),
                'frame_perimeter_m': perim_m,
                'dividers_m': div_m,
                'panes': tot_panes,
            }
            rec.live_svg_preview = _render_compound_window_svg(W, H, flat_lines, frame_hex=frame_hex, summary_stats=stats)

            def_thick = estimate_glass_thickness_from_product(rec.default_glass_product_id)
            warns = evaluate_compound_engineering_warnings(W, H, rows_dict, default_thickness_mm=def_thick)
            rec.has_engineering_warnings = bool(warns)
            rec.engineering_warnings = '\n'.join(f"• {w}" for w in warns) if warns else ''

    # --- Quick 1-Click Presets (Step 1) ---
    def _apply_quick_preset_and_rebuild(self, family, region=None, width=None, height=None, cols=None, sym=None, top=None, bot=None, main_code=None, side_code=None, top_code=None, title=None):
        self.ensure_one()
        if region:
            self.market_region = region
        self.architectural_family = family
        self._apply_family_defaults()
        if width is not None:
            self.total_width_mm = width
        if height is not None:
            self.total_height_mm = height
        if cols is not None:
            self.num_columns = cols
        if sym is not None:
            self.symmetry_mode = sym
        if top is not None:
            self.has_top_transom = top
        if bot is not None:
            self.has_bottom_sill = bot
        if main_code:
            self.main_cell_type_id = self._get_cell_type_by_code(main_code)
        if side_code:
            self.side_cell_type_id = self._get_cell_type_by_code(side_code)
        if top_code:
            self.top_cell_type_id = self._get_cell_type_by_code(top_code)
        if title:
            self.name = title
        self.line_ids = self._rebuild_lines_commands()
        return True

    def action_preset_quick_window_transom(self):
        return self._apply_quick_preset_and_rebuild(
            'window_transom', region='bolivia_latam', width=2400.0, height=1800.0,
            cols=3, sym='equal', top=True, bot=False,
            main_code='corrediza_2h', side_code='fijo_x', top_code='proyectante',
            title='Ventana 3 Paños + Banderola Superior Proyectante',
        )

    def action_preset_quick_patio_4h(self):
        return self._apply_quick_preset_and_rebuild(
            'sliding_patio_sidelights', region='bolivia_latam', width=4200.0, height=2300.0,
            cols=3, sym='center_wide', top=False, bot=False,
            main_code='corrediza_4h', side_code='fijo_x',
            title='Mampara Terraza Corrediza 4 Hojas + Fijos Laterales',
        )

    def action_preset_quick_entrance_door(self):
        return self._apply_quick_preset_and_rebuild(
            'entrance_door_sidelights', region='bolivia_latam', width=1900.0, height=2500.0,
            cols=3, sym='center_wide', top=True, bot=False,
            main_code='puerta_1h', side_code='fijo_x', top_code='fijo_x',
            title='Puerta Principal Batiente + Montante y Fijos Laterales',
        )

    def action_preset_quick_european_osc(self):
        return self._apply_quick_preset_and_rebuild(
            'european_tilt_turn_combo', region='europe_en', width=2600.0, height=1500.0,
            cols=3, sym='center_wide', top=False, bot=False,
            main_code='fijo_limpio', side_code='oscilobatiente_1h',
            title='Cerramiento Europeo Oscilobatiente + Fijo Central',
        )

    def action_preset_quick_curtain_wall(self):
        return self._apply_quick_preset_and_rebuild(
            'curtain_wall_grid', region='global_facade', width=3600.0, height=3300.0,
            cols=3, sym='equal', top=False, bot=False,
            main_code='curtain_wall_proj', side_code='fijo_limpio',
            title='Muro Cortina Modular 3×3 con Proyectantes',
        )

    def action_normalize_generator_ratios(self):
        for rec in self:
            if not rec.line_ids:
                rec.line_ids = rec._rebuild_lines_commands()
                continue
            rows_map = {}
            for tl in rec.line_ids:
                rows_map.setdefault(int(tl.row_index or 1), []).append(tl)
            sorted_r = sorted(rows_map.keys())
            raw_h = [max(0.01, float(rows_map[rk][0].height_ratio or 0.0)) for rk in sorted_r]
            sum_h = sum(raw_h) or 1.0
            norm_h = [round((h / sum_h) * 100.0, 2) for h in raw_h]
            if norm_h:
                norm_h[-1] = round(100.0 - sum(norm_h[:-1]), 2)

            for r_idx, rk in enumerate(sorted_r):
                r_lines = sorted(rows_map[rk], key=lambda l: (l.col_index, l.sequence, l.id))
                raw_w = [max(0.01, float(l.width_ratio or 0.0)) for l in r_lines]
                sum_w = sum(raw_w) or 1.0
                norm_w = [round((w / sum_w) * 100.0, 2) for w in raw_w]
                if norm_w:
                    norm_w[-1] = round(100.0 - sum(norm_w[:-1]), 2)
                for c_idx, line in enumerate(r_lines):
                    line.write({
                        'width_ratio': norm_w[c_idx],
                        'height_ratio': norm_h[r_idx],
                    })
        return True

    def action_parse_nlp_description(self):
        self.ensure_one()
        txt = (self.nlp_description or '').strip()
        if not txt:
            raise UserError(_('Ingrese una descripción técnica en lenguaje natural antes de interpretar.'))
        low = txt.lower()

        dim_match = re.search(r'(\d+(?:[.,]\d+)?)\s*[x×\*]\s*(\d+(?:[.,]\d+)?)', low)
        if dim_match:
            w_val = float(dim_match.group(1).replace(',', '.'))
            h_val = float(dim_match.group(2).replace(',', '.'))
            if w_val < 25.0:
                w_val *= 1000.0
            if h_val < 25.0:
                h_val *= 1000.0
            self.total_width_mm = round(w_val, 0)
            self.total_height_mm = round(h_val, 0)

        col_match = re.search(r'(\d+)\s*(?:pa[ñn]os?|cuerpos?|columnas?|m[oó]dulos?)', low)
        if col_match:
            self.num_columns = max(1, min(12, int(col_match.group(1))))

        if 'centro amplio' in low or 'central amplio' in low:
            self.symmetry_mode = 'center_wide'
        elif 'laterales amplios' in low:
            self.symmetry_mode = 'sides_wide'
        elif 'asimétrica izquierda' in low or 'asimetrica izquierda' in low:
            self.symmetry_mode = 'asymmetric_left'
        elif 'asimétrica derecha' in low or 'asimetrica derecha' in low:
            self.symmetry_mode = 'asymmetric_right'

        if 'banderola' in low or 'montante superior' in low or 'transom' in low:
            self.has_top_transom = True
            b_mm = re.search(r'(?:banderola|montante|transom)[^\d]{0,15}(\d+(?:[.,]\d+)?)\s*mm', low)
            if b_mm:
                self.top_transom_mode = 'mm'
                self.top_transom_height_mm = float(b_mm.group(1).replace(',', '.'))
            if 'proyectante' in low:
                self.top_cell_type_id = self._get_cell_type_by_code('proyectante')
            else:
                self.top_cell_type_id = self._get_cell_type_by_code('fijo_x')
        elif 'sin banderola' in low:
            self.has_top_transom = False

        if 'zócalo' in low or 'zocalo' in low or 'antepecho' in low or 'kickplate' in low:
            self.has_bottom_sill = True
            z_mm = re.search(r'(?:z[oó]calo|antepecho|kickplate)[^\d]{0,15}(\d+(?:[.,]\d+)?)\s*mm', low)
            if z_mm:
                self.bottom_sill_mode = 'mm'
                self.bottom_sill_height_mm = float(z_mm.group(1).replace(',', '.'))
            if 'ciego' in low or 'alucobond' in low or 'acp' in low:
                self.bottom_cell_type_id = self._get_cell_type_by_code('panel_ciego')
            else:
                self.bottom_cell_type_id = self._get_cell_type_by_code('fijo_x')

        if 'oscilobatiente' in low or 'tilt' in low:
            self.market_region = 'europe_en'
            self.architectural_family = 'european_tilt_turn_combo'
            self.main_cell_type_id = self._get_cell_type_by_code('oscilobatiente_2h' if '2 hojas' in low or 'doble' in low else 'oscilobatiente_1h')
        elif 'elevable' in low or 'lift' in low:
            self.market_region = 'europe_en'
            self.architectural_family = 'sliding_patio_sidelights'
            self.main_cell_type_id = self._get_cell_type_by_code('elevable_2h')
        elif 'plegable' in low or 'acordeón' in low or 'acordeon' in low:
            self.market_region = 'europe_en'
            self.main_cell_type_id = self._get_cell_type_by_code('plegable_4h' if '4' in low else 'plegable_3h')
        elif 'guillotina' in low or 'hung' in low:
            self.market_region = 'north_america_nfrc'
            self.architectural_family = 'american_hung_bay'
            self.main_cell_type_id = self._get_cell_type_by_code('double_hung' if 'doble' in low else 'single_hung')
        elif 'muro cortina' in low or 'fachada' in low or 'curtain' in low:
            self.market_region = 'global_facade'
            self.architectural_family = 'curtain_wall_grid'
            self.main_cell_type_id = self._get_cell_type_by_code('curtain_wall_proj')
        elif 'puerta' in low or 'portal' in low:
            self.architectural_family = 'entrance_door_sidelights'
            self.main_cell_type_id = self._get_cell_type_by_code('puerta_1h')
            self.side_cell_type_id = self._get_cell_type_by_code('fijo_x')
        elif 'corrediza' in low or 'mampara' in low:
            if '4 hojas' in low or '4h' in low:
                self.main_cell_type_id = self._get_cell_type_by_code('corrediza_4h')
            elif '3 hojas' in low or '3h' in low:
                self.main_cell_type_id = self._get_cell_type_by_code('corrediza_3h')
            else:
                self.main_cell_type_id = self._get_cell_type_by_code('corrediza_2h')
            if 'fijos laterales' in low or 'con fijos' in low:
                self.architectural_family = 'sliding_patio_sidelights'
                self.side_cell_type_id = self._get_cell_type_by_code('fijo_x')
        elif 'batiente' in low or 'practicable' in low:
            self.main_cell_type_id = self._get_cell_type_by_code('batiente_2h' if '2 hojas' in low or 'doble' in low else 'batiente_izq')
        elif 'proyectante' in low:
            self.main_cell_type_id = self._get_cell_type_by_code('proyectante')

        self.name = txt[:80].capitalize()
        self.line_ids = self._rebuild_lines_commands()

        if self.save_to_ai_knowledge and 'product.scheme.ai.knowledge' in self.env:
            AIKnow = self.env['product.scheme.ai.knowledge'].sudo()
            payload = json.dumps({
                'market_region': self.market_region,
                'architectural_family': self.architectural_family,
                'total_width_mm': self.total_width_mm,
                'total_height_mm': self.total_height_mm,
                'num_columns': self.num_columns,
                'symmetry_mode': self.symmetry_mode,
                'has_top_transom': self.has_top_transom,
                'has_bottom_sill': self.has_bottom_sill,
            })
            existing_ai = AIKnow.search([('name', '=', self.name)], limit=1)
            if existing_ai:
                existing_ai.write({'learned_recipe_json': payload, 'usage_count': existing_ai.usage_count + 1})
            else:
                AIKnow.create({
                    'name': self.name,
                    'trigger_words': ', '.join(w for w in re.findall(r'[a-záéíóúñ]{4,}', low)[:6]),
                    'learned_recipe_json': payload,
                    'usage_count': 1,
                })

        return True

    def _create_template_record(self):
        self.ensure_one()
        Template = self.env['innova.compound.template']
        code = (self.code or '').strip()
        if not code:
            base_slug = re.sub(r'[^a-z0-9]+', '_', (self.name or 'tpl').lower()).strip('_')[:28] or 'tpl'
            code = f"auto_{base_slug}_{Template.search_count([]) + 1}"
        if Template.search([('code', '=', code)], limit=1):
            code = f"{code}_{Template.search_count([]) + 1}"

        _rows_dict, flat_lines = self._collect_active_spec()
        line_cmds = [
            (0, 0, {
                'sequence': it['sequence'],
                'row_index': it['row_index'],
                'col_index': it['col_index'],
                'width_ratio': it['width_ratio'],
                'height_ratio': it['height_ratio'],
                'cell_type_id': it['cell_type_id'],
                'sub_leaf_count': it['sub_leaf_count'],
                'show_x_symbol': it['show_x_symbol'],
                'glass_product_id': it['glass_product_id'],
            })
            for it in flat_lines
        ]

        return Template.create({
            'name': self.name,
            'code': code,
            'market_region': self.market_region,
            'architectural_family': self.architectural_family,
            'is_auto_generated': True,
            'nlp_source_prompt': (self.nlp_description or '')[:250],
            'default_width_mm': self.total_width_mm,
            'default_height_mm': self.total_height_mm,
            'default_glass_product_id': self.default_glass_product_id.id if self.default_glass_product_id else False,
            'line_ids': line_cmds,
        })

    def action_generate_template(self):
        tpl = self._create_template_record()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Plantilla de Cerramiento Compuesto'),
            'res_model': 'innova.compound.template',
            'res_id': tpl.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_generate_template_and_design(self):
        tpl = self._create_template_record()
        return tpl.action_create_scheme_design()
