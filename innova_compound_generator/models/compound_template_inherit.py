# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _

MARKET_REGION_SELECTION = [
    ('bolivia_latam', 'Bolivia y Sudamérica (L20/L25/L30/Suprema/Módena/PVC)'),
    ('europe_en', 'Europa (Norma EN — Oscilobatiente / Elevable / Plegable)'),
    ('north_america_nfrc', 'Norteamérica (Norma NFRC / AAMA — Hung / Casement)'),
    ('global_facade', 'Fachadas y Muro Cortina Global'),
    ('universal', 'Universal / Multi-Mercado'),
]

ARCHITECTURAL_FAMILY_SELECTION = [
    ('window_transom', '1. Ventana con Banderola Superior (1 a 8 Columnas)'),
    ('window_sill_kickplate', '2. Ventana con Antepecho / Zócalo Inferior'),
    ('sliding_patio_sidelights', '3. Mampara Corrediza de Terraza con Fijos Laterales'),
    ('entrance_door_sidelights', '4. Puerta Principal / Mampara Batiente con Montante y Fijos'),
    ('european_tilt_turn_combo', '5. Cerramiento Europeo Oscilobatiente + Fijos'),
    ('american_hung_bay', '6. Ventana Americana Guillotina / Multi-Cuerpo'),
    ('curtain_wall_grid', '7. Fachada / Muro Cortina Modular M × N'),
    ('custom_matrix', '8. Matriz Libre Personalizada M × N'),
]


def estimate_glass_thickness_from_product(product):
    if not product:
        return 6.0
    txt = f"{product.default_code or ''} {product.name or ''}".upper()
    if '5+5' in txt or '10MM' in txt or '10 MM' in txt:
        return 10.0
    if '4+4' in txt or '8MM' in txt or '8 MM' in txt:
        return 8.0
    if '3+3' in txt or '6MM' in txt or '6 MM' in txt:
        return 6.0
    if 'DVH' in txt:
        return 10.0
    if '4MM' in txt or '4 MM' in txt:
        return 4.0
    return 6.0


