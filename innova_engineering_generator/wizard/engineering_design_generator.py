# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import json
import math
import re
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from odoo.addons.innova_pro_enterprise.models.product_scheme import _innova_eval_math
from ..models.engineering_catalog_inherit import (
    MARKET_REGION_SELECTION,
    evaluate_single_design_engineering_checks,
)


def _eval_line_metrics(
    component_type,
    formula,
    multiplier,
    discount,
    joint_type,
    cost_price,
    W,
    H,
    serie_rec,
    leaf_count,
    has_bottom_threshold,
    quotation_qty,
):
    """Evaluate AST formula using exact innova_pro_enterprise variables (W, H, O, GP, PC, FC, HC, BT, JT, Av, Hv)."""
    w = float(W or 1000.0)
    h = float(H or 1000.0)
    leaves = max(1, int(leaf_count or 1))
    overlap = float(serie_rec.overlap_mm if serie_rec else 25.0)
    gp = float(serie_rec.glazing_pocket_depth_mm if serie_rec else 12.0)
    pc = float(serie_rec.perimeter_clearance_mm if serie_rec else 4.0)
    fc = float(serie_rec.floor_clearance_mm if serie_rec else 8.0)
    hc = float(serie_rec.central_meeting_clearance_mm if serie_rec else 4.0)
    bt = 1.0 if has_bottom_threshold else 0.0
    jt = 1.0 if joint_type == 'straight_90' else 0.0
    mult = max(1, int(multiplier or 1))
    qty = max(1, int(quotation_qty or 1))
    real_mult = mult * qty
    disc = float(discount or 0.0)

    av_def = max(10.0, (w / leaves) - (2.0 * gp) - (2.0 * pc))
    hv_def = max(10.0, h - (2.0 * gp) - (2.0 * pc))

    allowed = {
        'math': math,
        'W': w, 'w': w, 'A': w, 'a': w,
        'H': h, 'h': h,
        'O': overlap, 'o': overlap, 'T': overlap,
        'GP': gp, 'PC': pc, 'BT': bt, 'JT': jt, 'FC': fc, 'HC': hc,
        'Av': av_def, 'av': av_def, 'AV': av_def,
        'Hv': hv_def, 'hv': hv_def, 'HV': hv_def,
    }
    f_str = str(formula or '').strip()
    is_glass = (component_type == 'vidrio')

    if not f_str:
        return 0.0, 0.0, 0.0, 0.0

    try:
        if is_glass:
            if '|' in f_str:
                p0, p1 = f_str.split('|', 1)
                p0 = re.sub(r'^\s*[Aa][Vv]\s*=\s*', '', p0.strip())
                p1 = re.sub(r'^\s*[Hh][Vv]\s*=\s*', '', p1.strip())
                cw = max(0.0, _innova_eval_math(p0, allowed) - disc)
                ch = max(0.0, _innova_eval_math(p1, allowed) - disc)
            elif '*' in f_str:
                p0, p1 = f_str.split('*', 1)
                cw = max(0.0, _innova_eval_math(p0.strip(), allowed) - disc)
                ch = max(0.0, _innova_eval_math(p1.strip(), allowed) - disc)
            else:
                base = max(0.0, _innova_eval_math(f_str, allowed) - disc)
                cw, ch = base, base
            calc_val = ((cw * ch) / 1_000_000.0) * real_mult
        elif component_type == 'perfil':
            base = max(0.0, _innova_eval_math(f_str, allowed) - disc)
            cw, ch = base, 0.0
            calc_val = (base / 1000.0) * real_mult
        else:
            base = max(0.0, _innova_eval_math(f_str, allowed) - disc)
            cw, ch = base, 0.0
            calc_val = base * real_mult
    except Exception:
        cw = ch = calc_val = 0.0

    sub_cost = calc_val * float(cost_price or 0.0)
    return round(cw, 1), round(ch, 1), round(calc_val, 3), round(sub_cost, 2)


