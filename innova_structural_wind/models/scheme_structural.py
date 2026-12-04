# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from .structural_physics import (
    SERIE_DEFAULT_INERTIA,
    innova_calc_required_inertia,
    innova_calc_wind_pressure,
    render_structural_report_html,
)


class ProductSchemeStructuralInherit(models.Model):
    _inherit = 'product.scheme.design'

    wind_calc_mode = fields.Selection([
        ('by_height', 'Automático por Altura de Edificio (m)'),
        ('manual', 'Ingreso Manual de Presión (Pa)'),
    ], string='Modo Cálculo Viento', default='by_height', required=True, tracking=True)

    building_height_m = fields.Float(
        string='Altura de Instalación (m)',
        default=6.0,
        digits=(6, 1),
        tracking=True,
    )
    basic_wind_speed_kmh = fields.Float(
        string='Velocidad Básica Viento (km/h)',
        default=110.0,
        digits=(6, 1),
        tracking=True,
    )
    terrain_exposure = fields.Selection([
        ('urban', 'Urbano / Protegido (Ce = 0.85)'),
        ('suburban', 'Suburbano / Residencial (Ce = 1.00)'),
        ('open_coastal', 'Expuesto / Campo Abierto / Torre Alta (Ce = 1.25)'),
    ], string='Categoría de Exposición', default='suburban', required=True, tracking=True)

    wind_pressure_pa = fields.Float(
        string='Presión de Viento q (Pa)',
        compute='_compute_wind_pressure_values',
        inverse='_inverse_wind_pressure_pa',
        store=True,
        digits=(10, 1),
        tracking=True,
    )
    wind_pressure_kgm2 = fields.Float(
        string='Presión de Viento q (kgf/m²)',
        compute='_compute_wind_pressure_values',
        store=True,
        digits=(10, 2),
    )

    deflection_limit_ratio = fields.Selection([
        ('200', 'L / 200 (Vidrio Simple / Monolítico — EN 12210)'),
        ('300', 'L / 300 (Termopanel DVH / Laminado / Fachada)'),
    ], string='Límite de Flecha Admisible', default='200', required=True, tracking=True)

    structural_profile_id = fields.Many2one(
        'product.product',
        string='Perfil Estructural Evaluado (Montante / Parante)',
        domain="[('is_structural_profile', '=', True)]",
        tracking=True,
    )

    provided_ix_cm4 = fields.Float(
        string='Inercia Ix Provista (cm⁴)',
        compute='_compute_structural_verification',
        store=True,
        digits=(10, 2),
    )
    provided_iy_cm4 = fields.Float(
        string='Inercia Iy Provista (cm⁴)',
        compute='_compute_structural_verification',
        store=True,
        digits=(10, 2),
    )
    critical_span_mm = fields.Float(
        string='Luz Crítica L (mm)',
        compute='_compute_structural_verification',
        store=True,
        digits=(10, 1),
    )
    tributary_width_mm = fields.Float(
        string='Ancho Tributario b (mm)',
        compute='_compute_structural_verification',
        store=True,
        digits=(10, 1),
    )
    required_ix_cm4 = fields.Float(
        string='Inercia Ix Requerida (cm⁴)',
        compute='_compute_structural_verification',
        store=True,
        digits=(10, 2),
    )
    max_allowable_deflection_mm = fields.Float(
        string='Flecha Máx. Admisible (mm)',
        compute='_compute_structural_verification',
        store=True,
        digits=(10, 2),
    )
    actual_deflection_mm = fields.Float(
        string='Flecha Real Estimada (mm)',
        compute='_compute_structural_verification',
        store=True,
        digits=(10, 2),
    )
    structural_safety_factor = fields.Float(
        string='Factor Seguridad (Ix / Ireq)',
        compute='_compute_structural_verification',
        store=True,
        digits=(6, 2),
    )
    structural_status = fields.Selection([
        ('ok', 'Aprobado (Verde)'),
        ('warning', 'Al Límite (Ámbar)'),
        ('fail', 'Alerta: Flecha Excedida (Rojo)'),
    ], string='Semáforo Estructural', compute='_compute_structural_verification', store=True, tracking=True)

    structural_report_html = fields.Html(
        string='Memoria de Cálculo Estructural',
        compute='_compute_structural_verification',
        sanitize=False,
    )

    @api.depends('wind_calc_mode', 'building_height_m', 'basic_wind_speed_kmh', 'terrain_exposure')
    def _compute_wind_pressure_values(self):
        for rec in self:
            if rec.wind_calc_mode == 'by_height':
                q_pa, q_kgm2 = innova_calc_wind_pressure(
                    rec.building_height_m,
                    rec.basic_wind_speed_kmh,
                    rec.terrain_exposure,
                )
                rec.wind_pressure_pa = q_pa
                rec.wind_pressure_kgm2 = q_kgm2
            else:
                q_pa = max(50.0, float(rec.wind_pressure_pa or 600.0))
                rec.wind_pressure_kgm2 = round(q_pa / 9.80665, 2)

    def _inverse_wind_pressure_pa(self):
        for rec in self:
            q_pa = max(50.0, float(rec.wind_pressure_pa or 600.0))
            rec.wind_pressure_kgm2 = round(q_pa / 9.80665, 2)

    def _detect_provided_inertia(self):
        """Return (ix_cm4, iy_cm4, profile_label) from structural_profile_id, line_ids structural profiles, or serie defaults."""
        self.ensure_one()
        if self.structural_profile_id and self.structural_profile_id.moment_of_inertia_ix_cm4 > 0:
            p = self.structural_profile_id
            return float(p.moment_of_inertia_ix_cm4), float(p.moment_of_inertia_iy_cm4 or 0.0), p.display_name

        # Search recipe lines for any structural profile product
        for ln in self.line_ids:
            prod = ln.product_id
            if prod and (prod.is_structural_profile or prod.moment_of_inertia_ix_cm4 > 0):
                return float(prod.moment_of_inertia_ix_cm4), float(prod.moment_of_inertia_iy_cm4 or 0.0), prod.display_name

        # Fallback to series default inertia
        if self.serie_id:
            scode = (self.serie_id.code or '').upper().strip()
            if scode in SERIE_DEFAULT_INERTIA:
                ix, iy, _wx = SERIE_DEFAULT_INERTIA[scode]
                return ix, iy, f"{self.serie_id.name} (Estándar)"
            if self.serie_id.default_ix_cm4 > 0:
                return float(self.serie_id.default_ix_cm4), float(self.serie_id.default_iy_cm4 or 0.0), f"{self.serie_id.name} (Base)"

        return 18.5, 6.8, 'Perfil Estándar Referencial'

    def _detect_critical_span_and_tributary(self):
        """Evaluate critical span L (mm) and tributary width b (mm) for simple or multi-cell compound schemes."""
        self.ensure_one()
        W = max(250.0, float(self.width_std or 1200.0))
        H = max(250.0, float(self.height_std or 1200.0))
        leaves = max(1, int(self.leaf_count or 1))

        # Multi-cell compound evaluation: check vertical mullions between columns and horizontal transoms between rows
        if getattr(self, 'is_compound_design', False) and getattr(self, 'cell_ids', False):
            rows_map = {}
            for c in self.cell_ids:
                rows_map.setdefault(int(c.row_index or 1), []).append(c)

            candidates = []
            # 1. Vertical mullions (full height H or row height, tributary width = avg adjacent cell widths)
            for rk, r_cells in rows_map.items():
                sorted_c = sorted(r_cells, key=lambda x: x.col_index or 1)
                if len(sorted_c) >= 2:
                    for idx in range(len(sorted_c) - 1):
                        b_trib = 0.5 * (float(sorted_c[idx].width_mm or 0.0) + float(sorted_c[idx + 1].width_mm or 0.0))
                        # Continuous mullion spans total height H
                        candidates.append((H, max(150.0, b_trib)))
                else:
                    c0 = sorted_c[0]
                    candidates.append((float(c0.height_mm or H), max(150.0, float(c0.width_mm or W) / max(1, c0.sub_leaf_count or 1))))

            # 2. Horizontal transoms between rows (span = cell width, tributary height = avg adjacent row heights)
            sorted_r = sorted(rows_map.keys())
            if len(sorted_r) >= 2:
                for r_pos in range(len(sorted_r) - 1):
                    r_top = rows_map[sorted_r[r_pos]]
                    r_bot = rows_map[sorted_r[r_pos + 1]]
                    h_trib = 0.5 * (float(r_top[0].height_mm or 0.0) + float(r_bot[0].height_mm or 0.0))
                    max_col_w = max(float(c.width_mm or 0.0) for c in (r_top + r_bot))
                    candidates.append((max(250.0, max_col_w), max(150.0, h_trib)))

            if candidates:
                # Select governing load case maximizing b * L^3
                best_L, best_b = max(candidates, key=lambda pair: pair[1] * (pair[0] ** 3))
                return best_L, best_b

        # Simple opening: vertical meeting stile / sash member spans H with tributary width W / leaves
        trib_w = W / leaves if leaves > 1 else W * 0.5
        return H, max(150.0, trib_w)

    @api.depends(
        'wind_calc_mode', 'building_height_m', 'basic_wind_speed_kmh', 'terrain_exposure',
        'wind_pressure_pa', 'deflection_limit_ratio', 'material_type',
        'serie_id', 'structural_profile_id', 'structural_profile_id.moment_of_inertia_ix_cm4',
        'width_std', 'height_std', 'leaf_count',
        'line_ids', 'line_ids.product_id', 'line_ids.product_id.moment_of_inertia_ix_cm4',
        'is_compound_design', 'cell_ids', 'cell_ids.row_index', 'cell_ids.col_index',
        'cell_ids.width_mm', 'cell_ids.height_mm', 'cell_ids.sub_leaf_count',
    )
    def _compute_structural_verification(self):
        for rec in self:
            ix_prov, iy_prov, prof_label = rec._detect_provided_inertia()
            span_mm, trib_mm = rec._detect_critical_span_and_tributary()
            ratio_int = int(rec.deflection_limit_ratio or '200')
            res = innova_calc_required_inertia(
                wind_pressure_pa=rec.wind_pressure_pa,
                span_mm=span_mm,
                tributary_width_mm=trib_mm,
                material_type=rec.material_type or 'aluminio',
                deflection_ratio=ratio_int,
                provided_ix_cm4=ix_prov,
            )
            rec.provided_ix_cm4 = ix_prov
            rec.provided_iy_cm4 = iy_prov
            rec.critical_span_mm = res['critical_span_mm']
            rec.tributary_width_mm = res['tributary_width_mm']
            rec.required_ix_cm4 = res['required_ix_cm4']
            rec.max_allowable_deflection_mm = res['max_allowable_deflection_mm']
            rec.actual_deflection_mm = res['actual_deflection_mm']
            rec.structural_safety_factor = res['safety_factor']
            rec.structural_status = res['status']
            rec.structural_report_html = render_structural_report_html(
                res,
                profile_name=prof_label,
                serie_name=rec.serie_id.name if rec.serie_id else '',
                material_type=rec.material_type or 'aluminio',
                ratio_str=str(ratio_int),
            )

    def action_suggest_structural_profile(self):
        """Find the lightest structural profile with Ix >= required_ix_cm4 (preferring same series) and assign it."""
        Product = self.env['product.product']
        for rec in self:
            req_ix = float(rec.required_ix_cm4 or 0.0)
            domain = [
                ('is_structural_profile', '=', True),
                ('moment_of_inertia_ix_cm4', '>=', req_ix),
            ]
            cand = False
            if rec.serie_id:
                cand = Product.search(
                    domain + [('structural_serie_id', '=', rec.serie_id.id)],
                    order='moment_of_inertia_ix_cm4 asc',
                    limit=1,
                )
            if not cand:
                cand = Product.search(domain, order='moment_of_inertia_ix_cm4 asc', limit=1)
            if not cand:
                raise UserError(
                    _('No se encontró ningún Perfil Estructural configurado con Ix >= %.2f cm⁴. Registre un montante reforzado en Inventario → Productos → Ingeniería 540.')
                    % req_ix
                )
            rec.structural_profile_id = cand.id
            # Also replace any existing structural profile line in recipe
            struct_lines = rec.line_ids.filtered(lambda l: l.product_id and l.product_id.is_structural_profile)
            if struct_lines:
                struct_lines.write({'product_id': cand.id})
        return True