def evaluate_compound_engineering_warnings(total_w_mm, total_h_mm, rows_spec, default_thickness_mm=6.0):
    """Evaluate constructive engineering rules:
    1. Minimum manufacturable opening (280x280 mm)
    2. Ergonomic sash width/height limits (1100 mm / 2450 mm)
    3. Single-leaf casement aspect ratio (width > height)
    4. Per-leaf glass weight limit (60 kg hinged/projecting, 85 kg standard sliding)
    5. Low sill safety glass advisory (< 900 mm)
    6. Row width & height ratio normalization check (100.00%)
    """
    warnings = []
    if not rows_spec:
        return warnings

    sorted_r = sorted(rows_spec.keys())
    num_rows = len(sorted_r)
    sum_row_h = sum(float(rows_spec[rk][0].get('height_ratio', 0.0)) for rk in sorted_r if rows_spec[rk])
    if abs(sum_row_h - 100.0) > 0.5:
        warnings.append(
            _('Proporción vertical desbalanceada: la suma de altos de filas es %.2f%% (debe ser 100.00%%). Use "Normalizar Proporciones".')
            % sum_row_h
        )

    for r_idx_pos, rk in enumerate(sorted_r):
        cells = rows_spec[rk]
        if not cells:
            continue
        sum_col_w = sum(float(c.get('width_ratio', 0.0)) for c in cells)
        if abs(sum_col_w - 100.0) > 0.5:
            warnings.append(
                _('Fila %s desbalanceada: la suma de anchos es %.2f%% (debe ser 100.00%%). Use "Normalizar Proporciones".')
                % (rk, sum_col_w)
            )

        row_h_mm = total_h_mm * (float(cells[0].get('height_ratio', 0.0)) / 100.0)
        is_bottom_row = (r_idx_pos == num_rows - 1 and num_rows > 1)

        for c in cells:
            col_idx = c.get('col_index', 1)
            col_w_mm = total_w_mm * (float(c.get('width_ratio', 0.0)) / 100.0)
            leaves = max(1, int(c.get('sub_leaf_count', 1) or 1))
            leaf_w_mm = col_w_mm / leaves
            is_movable = bool(c.get('is_movable_sash', False))
            is_blind = bool(c.get('is_blind_panel', False))
            code = c.get('cell_code', '') or ''
            cname = c.get('cell_name', code)
            dw = float(c.get('deduction_width_mm', 45.0) or 45.0)
            dh = float(c.get('deduction_height_mm', 45.0) or 45.0)
            thick = float(c.get('glass_thickness_mm', default_thickness_mm) or default_thickness_mm)

            # 1. Minimum manufacturable opening check (< 280 mm)
            if col_w_mm < 280.0 or row_h_mm < 280.0:
                warnings.append(
                    _('Vano F%s-C%s (%s) demasiado pequeño (%.0f × %.0f mm < 280 mm): dificulta el armado de perfiles y acristalado.')
                    % (rk, col_idx, cname, col_w_mm, row_h_mm)
                )

            # 2. Ergonomic sash limits for hinged / tilt-turn / projecting / doors
            is_hinged_or_proj = any(k in code for k in ('batiente', 'oscilo', 'proyect', 'awning', 'casement', 'puerta', 'pivot'))
            if is_movable and is_hinged_or_proj:
                if leaf_w_mm > 1100.0:
                    warnings.append(
                        _('Vano F%s-C%s (%s): ancho por hoja de %.0f mm supera el límite ergonómico recomendado (1100 mm). Divida en 2 hojas o cambie a corrediza/elevable.')
                        % (rk, col_idx, cname, leaf_w_mm)
                    )
                if row_h_mm > 2450.0 and 'puerta' not in code:
                    warnings.append(
                        _('Vano F%s-C%s (%s): alto de hoja de %.0f mm supera 2450 mm; se recomienda incorporar banderola superior.')
                        % (rk, col_idx, cname, row_h_mm)
                    )

            # 3. Aspect ratio check on single-leaf casement / tilt-turn / door (width > height causes hinge sag)
            if is_movable and leaves == 1 and any(k in code for k in ('batiente', 'oscilo', 'casement', 'puerta')):
                if leaf_w_mm > row_h_mm:
                    warnings.append(
                        _('Esbeltez en F%s-C%s (%s): el ancho de hoja (%.0f mm) supera el alto (%.0f mm), generando riesgo de descuelgue de bisagras.')
                        % (rk, col_idx, cname, leaf_w_mm, row_h_mm)
                    )

            # 4. Per-leaf glass weight estimation & hardware limit check
            if not is_blind:
                net_w_m = max(0.05, (leaf_w_mm - (dw / leaves)) / 1000.0)
                net_h_m = max(0.05, (row_h_mm - dh) / 1000.0)
                leaf_weight_kg = net_w_m * net_h_m * thick * 2.5
                if is_movable and is_hinged_or_proj and leaf_weight_kg > 60.0:
                    warnings.append(
                        _('Peso de vidrio en F%s-C%s (%s): ~%.1f kg/hoja supera el límite recomendado de 60 kg para herrajes batientes/proyectantes.')
                        % (rk, col_idx, cname, leaf_weight_kg)
                    )
                elif is_movable and 'corrediza' in code and 'elevable' not in code and leaf_weight_kg > 85.0:
                    warnings.append(
                        _('Peso de vidrio en F%s-C%s (%s): ~%.1f kg/hoja supera 85 kg para rodamientos corredizos estándar; evalúe dividir hojas o usar Corrediza Elevable.')
                        % (rk, col_idx, cname, leaf_weight_kg)
                    )

            # 5. Low sill safety glass advisory (< 900 mm)
            if is_bottom_row and not is_blind and row_h_mm < 900.0:
                warnings.append(
                    _('Antepecho/Zócalo inferior en Fila %s (alto %.0f mm < 900 mm): por seguridad normativa especifique vidrio Laminado 4+4 o Templado.')
                    % (rk, row_h_mm)
                )

    return list(dict.fromkeys(warnings))