class InnovaEngineeringDesignGeneratorLine(models.TransientModel):
    _name = 'innova.engineering.design.generator.line'
    _description = 'Línea Editable de Despiece en Generador de Ingeniería'
    _order = 'sequence asc, id asc'

    wizard_id = fields.Many2one(
        'innova.engineering.design.generator',
        string='Asistente',
        required=True,
        ondelete='cascade',
    )
    sequence = fields.Integer(string='Sec.', default=10)
    component_type = fields.Selection([
        ('perfil', 'Perfil / Aluminio'),
        ('vidrio', 'Cristal / Vidrio'),
        ('herraje', 'Herraje / Accesorio'),
        ('operacion', 'Operación / Costo Fijo'),
        ('otro', 'Otros Insumos'),
    ], string='Tipo', default='perfil', required=True)
    piece_id = fields.Many2one('innova.piece', string='Pieza', required=True)
    product_id = fields.Many2one('product.product', string='Insumo / Material', required=True)
    formula = fields.Char(string='Fórmula AST (W/H/GP/PC/O)', required=True, default='W')
    multiplier = fields.Integer(string='Mult.', default=1, required=True)
    discount = fields.Float(string='Desc. (mm)', default=0.0)
    joint_type = fields.Selection([
        ('miter_45', 'Inglete 45°'),
        ('straight_90', 'Testa 90°'),
    ], string='Ensamble', default='miter_45', required=True)
    cost_price = fields.Float(string='Costo Unit.', default=0.0)

    cut_width = fields.Float(string='Corte W (mm)', compute='_compute_line_values', digits=(10, 1))
    cut_height = fields.Float(string='Corte H (mm)', compute='_compute_line_values', digits=(10, 1))
    calculated_value = fields.Float(string='Total (m/m²/Ud)', compute='_compute_line_values', digits=(10, 3))
    subtotal_cost = fields.Float(string='Subtotal Costo', compute='_compute_line_values', digits=(10, 2))

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id and not self.cost_price:
            self.cost_price = self.product_id.standard_price or 0.0

    @api.depends(
        'component_type', 'formula', 'multiplier', 'discount', 'joint_type', 'cost_price',
        'wizard_id.width_std', 'wizard_id.height_std', 'wizard_id.serie_id',
        'wizard_id.leaf_count', 'wizard_id.has_bottom_threshold', 'wizard_id.quotation_qty',
    )
    def _compute_line_values(self):
        for rec in self:
            wiz = rec.wizard_id
            cw, ch, cval, sub = _eval_line_metrics(
                rec.component_type,
                rec.formula,
                rec.multiplier,
                rec.discount,
                rec.joint_type,
                rec.cost_price,
                wiz.width_std,
                wiz.height_std,
                wiz.serie_id,
                wiz.leaf_count,
                wiz.has_bottom_threshold,
                wiz.quotation_qty,
            )
            rec.cut_width = cw
            rec.cut_height = ch
            rec.calculated_value = cval
            rec.subtotal_cost = sub


