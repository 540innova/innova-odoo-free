# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import math
from odoo import api, fields, models, _


class ProductSchemeLineComplementTag(models.Model):
    _inherit = 'product.scheme.line'

    is_auto_complement = fields.Boolean(
        string='Complemento Automático OP 2.1',
        default=False,
    )
    complement_category = fields.Selection([
        ('none', 'Receta Base'),
        ('glazing_bead', 'Contravidrio / Burlete Auto'),
        ('trim', 'Tapajuntas'),
        ('subframe', 'Premarco / Anclajes'),
        ('mosquito', 'Mosquitero'),
        ('divided_light', 'Vidrio Repartido'),
        ('roller_shutter', 'Cortina de Enrollar'),
    ], string='Origen Complemento', default='none')


class ProductSchemeDesignOpComplements(models.Model):
    _inherit = 'product.scheme.design'

    # 1. Automatic Glazing Bead & Gasket Selection
    auto_glazing_beads = fields.Boolean(
        string='Selección Automática Junquillo y Burlete (U/Cuña)',
        default=False,
    )
    bead_edge_style = fields.Selection([
        ('recto', 'Borde Recto'),
        ('curvo', 'Borde Curvo'),
    ], string='Borde Contravidrio', default='recto')
    effective_glass_thickness_mm = fields.Float(
        string='Espesor Paño / DVH (mm)',
        default=6.0,
        digits=(6, 1),
    )
    required_wedge_mm = fields.Float(
        string='Cuña Interna Calculada (mm)',
        compute='_compute_glazing_wedge_mm',
        digits=(6, 1),
    )
    applied_glazing_rule_id = fields.Many2one(
        'innova.glazing.bead.rule',
        string='Regla Junquillo/Burlete Aplicada',
        readonly=True,
    )

    # 2. Perimeter Complements: Trims (Tapajuntas), Subframe (Premarco), Anchors & Mosquito Screen
    trim_mode = fields.Selection([
        ('none', 'SIN Tapajuntas'),
        ('full', 'Entero (4 Lados — Inglete 45° Normal I)'),
        ('arch', 'En Arco (3 Lados Sin Umbral — Puertas)'),
        ('top_bottom', 'Superior e Inferior'),
        ('sides', 'Laterales Izquierdo y Derecho'),
        ('inverted_e', 'Corte 45° Invertido (E) — Conjunto Acoplado'),
    ], string='Tapajuntas Perimetral', default='none', required=True)
    trim_profile_id = fields.Many2one('product.product', string='Perfil Tapajuntas (m)')

    subframe_mode = fields.Selection([
        ('none', 'SIN Premarco'),
        ('full', 'Premarco Entero (4 Lados)'),
        ('arch', 'Premarco en Arco (Sin Umbral)'),
    ], string='Premarco Perimetral', default='none', required=True)
    subframe_profile_id = fields.Many2one('product.product', string='Perfil Premarco (m)')

    use_direct_anchors = fields.Boolean(
        string='Incluir Anclajes Directos a Muro',
        default=False,
        help='Excluyente con Premarco según regla OP 2.1: al activar Premarco se desactivan anclajes directos.',
    )
    anchor_product_id = fields.Many2one('product.product', string='Anclaje / Grapa / Taco')

    mosquito_mode = fields.Selection([
        ('none', 'SIN Mosquitero'),
        ('fixed_cavity', 'Fijo en Cava del Marco SIN(c/TelaMosq)'),
        ('fixed_frame', 'Bastidor Fijo Atornillado'),
        ('sliding_1leaf', 'Corredizo 1 Hoja sobre Guía'),
        ('sliding_2leaves', 'Corredizo 2 Hojas sobre Guía'),
    ], string='Mosquitero', default='none', required=True)

    # 3. Special OP 2.1 Typologies: Trapezoid, Divided Light (Vidrio Repartido) & Roller Shutter
    quadrilateral_shape = fields.Selection([
        ('rectangle', 'Rectángulo Estándar'),
        ('trapezoid', 'Paño Fijo Trapezoidal (Dintel Inclinado)'),
    ], string='Cuadrilátero', default='rectangle', required=True)
    trapezoid_left_height_mm = fields.Float(string='Altura Izquierda H1 (mm)', default=1000.0, digits=(10, 1))
    trapezoid_right_height_mm = fields.Float(string='Altura Derecha H2 (mm)', default=1400.0, digits=(10, 1))
    trapezoid_lintel_length_mm = fields.Float(
        string='Largo Dintel Inclinado (mm)',
        compute='_compute_trapezoid_geometry',
        digits=(10, 1),
    )
    trapezoid_cut_angles_txt = fields.Char(
        string='Ángulos de Corte Trapecio',
        compute='_compute_trapezoid_geometry',
    )
    trapezoid_glass_area_m2 = fields.Float(
        string='Área Cristal Trapezoidal (m²)',
        compute='_compute_trapezoid_geometry',
        digits=(10, 3),
    )

    divided_light_mode = fields.Selection([
        ('none', 'SIN Vidrio Repartido'),
        ('equal', 'Trama Igual (H × V)'),
        ('alternating', 'Trama Alterna (3 / 5 / 7 Módulos)'),
    ], string='Vidrio Repartido', default='none', required=True)
    divided_cols = fields.Integer(string='Columnas Repartido (H)', default=2)
    divided_rows = fields.Integer(string='Filas Repartido (V)', default=3)
    divided_light_profile_id = fields.Many2one('product.product', string='Perfil Divisor Vidrio Repartido')

    has_roller_shutter = fields.Boolean(string='Incluir Cortina de Enrollar Integrada', default=False)
    roller_slat_height_mm = fields.Float(string='Paso Tablilla Cortina (mm)', default=45.0, digits=(6, 1))

    @api.onchange('subframe_mode')
    def _onchange_subframe_mode_exclude_anchors(self):
        if self.subframe_mode != 'none':
            self.use_direct_anchors = False

    @api.onchange('use_direct_anchors')
    def _onchange_use_direct_anchors_exclude_subframe(self):
        if self.use_direct_anchors and self.subframe_mode != 'none':
            self.subframe_mode = 'none'

    @api.depends('serie_id', 'serie_id.glazing_channel_depth_mm', 'serie_id.compressed_gasket_thickness_mm', 'effective_glass_thickness_mm')
    def _compute_glazing_wedge_mm(self):
        for rec in self:
            ee = float(rec.serie_id.glazing_channel_depth_mm if rec.serie_id else 20.0)
            g_ext = float(rec.serie_id.compressed_gasket_thickness_mm if rec.serie_id else 3.0)
            g_thick = float(rec.effective_glass_thickness_mm or 6.0)
            rec.required_wedge_mm = round(max(0.0, ee - g_thick - g_ext), 1)

    @api.depends('quadrilateral_shape', 'width_std', 'height_std', 'trapezoid_left_height_mm', 'trapezoid_right_height_mm')
    def _compute_trapezoid_geometry(self):
        for rec in self:
            W = max(100.0, float(rec.width_std or 1000.0))
            if rec.quadrilateral_shape != 'trapezoid':
                H = max(100.0, float(rec.height_std or 1000.0))
                rec.trapezoid_lintel_length_mm = round(W, 1)
                rec.trapezoid_cut_angles_txt = '90.0° / 90.0°'
                rec.trapezoid_glass_area_m2 = round((W * H) / 1_000_000.0, 3)
                continue

            h1 = max(100.0, float(rec.trapezoid_left_height_mm or 1000.0))
            h2 = max(100.0, float(rec.trapezoid_right_height_mm or 1400.0))
            dh = abs(h2 - h1)
            lintel_len = math.hypot(W, dh)
            slope_deg = math.degrees(math.atan2(dh, W))
            ang_acute = round(90.0 - slope_deg, 1)
            ang_obtuse = round(90.0 + slope_deg, 1)
            area_m2 = (((h1 + h2) / 2.0) * W) / 1_000_000.0

            rec.trapezoid_lintel_length_mm = round(lintel_len, 1)
            rec.trapezoid_cut_angles_txt = f"{ang_acute:.1f}° / {ang_obtuse:.1f}°"
            rec.trapezoid_glass_area_m2 = round(area_m2, 3)

    def _get_or_create_comp_product(self, code, name, cost, price, uom_type='m'):
        Product = self.env['product.product'].sudo()
        p = Product.search([('default_code', '=', code)], limit=1)
        if not p:
            uom_rec = False
            if uom_type == 'm':
                uom_rec = self.env['uom.uom'].sudo().search([('name', '=', 'm')], limit=1)
            elif uom_type == 'm2':
                uom_rec = self.env['uom.uom'].sudo().search([('name', 'in', ('m²', 'm2'))], limit=1)
            vals = {
                'name': name,
                'default_code': code,
                'standard_price': cost,
                'list_price': price,
                **({'type': 'consu', 'is_storable': True} if 'is_storable' in Product._fields else {'detailed_type': 'product'}),
            }
            if uom_rec:
                vals['uom_id'] = uom_rec.id
                vals['uom_po_id'] = uom_rec.id
            p = Product.create(vals)
        return p

    def _get_or_create_comp_piece(self, name):
        Piece = self.env['innova.piece'].sudo()
        p = Piece.search([('name', '=ilike', name)], limit=1)
        if not p:
            p = Piece.create({'name': name})
        return p

    def _sync_op_complements_and_glazing_lines(self):
        """Inject or update OP 2.1 automatic glazing beads/gaskets, trims, subframes, mosquito screens, trapezoid, divided lights, and roller shutters."""
        self.env['innova.glazing.bead.rule'].sudo()._ensure_default_glazing_bead_rules()
        BeadRule = self.env['innova.glazing.bead.rule'].sudo()

        for rec in self:
            # Enforce OP 2.1 rule: subframe excludes direct masonry anchors
            if rec.subframe_mode != 'none' and rec.use_direct_anchors:
                super(ProductSchemeDesignOpComplements, rec).write({'use_direct_anchors': False})

            # Remove previous auto-complement lines to rebuild idempotently
            old_auto = rec.line_ids.filtered(lambda l: l.is_auto_complement)
            if old_auto:
                old_auto.unlink()

            W = max(100.0, float(rec.width_std or 1000.0))
            H = max(100.0, float(rec.height_std or 1000.0))
            new_lines = []

            def _add_line(cat, ctype, piece_lbl, prod, form_str, mult=1, disc=0.0, jtype='straight_90'):
                piece = rec._get_or_create_comp_piece(piece_lbl)
                new_lines.append((0, 0, {
                    'product_id': prod.id,
                    'component_type': ctype,
                    'piece_id': piece.id,
                    'formula': form_str,
                    'multiplier': mult,
                    'discount': disc,
                    'joint_type': jtype,
                    'cost_price': prod.standard_price or 0.0,
                    'is_auto_complement': True,
                    'complement_category': cat,
                }))

            # 1. Automatic Glazing Beads & Gaskets
            if rec.auto_glazing_beads:
                # Detect effective glass thickness (including composite DVH cells if present)
                eff_thick = float(rec.effective_glass_thickness_mm or 6.0)
                if getattr(rec, 'is_compound_design', False) and getattr(rec, 'cell_ids', False):
                    dvh_cells = rec.cell_ids.filtered(lambda c: getattr(c, 'is_dvh_composite', False))
                    if dvh_cells:
                        eff_thick = max(float(c.dvh_total_thickness_mm or eff_thick) for c in dvh_cells)

                dom = [
                    ('active', '=', True),
                    ('bead_edge_style', '=', rec.bead_edge_style or 'recto'),
                    ('min_glass_mm', '<=', eff_thick),
                    ('max_glass_mm', '>=', eff_thick),
                ]
                rule = False
                if rec.serie_id:
                    rule = BeadRule.search(dom + [('serie_id', '=', rec.serie_id.id)], limit=1)
                if not rule:
                    rule = BeadRule.search(dom + [('serie_id', '=', False)], limit=1)
                if rule:
                    super(ProductSchemeDesignOpComplements, rec).write({'applied_glazing_rule_id': rule.id})
                    if rule.gasket_type == 'wedge_gasket' and rule.glazing_bead_product_id:
                        _add_line('glazing_bead', 'perfil', 'Contravidrio / Junquillo Auto', rule.glazing_bead_product_id, 'W', 2, 0.0, 'straight_90')
                        _add_line('glazing_bead', 'perfil', 'Contravidrio / Junquillo Vertical Auto', rule.glazing_bead_product_id, 'H', 2, 0.0, 'straight_90')
                    if rule.outer_gasket_product_id:
                        _add_line('glazing_bead', 'otro', 'Burlete Exterior Auto', rule.outer_gasket_product_id, '2 * (W + H) / 1000', 1)
                    if rule.inner_gasket_product_id:
                        _add_line('glazing_bead', 'otro', 'Burlete Interior U/Cuña Auto', rule.inner_gasket_product_id, '2 * (W + H) / 1000', 1)

            # 2. Tapajuntas (Trims)
            if rec.trim_mode != 'none':
                p_trim = rec.trim_profile_id or rec._get_or_create_comp_product('COMP-TAPAJ-01', 'Perfil Tapajuntas Perimetral (m)', 11.0, 18.0, 'm')
                p_clip = rec._get_or_create_comp_product('COMP-CLIP-TJ', 'Clip Fijación Tapajuntas (Ud)', 0.6, 1.2, 'unit')
                j_trim = 'miter_45'
                if rec.trim_mode == 'full':
                    _add_line('trim', 'perfil', 'Tapajuntas Horizontal (Sup/Inf)', p_trim, 'W + 60', 2, 0.0, j_trim)
                    _add_line('trim', 'perfil', 'Tapajuntas Vertical (Laterales)', p_trim, 'H + 60', 2, 0.0, j_trim)
                elif rec.trim_mode == 'arch':
                    _add_line('trim', 'perfil', 'Tapajuntas Superior Arco', p_trim, 'W + 60', 1, 0.0, j_trim)
                    _add_line('trim', 'perfil', 'Tapajuntas Laterales Arco', p_trim, 'H + 30', 2, 0.0, j_trim)
                elif rec.trim_mode == 'top_bottom':
                    _add_line('trim', 'perfil', 'Tapajuntas Superior / Inferior', p_trim, 'W + 60', 2, 0.0, 'straight_90')
                elif rec.trim_mode == 'sides':
                    _add_line('trim', 'perfil', 'Tapajuntas Laterales', p_trim, 'H + 60', 2, 0.0, 'straight_90')
                elif rec.trim_mode == 'inverted_e':
                    _add_line('trim', 'perfil', 'Tapajuntas Corte Invertido (E)', p_trim, 'W + H', 2, 0.0, j_trim)
                _add_line('trim', 'herraje', 'Clips Fijación Tapajuntas', p_clip, 'math.ceil(2 * (W + H) / 400)', 1)

            # 3. Premarco (Subframe) or Direct Masonry Anchors
            if rec.subframe_mode != 'none':
                p_sub = rec.subframe_profile_id or rec._get_or_create_comp_product('COMP-PREM-01', 'Perfil Premarco Perimetral (m)', 14.5, 23.0, 'm')
                p_anc = rec.anchor_product_id or rec._get_or_create_comp_product('COMP-ANCL-01', 'Grapa / Taco + Tornillo Anclaje (Ud)', 1.2, 2.5, 'unit')
                if rec.subframe_mode == 'full':
                    _add_line('subframe', 'perfil', 'Premarco Horizontal', p_sub, 'W + 16', 2, 0.0, 'miter_45')
                    _add_line('subframe', 'perfil', 'Premarco Vertical', p_sub, 'H + 16', 2, 0.0, 'miter_45')
                else:
                    _add_line('subframe', 'perfil', 'Premarco Dintel Arco', p_sub, 'W + 16', 1, 0.0, 'miter_45')
                    _add_line('subframe', 'perfil', 'Premarco Jambas Arco', p_sub, 'H + 8', 2, 0.0, 'miter_45')
                _add_line('subframe', 'herraje', 'Anclajes de Premarco', p_anc, 'math.ceil(2 * (W + H) / 500)', 1)
            elif rec.use_direct_anchors:
                p_anc = rec.anchor_product_id or rec._get_or_create_comp_product('COMP-ANCL-01', 'Grapa / Taco + Tornillo Anclaje (Ud)', 1.2, 2.5, 'unit')
                _add_line('subframe', 'herraje', 'Anclajes Directos a Muro', p_anc, 'math.ceil(2 * (W + H) / 500)', 1)

            # 4. Mosquito Screen (Mosquitero)
            if rec.mosquito_mode != 'none':
                p_mesh = rec._get_or_create_comp_product('COMP-TELA-MSQ', 'Tela Mosquitera Fibra de Vidrio (m²)', 12.0, 22.0, 'm2')
                p_cord = rec._get_or_create_comp_product('COMP-CORD-MSQ', 'Burlete Cordón Mosquitero (m)', 1.5, 3.0, 'm')
                if rec.mosquito_mode == 'fixed_cavity':
                    _add_line('mosquito', 'vidrio', 'Tela Mosquitera en Cava Marco', p_mesh, 'W * H', 1)
                    _add_line('mosquito', 'otro', 'Cordón Fijación Tela en Cava', p_cord, '2 * (W + H) / 1000', 1)
                else:
                    p_mprof = rec._get_or_create_comp_product('COMP-PERF-MSQ', 'Perfil Marco Mosquitero Aluminio (m)', 10.5, 17.5, 'm')
                    p_mkit = rec._get_or_create_comp_product('COMP-KIT-MSQ', 'Kit Escuadras y Patines Mosquitero', 14.0, 24.0, 'unit')
                    leaves_m = 2 if rec.mosquito_mode == 'sliding_2leaves' else 1
                    w_expr = '(W / 2) + 20' if rec.mosquito_mode in ('sliding_1leaf', 'sliding_2leaves') else 'W'
                    _add_line('mosquito', 'perfil', 'Cabezal / Zócalo Mosquitero', p_mprof, w_expr, leaves_m * 2, 0.0, 'miter_45')
                    _add_line('mosquito', 'perfil', 'Parantes Verticales Mosquitero', p_mprof, 'H - 20', leaves_m * 2, 0.0, 'miter_45')
                    _add_line('mosquito', 'vidrio', 'Tela Mosquitera Bastidor', p_mesh, f'({w_expr}) * (H - 20)', leaves_m)
                    _add_line('mosquito', 'otro', 'Cordón Mosquitero', p_cord, f'2 * (({w_expr}) + (H - 20)) / 1000', leaves_m)
                    _add_line('mosquito', 'herraje', 'Kit Escuadras / Rodamientos Mosquitero', p_mkit, '1', leaves_m)

            # 5. Trapezoidal Fixed Window (Dintel Inclinado)
            if rec.quadrilateral_shape == 'trapezoid':
                p_trap = rec._get_or_create_comp_product('COMP-TRAP-DINT', 'Perfil Dintel Inclinado Trapecio (m)', 18.0, 30.0, 'm')
                _add_line('none', 'perfil', f'Dintel Inclinado Trapecio ({rec.trapezoid_cut_angles_txt})', p_trap, f"{rec.trapezoid_lintel_length_mm:.1f}", 1, 0.0, 'miter_45')

            # 6. Divided Lights (Vidrio Repartido / Cuarterones)
            if rec.divided_light_mode != 'none':
                p_div = rec.divided_light_profile_id or rec._get_or_create_comp_product('COMP-VREP-01', 'Perfil Divisor Vidrio Repartido (m)', 9.5, 16.0, 'm')
                cols = max(1, int(rec.divided_cols or 2))
                rows = 3 if rec.divided_light_mode == 'alternating' else max(1, int(rec.divided_rows or 3))
                if cols > 1:
                    _add_line('divided_light', 'perfil', 'Parantes Verticales Vidrio Repartido', p_div, 'H - 80', cols - 1, 0.0, 'straight_90')
                if rows > 1:
                    _add_line('divided_light', 'perfil', 'Travesaños Horizontales Vidrio Repartido', p_div, 'W - 80', rows - 1, 0.0, 'straight_90')

            # 7. Integrated Roller Shutter (Cortina de Enrollar)
            if rec.has_roller_shutter:
                p_guide = rec._get_or_create_comp_product('COMP-CORT-GUIA', 'Guía Lateral Cortina de Enrollar (m)', 16.0, 26.0, 'm')
                p_box = rec._get_or_create_comp_product('COMP-CORT-CAJ', 'Cajón + Eje Octogonal Cortina Enrollar (m)', 42.0, 68.0, 'm')
                p_slat = rec._get_or_create_comp_product('COMP-CORT-TAB', 'Tablilla Aluminio Inyectado Cortina (m)', 9.0, 15.0, 'm')
                p_ckit = rec._get_or_create_comp_product('COMP-CORT-KIT', 'Kit Cinta, Recogedor y Conteras Cortina', 45.0, 75.0, 'unit')
                slat_h = max(20.0, float(rec.roller_slat_height_mm or 45.0))
                slat_count = max(1, int(math.ceil(H / slat_h)))
                _add_line('roller_shutter', 'perfil', 'Guías Laterales Cortina Enrollar', p_guide, 'H', 2, 0.0, 'straight_90')
                if W > 2200.0:
                    _add_line('roller_shutter', 'perfil', 'Guía Central Doble Cortina Enrollar', p_guide, 'H', 1, 0.0, 'straight_90')
                _add_line('roller_shutter', 'perfil', 'Cajón Superior y Eje Cortina Enrollar', p_box, 'W', 1, 0.0, 'straight_90')
                _add_line('roller_shutter', 'perfil', 'Tablillas de Cortina de Enrollar', p_slat, 'W - 40', slat_count, 0.0, 'straight_90')
                _add_line('roller_shutter', 'herraje', 'Kit Accionamiento Cortina Enrollar', p_ckit, '1', 2 if W > 2200.0 else 1)

            if new_lines:
                rec.write({'line_ids': new_lines})

    def action_apply_op_complements(self):
        self._sync_op_complements_and_glazing_lines()
        self.action_recalculate()
        return True

    def action_recalculate(self):
        self._sync_op_complements_and_glazing_lines()
        return super().action_recalculate()