class InnovaSchemeCellTypeMultimarket(models.Model):
    _inherit = 'innova.scheme.cell.type'

    market_region = fields.Selection(
        MARKET_REGION_SELECTION,
        string='Mercado / Norma',
        default='bolivia_latam',
        required=True,
    )
    typical_series = fields.Char(
        string='Series Típicas de Aplicación',
        help='Ej. L20, L25, Suprema, Probba, Módena, PVC Europeo, NFRC...',
    )

    @api.model
    def _ensure_multimarket_cell_types(self):
        """Idempotently seed 29 international and regional cell typologies."""
        catalog = [
            # Bolivia & South America (14)
            (10, 'Paño Fijo con Cruz (X)', 'fijo_x', 1, False, 45.0, 45.0, True, False, 'cross_single', 'fijo_x', 'bolivia_latam', 'L20, L25, L30, Suprema, Módena, PVC'),
            (12, 'Paño Fijo Panorámico (Sin Cruz)', 'fijo_limpio', 1, False, 45.0, 45.0, False, False, 'none', 'fijo_x', 'bolivia_latam', 'L25, L30, Fachada, Blindex'),
            (20, 'Corrediza 2 Hojas (Cruzada / Encuentro)', 'corrediza_2h', 2, True, 85.0, 85.0, True, False, 'sliding_double', 'corrediza_2h', 'bolivia_latam', 'L20, L25, L30, Suprema, Probba, Módena'),
            (22, 'Corrediza 3 Hojas (3 Rieles)', 'corrediza_3h', 3, True, 110.0, 85.0, True, False, 'sliding_double', 'corrediza_2h', 'bolivia_latam', 'L25 3 Rieles, L30, Suprema, A30 New'),
            (24, 'Corrediza 4 Hojas (Encuentro Central)', 'corrediza_4h', 4, True, 130.0, 85.0, True, False, 'sliding_double', 'corrediza_2h', 'bolivia_latam', 'L25, L30, Suprema, A30 New, PVC'),
            (26, 'Hoja Corrediza Simple (1 Hoja Móvil)', 'corrediza_1h', 1, True, 80.0, 80.0, True, False, 'sliding_right', 'corrediza_1h', 'bolivia_latam', 'L20, L25, Módena'),
            (30, 'Proyectante / Banderola Exterior Superior', 'proyectante', 1, True, 80.0, 80.0, True, False, 'projecting_top', 'proyectante', 'bolivia_latam', 'L25, L30, Suprema, Módena, Muro Cortina'),
            (32, 'Vasistas / Banderola Abatible Inferior', 'vasistas', 1, True, 80.0, 80.0, True, False, 'projecting_bottom', 'proyectante', 'bolivia_latam', 'L25, Módena, Baños / Sótanos'),
            (40, 'Batiente / Practicable 1 Hoja (Izquierda)', 'batiente_izq', 1, True, 85.0, 85.0, True, False, 'casement_left', 'batiente_izq', 'bolivia_latam', 'L25, L30, Suprema, Módena, Herrero'),
            (42, 'Batiente / Practicable 1 Hoja (Derecha)', 'batiente_der', 1, True, 85.0, 85.0, True, False, 'casement_right', 'batiente_der', 'bolivia_latam', 'L25, L30, Suprema, Módena, Herrero'),
            (44, 'Batiente Doble Hoja (2 Hojas)', 'batiente_2h', 2, True, 95.0, 85.0, True, False, 'cross_double', 'batiente_2h', 'bolivia_latam', 'L30, Suprema, A30 New, PVC'),
            (46, 'Puerta Balcón / Mampara Batiente Pesada', 'puerta_1h', 1, True, 95.0, 95.0, True, False, 'casement_left', 'puerta_1h', 'bolivia_latam', 'L30, Suprema, A30 New, Línea Pesada'),
            (48, 'Celosía / Lama Fija Ventilada', 'celosia_fija', 1, False, 50.0, 50.0, False, True, 'blind_panel', 'panel_ciego', 'bolivia_latam', 'L25, L30, Lavandería / Ductos'),
            (50, 'Panel Ciego / Zócalo Aluminio-ACP', 'panel_ciego', 1, False, 0.0, 0.0, False, True, 'blind_panel', 'panel_ciego', 'bolivia_latam', 'Alucobond / Zócalo / Tablero'),

            # Europe EN Standard (8)
            (60, 'Oscilobatiente 1 Hoja Izquierda (EN)', 'oscilobatiente_1h', 1, True, 88.0, 88.0, True, False, 'tilt_turn_left', 'batiente_izq', 'europe_en', 'PVC Europeo / RPT Canal 16'),
            (62, 'Oscilobatiente 1 Hoja Derecha (EN)', 'oscilobatiente_der', 1, True, 88.0, 88.0, True, False, 'tilt_turn_right', 'batiente_der', 'europe_en', 'PVC Europeo / RPT Canal 16'),
            (64, 'Oscilobatiente Doble Hoja (EN)', 'oscilobatiente_2h', 2, True, 98.0, 88.0, True, False, 'cross_double', 'batiente_2h', 'europe_en', 'PVC Europeo / RPT Canal 16'),
            (66, 'Corrediza Elevable 2 Hojas (Lift & Slide EN)', 'elevable_2h', 2, True, 110.0, 110.0, True, False, 'sliding_double', 'corrediza_2h', 'europe_en', 'RPT Elevable / PVC Gran Luz'),
            (68, 'Osciloparalela 2 Hojas (Tilt & Slide EN)', 'osciloparalela', 2, True, 105.0, 105.0, True, False, 'sliding_double', 'corrediza_2h', 'europe_en', 'PVC Canal 16 / RPT'),
            (70, 'Plegable / Acordeón / Libro 3 Hojas (EN)', 'plegable_3h', 3, True, 120.0, 95.0, True, False, 'cross_double', 'batiente_2h', 'europe_en', 'Sistema Plegable / Bi-Fold'),
            (72, 'Plegable / Acordeón / Libro 4 Hojas (EN)', 'plegable_4h', 4, True, 140.0, 95.0, True, False, 'cross_double', 'batiente_2h', 'europe_en', 'Sistema Plegable / Bi-Fold'),
            (74, 'Pivotante Horizontal / Vertical (EN)', 'pivotante', 1, True, 90.0, 90.0, True, False, 'projecting_bottom', 'proyectante', 'europe_en', 'RPT Pivotante / Arquitectura'),

            # North America NFRC / AAMA (5)
            (80, 'Guillotina Simple (Single Hung NFRC)', 'single_hung', 2, True, 75.0, 85.0, True, False, 'projecting_bottom', 'corrediza_2h', 'north_america_nfrc', 'Vinyl / Aluminum Single Hung'),
            (82, 'Guillotina Doble (Double Hung NFRC)', 'double_hung', 2, True, 80.0, 90.0, True, False, 'cross_double', 'corrediza_2h', 'north_america_nfrc', 'Vinyl / Wood Double Hung'),
            (84, 'Awning / Toldo Exterior (NFRC)', 'awning', 1, True, 78.0, 78.0, True, False, 'projecting_top', 'proyectante', 'north_america_nfrc', 'AAMA Awning Window'),
            (86, 'Casement con Manivela (NFRC)', 'casement_crank', 1, True, 82.0, 82.0, True, False, 'casement_right', 'batiente_der', 'north_america_nfrc', 'AAMA Casement Window'),
            (88, 'Picture Window Panorámico (NFRC)', 'picture_window', 1, False, 42.0, 42.0, False, False, 'none', 'fijo_x', 'north_america_nfrc', 'NFRC Fixed Picture'),

            # Global Facades & Curtain Walls (2)
            (90, 'Módulo Muro Cortina con Proyectante Oculto', 'curtain_wall_proj', 1, True, 65.0, 65.0, True, False, 'projecting_top', 'proyectante', 'global_facade', 'Stick / Unitized Curtain Wall'),
            (92, 'Louver / Celosía Arquitectónica Regulable', 'louvre_ajustable', 1, True, 55.0, 55.0, False, True, 'blind_panel', 'panel_ciego', 'global_facade', 'Fachada Ventilada / Brise-Soleil'),
        ]

        for seq, name, code, leaves, mov, dw, dh, sx, blind, svg_st, leg, region, series in catalog:
            existing = self.search([('code', '=', code)], limit=1)
            if existing:
                vals_upd = {}
                if not existing.market_region:
                    vals_upd['market_region'] = region
                if not existing.typical_series:
                    vals_upd['typical_series'] = series
                if vals_upd:
                    existing.write(vals_upd)
            else:
                self.create({
                    'sequence': seq,
                    'name': name,
                    'code': code,
                    'default_sub_leaves': leaves,
                    'is_movable_sash': mov,
                    'deduction_width_mm': dw,
                    'deduction_height_mm': dh,
                    'default_show_x': sx,
                    'is_blind_panel': blind,
                    'svg_symbol_style': svg_st,
                    'legacy_cell_type': leg,
                    'market_region': region,
                    'typical_series': series,
                })
        return True