class InnovaEngineeringDesignGenerator(models.TransientModel):
    _name = 'innova.engineering.design.generator'
    _description = 'Generador Inteligente de Diseños de Ingeniería Multi-Mercado'

    # Step 1: Quick 1-click & Offline Technical NLP Parser
    nlp_description = fields.Text(
        string='Descripción Técnica en Lenguaje Natural',
        placeholder='Ej. Ventana corrediza L25 de 1800x1500 mm de 2 hojas color negro con vidrio templado 6mm...',
    )
    save_to_ai_knowledge = fields.Boolean(
        string='Guardar Patrón en Cerebro IA (product.scheme.ai.knowledge)',
        default=True,
    )

    # Step 2: Engineering Parameters
    name = fields.Char(
        string='Nombre del Diseño de Ingeniería',
        required=True,
        default='Ventana Corrediza L25 2 Hojas',
    )
    code = fields.Char(
        string='Código Técnico (Opcional)',
        help='Si se deja vacío se generará un código único automáticamente.',
    )
    market_region = fields.Selection(
        MARKET_REGION_SELECTION,
        string='Mercado / Norma',
        default='bolivia_latam',
        required=True,
    )
    serie_id = fields.Many2one('product.serie', string='Sistema / Serie', required=True)
    typology_id = fields.Many2one('product.typology', string='Tipología Técnica (Base Opcional)')
    material_type = fields.Selection([
        ('aluminio', 'Aluminio'),
        ('pvc', 'PVC'),
        ('madera', 'Madera'),
    ], string='Material', default='aluminio', required=True)
    innova_color_id = fields.Many2one('innova.color', string='Color Perfil')
    glass_product_id = fields.Many2one('product.product', string='Vidrio Principal')
    glass_thickness_mm = fields.Float(string='Espesor Vidrio (mm)', default=6.0, required=True)

    width_std = fields.Float(string='Ancho (W) mm', default=1500.0, required=True)
    height_std = fields.Float(string='Alto (H) mm', default=1200.0, required=True)
    leaf_count = fields.Integer(string='Cantidad de Hojas', default=2, required=True)
    opening_type = fields.Selection([
        ('fijo', 'Paño Fijo'),
        ('corrediza', 'Corrediza'),
        ('batiente', 'Batiente'),
        ('proyectante', 'Proyectante'),
        ('guillotina', 'Guillotina'),
        ('techo', 'Techo / Fijo'),
    ], string='Tipo de Apertura', default='corrediza', required=True)
    opening_dir = fields.Selection([
        ('none', 'Fijo (Sin apertura)'),
        ('left', 'Abre hacia Izquierda'),
        ('right', 'Abre hacia Derecha'),
        ('both', 'Apertura Doble / Encontrada'),
        ('top', 'Proyectante Superior'),
        ('bottom', 'Proyectante Inferior (Ventiluz)'),
        ('slide_right', 'Fijo Izq - Corre a Der (O-X)'),
        ('slide_left', 'Fijo Der - Corre a Izq (X-O)'),
        ('slide_center', 'Centro Móvil (O-X-X-O)'),
        ('slide_sides', 'Lados Móviles (X-O-O-X)'),
        ('slide_all', 'Todas Móviles (X-X...)'),
    ], string='Dirección de Apertura', default='slide_all', required=True)
    has_bottom_threshold = fields.Boolean(string='Tiene Umbral Inferior (Ventana)', default=True)
    quotation_qty = fields.Integer(string='Cantidad Referencial', default=1, required=True)
    margin_percent = fields.Float(string='Margen Utilidad Sugerido (%)', default=30.0)
    enable_in_sales = fields.Boolean(string='Habilitar Inmediatamente en Ventas', default=True)

    # Step 3: Editable Parametric Breakdown Lines
    line_ids = fields.One2many(
        'innova.engineering.design.generator.line',
        'wizard_id',
        string='Despiece Paramétrico (Fórmulas AST)',
    )

    # Right Panel: Live 2D SVG Vector Preview, Warnings & Financial/Material KPIs
    live_svg_preview = fields.Html(
        string='Plano Técnico 2D en Vivo',
        compute='_compute_live_engineering_preview',
        sanitize=False,
    )
    has_engineering_warnings = fields.Boolean(
        string='Alertas de Ingeniería',
        compute='_compute_live_engineering_preview',
    )
    engineering_warnings = fields.Text(
        string='Validaciones Constructivas',
        compute='_compute_live_engineering_preview',
    )

    kpi_glass_m2 = fields.Float(string='Superficie Vidrio (m²)', compute='_compute_live_engineering_preview', digits=(10, 2))
    kpi_glass_weight_kg = fields.Float(string='Peso Vidrio Total (kg)', compute='_compute_live_engineering_preview', digits=(10, 1))
    kpi_profile_meters = fields.Float(string='Perfiles Lineales (m)', compute='_compute_live_engineering_preview', digits=(10, 2))
    kpi_estimated_bars = fields.Float(string='Barras 6m Est.', compute='_compute_live_engineering_preview', digits=(10, 2))
    kpi_material_cost = fields.Float(string='Costo Materiales', compute='_compute_live_engineering_preview', digits=(10, 2))
    kpi_suggested_price = fields.Float(string='Precio Sugerido Unit.', compute='_compute_live_engineering_preview', digits=(10, 2))

    @api.constrains('width_std', 'height_std', 'leaf_count', 'glass_thickness_mm')
    def _check_engineering_bounds(self):
        for rec in self:
            if rec.width_std < 250.0 or rec.width_std > 12000.0:
                raise ValidationError(_('El Ancho (W) debe estar entre 250 mm y 12,000 mm.'))
            if rec.height_std < 250.0 or rec.height_std > 12000.0:
                raise ValidationError(_('El Alto (H) debe estar entre 250 mm y 12,000 mm.'))
            if rec.leaf_count < 1 or rec.leaf_count > 12:
                raise ValidationError(_('La cantidad de hojas debe estar entre 1 y 12.'))
            if rec.glass_thickness_mm < 0.0 or rec.glass_thickness_mm > 60.0:
                raise ValidationError(_('El espesor de vidrio debe estar entre 0 mm y 60 mm.'))

    @api.model
    def _ensure_default_products(self):
        """Find or create minimal fallback products for profile, glass, and hardware so recipes always work out-of-the-box."""
        Product = self.env['product.product'].sudo()
        prof = Product.search(['|', ('default_code', 'ilike', 'PERF-'), ('name', 'ilike', 'Perfil')], limit=1)
        if not prof:
            prof = Product.create({
                'name': 'Perfil Aluminio Base (m)',
                'default_code': 'PERF-GEN-01',
                'type': 'product',
                'standard_price': 18.0,
                'list_price': 28.0,
            })
        glass = Product.search(['|', ('default_code', 'ilike', 'VID-'), ('name', 'ilike', 'Vidrio')], limit=1)
        if not glass:
            glass = Product.create({
                'name': 'Vidrio Flotado / Templado 6mm (m²)',
                'default_code': 'VID-GEN-6MM',
                'type': 'product',
                'standard_price': 65.0,
                'list_price': 95.0,
            })
        hw = Product.search(['|', ('default_code', 'ilike', 'HERR-'), ('name', 'ilike', 'Herraje')], limit=1)
        if not hw:
            hw = Product.create({
                'name': 'Kit Herrajes / Accesorios Estándar',
                'default_code': 'HERR-GEN-01',
                'type': 'product',
                'standard_price': 35.0,
                'list_price': 55.0,
            })
        return prof, glass, hw

    @api.model
    def _get_or_create_piece(self, piece_name):
        Piece = self.env['innova.piece'].sudo()
        p = Piece.search([('name', '=ilike', piece_name)], limit=1)
        if not p:
            p = Piece.create({'name': piece_name})
        return p

    @api.model
    def default_get(self, fields_list):
        self.env['product.scheme.design'].sudo()._ensure_multimarket_engineering_catalog()
        res = super().default_get(fields_list)
        serie_l25 = self.env['product.serie'].sudo().search([('code', '=', 'L25')], limit=1) or self.env['product.serie'].sudo().search([], limit=1)
        _prof, glass, _hw = self._ensure_default_products()
        if serie_l25:
            res.setdefault('serie_id', serie_l25.id)
        if glass:
            res.setdefault('glass_product_id', glass.id)

        if 'line_ids' in fields_list and not res.get('line_ids'):
            dummy = self.new(res)
            res['line_ids'] = dummy._build_parametric_recipe_commands()
        return res

    def _build_parametric_recipe_commands(self):
        """Generate AST parametric recipe lines tailored to opening_type, leaf_count, has_bottom_threshold, and serie."""
        self.ensure_one()
        if self.typology_id and self.typology_id.line_ids:
            cmds = [(5, 0, 0)]
            for seq_i, tl in enumerate(self.typology_id.line_ids, start=1):
                prod = self.glass_product_id if (tl.component_type == 'vidrio' and self.glass_product_id) else tl.product_id
                cmds.append((0, 0, {
                    'sequence': seq_i * 10,
                    'component_type': tl.component_type,
                    'piece_id': tl.piece_id.id,
                    'product_id': prod.id,
                    'formula': tl.formula or 'W',
                    'multiplier': tl.multiplier or 1,
                    'discount': tl.discount or 0.0,
                    'joint_type': tl.joint_type or 'miter_45',
                    'cost_price': prod.standard_price or 0.0,
                }))
            return cmds

        prof, def_glass, hw = self._ensure_default_products()
        glass_prod = self.glass_product_id or def_glass
        otype = self.opening_type or 'corrediza'
        leaves = max(1, int(self.leaf_count or 1))
        has_thresh = bool(self.has_bottom_threshold)

        rows = []
        # 1. Outer frame
        rows.append(('perfil', 'Marco Superior (Cabezal)', prof, 'W', 1, 0.0, 'miter_45'))
        if has_thresh:
            rows.append(('perfil', 'Marco Inferior (Riel / Umbral)', prof, 'W', 1, 0.0, 'miter_45'))
        rows.append(('perfil', 'Jamba Lateral Marco', prof, 'H', 2, 0.0, 'miter_45'))

        # 2. Movable sashes & glass formulas by opening type
        if otype == 'fijo':
            rows.append(('perfil', 'Junquillo / Contravidrio', prof, 'W + H', 2, 20.0, 'straight_90'))
            rows.append(('vidrio', 'Paño de Vidrio', glass_prod, 'W - 2*GP - 2*PC | H - 2*GP - 2*PC', 1, 0.0, 'straight_90'))
        elif otype == 'corrediza':
            if leaves == 2:
                w_leaf_expr = '(W + O) / 2'
            elif leaves == 3:
                w_leaf_expr = '(W + 2*O) / 3'
            elif leaves >= 4:
                w_leaf_expr = '(W + 2*O) / 4'
            else:
                w_leaf_expr = 'W - 40'
            rows.append(('perfil', 'Zócalo / Cabezal de Hoja', prof, w_leaf_expr, leaves * 2, 0.0, 'straight_90'))
            rows.append(('perfil', 'Parante Lateral de Hoja', prof, 'H - 65', leaves * 2, 0.0, 'straight_90'))
            rows.append(('vidrio', 'Paño de Vidrio', glass_prod, f'({w_leaf_expr}) - 2*GP - 2*PC | H - 65 - 2*GP - 2*PC', leaves, 0.0, 'straight_90'))
            rows.append(('herraje', 'Kit de Herrajes y Rodamientos', hw, '1', leaves, 0.0, 'straight_90'))
        elif otype in ('batiente', 'proyectante'):
            w_leaf_expr = 'W - 50' if leaves == 1 else f'(W - 60) / {leaves}'
            h_leaf_expr = 'H - 50' if has_thresh else 'H - 35 - FC'
            rows.append(('perfil', 'Zócalo / Cabezal de Hoja', prof, w_leaf_expr, leaves * 2, 0.0, 'miter_45'))
            rows.append(('perfil', 'Parante Lateral de Hoja', prof, h_leaf_expr, leaves * 2, 0.0, 'miter_45'))
            rows.append(('vidrio', 'Paño de Vidrio', glass_prod, f'({w_leaf_expr}) - 2*GP - 2*PC | ({h_leaf_expr}) - 2*GP - 2*PC', leaves, 0.0, 'straight_90'))
            rows.append(('herraje', 'Kit de Herrajes y Rodamientos', hw, '1', leaves, 0.0, 'straight_90'))
        elif otype == 'guillotina':
            rows.append(('perfil', 'Zócalo / Cabezal de Hoja', prof, 'W - 60', 4, 0.0, 'straight_90'))
            rows.append(('perfil', 'Parante Lateral de Hoja', prof, '(H + O) / 2', 4, 0.0, 'straight_90'))
            rows.append(('vidrio', 'Paño de Vidrio', glass_prod, 'W - 60 - 2*GP - 2*PC | ((H + O)/2) - 2*GP - 2*PC', 2, 0.0, 'straight_90'))
            rows.append(('herraje', 'Kit de Herrajes y Rodamientos', hw, '1', 2, 0.0, 'straight_90'))
        else:
            rows.append(('vidrio', 'Paño de Vidrio', glass_prod, 'W - 2*GP - 2*PC | H - 2*GP - 2*PC', 1, 0.0, 'straight_90'))

        cmds = [(5, 0, 0)]
        for idx, (ctype, pname, prod, form, mult, disc, jtype) in enumerate(rows, start=1):
            piece = self._get_or_create_piece(pname)
            cmds.append((0, 0, {
                'sequence': idx * 10,
                'component_type': ctype,
                'piece_id': piece.id,
                'product_id': prod.id,
                'formula': form,
                'multiplier': mult,
                'discount': disc,
                'joint_type': jtype,
                'cost_price': prod.standard_price or 0.0,
            }))
        return cmds

    @api.onchange('typology_id')
    def _onchange_typology_id(self):
        if self.typology_id:
            self.leaf_count = self.typology_id.leaf_count or 1
            self.opening_type = self.typology_id.opening_type or 'fijo'
            self.opening_dir = self.typology_id.opening_dir or 'none'
            self.has_bottom_threshold = self.typology_id.has_bottom_threshold
            if self.typology_id.serie_id:
                self.serie_id = self.typology_id.serie_id
            if self.typology_id.market_region:
                self.market_region = self.typology_id.market_region
            self.line_ids = self._build_parametric_recipe_commands()

    @api.onchange('serie_id')
    def _onchange_serie_id(self):
        if self.serie_id:
            if self.serie_id.material_family in ('aluminio', 'pvc', 'madera'):
                self.material_type = self.serie_id.material_family
            if self.serie_id.market_region:
                self.market_region = self.serie_id.market_region
            self.line_ids = self._build_parametric_recipe_commands()

    @api.onchange('opening_type', 'leaf_count', 'has_bottom_threshold', 'glass_product_id')
    def _onchange_geometry_rebuild_recipe(self):
        self.line_ids = self._build_parametric_recipe_commands()

    def action_rebuild_recipe(self):
        for rec in self:
            rec.line_ids = rec._build_parametric_recipe_commands()
        return True

    @api.depends(
        'serie_id', 'material_type', 'innova_color_id', 'glass_product_id', 'glass_thickness_mm',
        'width_std', 'height_std', 'leaf_count', 'opening_type', 'opening_dir',
        'has_bottom_threshold', 'quotation_qty', 'margin_percent',
        'line_ids', 'line_ids.component_type', 'line_ids.formula', 'line_ids.multiplier',
        'line_ids.discount', 'line_ids.joint_type', 'line_ids.cost_price',
    )
    def _compute_live_engineering_preview(self):
        SchemeModel = self.env['product.scheme.design']
        for rec in self:
            W = max(250.0, float(rec.width_std or 1500.0))
            H = max(250.0, float(rec.height_std or 1200.0))
            leaves = max(1, int(rec.leaf_count or 1))
            thick = float(rec.glass_thickness_mm or 6.0)
            qty = max(1, int(rec.quotation_qty or 1))

            # Render native 2D CAD SVG using virtual ProductSchemeDesign record
            virtual_scheme = SchemeModel.new({
                'name': rec.name or 'Vista Previa',
                'serie_id': rec.serie_id.id if rec.serie_id else False,
                'material_type': rec.material_type or 'aluminio',
                'innova_color_id': rec.innova_color_id.id if rec.innova_color_id else False,
                'width_std': W,
                'height_std': H,
                'leaf_count': leaves,
                'opening_type': rec.opening_type or 'fijo',
                'opening_dir': rec.opening_dir or 'none',
                'has_bottom_threshold': rec.has_bottom_threshold,
            })
            virtual_scheme._compute_technical_svg()
            rec.live_svg_preview = virtual_scheme.technical_svg

            # Compute KPIs from editable lines
            tot_glass_m2 = 0.0
            tot_prof_m = 0.0
            tot_mat_cost = 0.0
            lines_spec = []
            for ln in rec.line_ids:
                cw, ch, cval, sub = _eval_line_metrics(
                    ln.component_type, ln.formula, ln.multiplier, ln.discount,
                    ln.joint_type, ln.cost_price, W, H, rec.serie_id,
                    leaves, rec.has_bottom_threshold, qty,
                )
                if ln.component_type == 'vidrio':
                    tot_glass_m2 += cval
                elif ln.component_type == 'perfil':
                    tot_prof_m += cval
                tot_mat_cost += sub
                lines_spec.append({'component_type': ln.component_type})

            tot_glass_kg = tot_glass_m2 * thick * 2.5
            bar_m = (float(rec.serie_id.bar_length_mm or 6000.0) / 1000.0) if rec.serie_id else 6.0
            est_bars = tot_prof_m / bar_m if bar_m > 0 else 0.0
            unit_cost = tot_mat_cost / qty
            margin_factor = 1.0 + (float(rec.margin_percent or 0.0) / 100.0)
            sug_price = unit_cost * margin_factor

            rec.kpi_glass_m2 = round(tot_glass_m2, 2)
            rec.kpi_glass_weight_kg = round(tot_glass_kg, 1)
            rec.kpi_profile_meters = round(tot_prof_m, 2)
            rec.kpi_estimated_bars = round(est_bars, 2)
            rec.kpi_material_cost = round(tot_mat_cost, 2)
            rec.kpi_suggested_price = round(sug_price, 2)

            warns = evaluate_single_design_engineering_checks(
                rec.serie_id, W, H, leaves, rec.opening_type, thick, lines_spec
            )
            rec.has_engineering_warnings = bool(warns)
            rec.engineering_warnings = '\n'.join(f"• {w}" for w in warns) if warns else ''

    # --- Quick 1-Click Presets (Step 1) ---
    def _apply_quick_design_preset(self, serie_code, region, mat, otype, odir, leaves, thresh, w, h, title):
        self.ensure_one()
        Serie = self.env['product.serie'].sudo()
        s_rec = Serie.search([('code', '=', serie_code)], limit=1) or Serie.search([], limit=1)
        self.market_region = region
        if s_rec:
            self.serie_id = s_rec.id
        self.material_type = mat
        self.opening_type = otype
        self.opening_dir = odir
        self.leaf_count = leaves
        self.has_bottom_threshold = thresh
        self.width_std = w
        self.height_std = h
        self.name = title
        self.typology_id = False
        self.line_ids = self._build_parametric_recipe_commands()
        return True

    def action_preset_l25_corrediza_2h(self):
        return self._apply_quick_design_preset(
            'L25', 'bolivia_latam', 'aluminio', 'corrediza', 'slide_all', 2, True, 1500.0, 1200.0,
            'Ventana Corrediza L25 2 Hojas',
        )

    def action_preset_suprema_mampara_4h(self):
        return self._apply_quick_design_preset(
            'SUP', 'bolivia_latam', 'aluminio', 'corrediza', 'slide_center', 4, True, 3600.0, 2200.0,
            'Mampara Suprema Corrediza 4 Hojas Encuentro Central',
        )

    def action_preset_l30_puerta_batiente(self):
        return self._apply_quick_design_preset(
            'L30', 'bolivia_latam', 'aluminio', 'batiente', 'left', 1, False, 950.0, 2150.0,
            'Puerta Batiente L30 1 Hoja (Sin Umbral)',
        )

    def action_preset_eu_oscilobatiente(self):
        return self._apply_quick_design_preset(
            'PVC-C16-70', 'europe_en', 'pvc', 'batiente', 'right', 1, True, 1000.0, 1400.0,
            'Ventana Oscilobatiente Europea PVC Canal 16',
        )

    def action_preset_na_double_hung(self):
        return self._apply_quick_design_preset(
            'NA-VINYL', 'north_america_nfrc', 'pvc', 'guillotina', 'both', 2, True, 950.0, 1550.0,
            'Ventana Guillotina Doble (Double Hung NFRC)',
        )

    def action_parse_nlp_description(self):
        """Offline semantic NLP parser extracting dimensions, series, opening, leaves, color, glass thickness & qty."""
        self.ensure_one()
        txt = (self.nlp_description or '').strip()
        if not txt:
            raise UserError(_('Ingrese una descripción técnica antes de interpretar.'))
        low = txt.lower()

        # 1. Dimensions (e.g. 1800x1500 or 1.80 x 1.50 m)
        dim_match = re.search(r'(\d+(?:[.,]\d+)?)\s*[x×\*]\s*(\d+(?:[.,]\d+)?)', low)
        if dim_match:
            w_val = float(dim_match.group(1).replace(',', '.'))
            h_val = float(dim_match.group(2).replace(',', '.'))
            if w_val < 25.0:
                w_val *= 1000.0
            if h_val < 25.0:
                h_val *= 1000.0
            self.width_std = round(w_val, 0)
            self.height_std = round(h_val, 0)

        # 2. Quantity ("5 unidades", "3 ventanas")
        qty_match = re.search(r'(\d+)\s*(?:unidades|ventanas|puertas|mamparas|piezas)', low)
        if qty_match:
            self.quotation_qty = max(1, int(qty_match.group(1)))

        # 3. Leaf count ("2 hojas", "4 hojas", "3 rieles")
        leaf_match = re.search(r'(\d+)\s*(?:hojas?|rieles?)', low)
        if leaf_match:
            self.leaf_count = max(1, min(12, int(leaf_match.group(1))))

        # 4. Series detection
        Serie = self.env['product.serie'].sudo()
        serie_map = [
            ('l20', 'L20'), ('linea 20', 'L20'), ('línea 20', 'L20'),
            ('l25', 'L25'), ('linea 25', 'L25'), ('línea 25', 'L25'),
            ('l30', 'L30'), ('linea 30', 'L30'), ('línea 30', 'L30'),
            ('suprema', 'SUP'),
            ('probba', 'PRB'),
            ('modena', 'MOD'), ('módena', 'MOD'),
            ('herrero', 'HER'),
            ('a30', 'A30'),
            ('elevable', 'RPT-LIFT'),
            ('rpt', 'RPT-65'),
            ('canal 16', 'PVC-C16-70'),
            ('pvc', 'PVC-60'),
            ('muro cortina', 'CW-STICK-50'),
            ('storefront', 'SF-100'),
        ]
        for token, scode in serie_map:
            if token in low:
                s_rec = Serie.search([('code', '=', scode)], limit=1)
                if s_rec:
                    self.serie_id = s_rec.id
                    if s_rec.material_family in ('aluminio', 'pvc', 'madera'):
                        self.material_type = s_rec.material_family
                    if s_rec.market_region:
                        self.market_region = s_rec.market_region
                    break

        # 5. Opening type & threshold
        if 'puerta' in low or 'balcón' in low or 'balcon' in low:
            self.opening_type = 'batiente'
            self.has_bottom_threshold = False
            self.opening_dir = 'both' if self.leaf_count >= 2 else 'left'
        elif 'corrediza' in low or 'mampara' in low:
            self.opening_type = 'corrediza'
            self.has_bottom_threshold = True
            if self.leaf_count < 2:
                self.leaf_count = 2
            self.opening_dir = 'slide_center' if self.leaf_count >= 4 else 'slide_all'
        elif 'oscilobatiente' in low or 'batiente' in low or 'practicable' in low:
            self.opening_type = 'batiente'
            self.has_bottom_threshold = True
            self.opening_dir = 'both' if self.leaf_count >= 2 else 'right'
        elif 'proyectante' in low or 'banderola' in low:
            self.opening_type = 'proyectante'
            self.leaf_count = 1
            self.opening_dir = 'top'
        elif 'guillotina' in low or 'hung' in low:
            self.opening_type = 'guillotina'
            self.leaf_count = 2
            self.opening_dir = 'both'
        elif 'fijo' in low or 'paño fijo' in low:
            self.opening_type = 'fijo'
            self.leaf_count = 1
            self.opening_dir = 'none'

        # 6. Glass thickness ("4mm", "6mm", "8mm", "10mm", "4+4", "dvh")
        if '4+4' in low or '8mm' in low or '8 mm' in low:
            self.glass_thickness_mm = 8.0
        elif '5+5' in low or '10mm' in low or '10 mm' in low:
            self.glass_thickness_mm = 10.0
        elif 'dvh' in low:
            self.glass_thickness_mm = 10.0
        elif '6mm' in low or '6 mm' in low:
            self.glass_thickness_mm = 6.0
        elif '4mm' in low or '4 mm' in low:
            self.glass_thickness_mm = 4.0

        # 7. Color matching
        Color = self.env['innova.color'].sudo()
        for cname in ('negro', 'bronce', 'blanco', 'natural', 'madera', 'champagne', 'gris'):
            if cname in low:
                col_rec = Color.search([('name', 'ilike', cname)], limit=1)
                if col_rec:
                    self.innova_color_id = col_rec.id
                    break

        self.name = txt[:80].capitalize()
        self.typology_id = False
        self.line_ids = self._build_parametric_recipe_commands()

        if self.save_to_ai_knowledge and 'product.scheme.ai.knowledge' in self.env:
            AIKnow = self.env['product.scheme.ai.knowledge'].sudo()
            payload = json.dumps({
                'serie_code': self.serie_id.code if self.serie_id else '',
                'width_std': self.width_std,
                'height_std': self.height_std,
                'leaf_count': self.leaf_count,
                'opening_type': self.opening_type,
                'glass_thickness_mm': self.glass_thickness_mm,
            })
            existing_ai = AIKnow.search([('name', '=', self.name)], limit=1)
            if existing_ai:
                existing_ai.write({'learned_recipe_json': payload, 'usage_count': existing_ai.usage_count + 1})
            else:
                AIKnow.create({
                    'name': self.name,
                    'trigger_words': ', '.join(w for w in re.findall(r'[a-záéíóúñ0-9]{3,}', low)[:6]),
                    'typology_id': self.typology_id.id if self.typology_id else False,
                    'learned_recipe_json': payload,
                    'usage_count': 1,
                })
        return True

    def _create_scheme_design_record(self):
        self.ensure_one()
        Scheme = self.env['product.scheme.design']
        code = (self.code or '').strip()
        if not code:
            s_tok = (self.serie_id.code or 'ING').upper() if self.serie_id else 'ING'
            code = f"{s_tok}-{int(self.width_std)}x{int(self.height_std)}-{Scheme.search_count([]) + 1}"

        line_cmds = [
            (0, 0, {
                'component_type': ln.component_type,
                'piece_id': ln.piece_id.id,
                'product_id': ln.product_id.id,
                'formula': ln.formula,
                'multiplier': ln.multiplier,
                'discount': ln.discount,
                'joint_type': ln.joint_type,
                'cost_price': ln.cost_price,
                'glass_thickness_mm': self.glass_thickness_mm if ln.component_type == 'vidrio' else 4.0,
            })
            for ln in self.line_ids
        ]

        design = Scheme.create({
            'name': self.name,
            'code': code,
            'design_type': 'master',
            'is_sale_variant': False,
            'is_available_in_sales': bool(self.enable_in_sales),
            'market_region': self.market_region,
            'is_auto_generated': True,
            'nlp_source_prompt': (self.nlp_description or '')[:250],
            'serie_id': self.serie_id.id if self.serie_id else False,
            'typology_id': self.typology_id.id if self.typology_id else False,
            'material_type': self.material_type,
            'innova_color_id': self.innova_color_id.id if self.innova_color_id else False,
            'width_std': self.width_std,
            'height_std': self.height_std,
            'leaf_count': self.leaf_count,
            'opening_type': self.opening_type,
            'opening_dir': self.opening_dir,
            'has_bottom_threshold': self.has_bottom_threshold,
            'quotation_qty': self.quotation_qty,
            'margin_percent': self.margin_percent,
            'line_ids': line_cmds,
        })
        if hasattr(design, 'action_recalculate'):
            design.with_context(innova_preserve_multipliers=True).action_recalculate()
        if self.enable_in_sales and hasattr(design, 'action_enable_for_sales'):
            design.action_enable_for_sales()
        return design

    def action_generate_design(self):
        design = self._create_scheme_design_record()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Diseño de Ingeniería (540 Innova)'),
            'res_model': 'product.scheme.design',
            'res_id': design.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_generate_design_and_quotation(self):
        design = self._create_scheme_design_record()
        if hasattr(design, 'action_generate_quotation'):
            return design.action_generate_quotation()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Diseño de Ingeniería (540 Innova)'),
            'res_model': 'product.scheme.design',
            'res_id': design.id,
            'view_mode': 'form',
            'target': 'current',
        }