class InnovaCompoundTemplateMultimarket(models.Model):
    _inherit = 'innova.compound.template'

    market_region = fields.Selection(
        MARKET_REGION_SELECTION,
        string='Mercado / Norma',
        default='bolivia_latam',
    )
    architectural_family = fields.Selection(
        ARCHITECTURAL_FAMILY_SELECTION,
        string='Arquetipo Arquitectónico',
        default='window_transom',
    )
    is_auto_generated = fields.Boolean(
        string='Generada Automáticamente',
        default=False,
        readonly=True,
    )
    nlp_source_prompt = fields.Char(
        string='Descripción Técnica / Prompt Origen',
        readonly=True,
    )
    engineering_warnings = fields.Text(
        string='Alertas Técnicas de Ingeniería',
        compute='_compute_engineering_warnings',
    )
    has_engineering_warnings = fields.Boolean(
        string='Tiene Advertencias Técnicas',
        compute='_compute_engineering_warnings',
    )
    linked_scheme_count = fields.Integer(
        string='Diseños Creados',
        compute='_compute_linked_scheme_count',
    )

    def _compute_linked_scheme_count(self):
        Scheme = self.env['product.scheme.design']
        for rec in self:
            rec.linked_scheme_count = Scheme.search_count([('compound_template_id', '=', rec.id)])

    @api.depends(
        'default_width_mm', 'default_height_mm', 'default_glass_product_id',
        'line_ids', 'line_ids.row_index', 'line_ids.col_index',
        'line_ids.width_ratio', 'line_ids.height_ratio',
        'line_ids.cell_type_id', 'line_ids.sub_leaf_count', 'line_ids.glass_product_id',
    )
    def _compute_engineering_warnings(self):
        for rec in self:
            W = max(300.0, float(rec.default_width_mm or 2400.0))
            H = max(300.0, float(rec.default_height_mm or 1800.0))
            def_thick = estimate_glass_thickness_from_product(rec.default_glass_product_id)
            rows_spec = {}
            for tl in rec.line_ids:
                ct = tl.cell_type_id
                g_prod = tl.glass_product_id or rec.default_glass_product_id
                rows_spec.setdefault(int(tl.row_index or 1), []).append({
                    'col_index': tl.col_index or 1,
                    'width_ratio': tl.width_ratio,
                    'height_ratio': tl.height_ratio,
                    'sub_leaf_count': tl.sub_leaf_count or (ct.default_sub_leaves if ct else 1),
                    'is_movable_sash': ct.is_movable_sash if ct else False,
                    'is_blind_panel': ct.is_blind_panel if ct else False,
                    'deduction_width_mm': ct.deduction_width_mm if ct else 45.0,
                    'deduction_height_mm': ct.deduction_height_mm if ct else 45.0,
                    'glass_thickness_mm': estimate_glass_thickness_from_product(g_prod) if g_prod else def_thick,
                    'cell_code': ct.code if ct else '',
                    'cell_name': ct.name if ct else '',
                })
            warns = evaluate_compound_engineering_warnings(W, H, rows_spec, default_thickness_mm=def_thick)
            rec.has_engineering_warnings = bool(warns)
            rec.engineering_warnings = '\n'.join(f"• {w}" for w in warns) if warns else ''

    def action_create_scheme_design(self):
        self.ensure_one()
        scheme = self.env['product.scheme.design'].create({
            'name': self.name,
            'code': self.code,
            'design_type': 'master',
            'is_available_in_sales': True,
            'is_compound_design': True,
            'auto_sync_geometry': True,
            'compound_template_id': self.id,
            'width_std': self.default_width_mm or 2400.0,
            'height_std': self.default_height_mm or 1800.0,
            'default_glass_product_id': self.default_glass_product_id.id if self.default_glass_product_id else False,
        })
        if hasattr(scheme, 'action_load_compound_preset'):
            scheme.action_load_compound_preset()
        if hasattr(scheme, 'action_recalculate_compound_dimensions'):
            scheme.action_recalculate_compound_dimensions()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Diseño de Ingeniería Compuesto'),
            'res_model': 'product.scheme.design',
            'res_id': scheme.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_view_linked_schemes(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Diseños Instanciados desde Plantilla'),
            'res_model': 'product.scheme.design',
            'view_mode': 'tree,form',
            'domain': [('compound_template_id', '=', self.id)],
        }

    def action_open_template_generator(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Generador Automático de Plantillas Compuestas'),
            'res_model': 'innova.compound.template.generator',
            'view_mode': 'form',
            'target': 'current',
        }

    def action_open_catalog_seeder(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Catálogo Multi-Mercado (60 Plantillas Estandarizadas)'),
            'res_model': 'innova.compound.catalog.seed.wizard',
            'view_mode': 'form',
            'target': 'new',
        }
