# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import ast
import html
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from ..models.formula_studio import safe_eval_parametric, ALLOWED_FUNCS

KNOWN_VARS = {
    'W': 'Ancho total vano (mm)',
    'A': 'Ancho total vano alias (mm)',
    'H': 'Alto total vano (mm)',
    'N': 'Cantidad de hojas',
    'O': 'Traslape central (mm)',
    'GP': 'Profundidad galce vidrio (mm)',
    'PC': 'Holgura perimetral (mm)',
    'EE': 'Canal vidrio / encaje (mm)',
    'Av': 'Ancho neto vidrio calculado (mm)',
    'Hv': 'Alto neto vidrio calculado (mm)',
}


class InnovaFormulaStudioWizard(models.TransientModel):
    _name = 'innova.formula.studio.wizard'
    _description = 'Generador, Simulador e Inyector de Fórmulas Paramétricas'

    formula_id = fields.Many2one('innova.formula', string='Cargar Fórmula Base')
    formula_name = fields.Char(string='Nombre Regla / Etiqueta', default='Corte Paramétrico Personalizado')
    component_type = fields.Selection([
        ('perfil', 'Perfil Extruido (mm)'),
        ('vidrio', 'Vidrio / DVH (Av | Hv)'),
        ('herraje', 'Herraje / Accesorio'),
        ('otro', 'Felpa / Burlete / Insumo'),
    ], string='Tipo de Componente', default='perfil', required=True)

    preset_pattern = fields.Selection([
        ('custom', 'Edición Manual / Asistida'),
        ('frame_w', 'Marco Horizontal (Ancho Total: W)'),
        ('frame_h', 'Jamba Vertical (Alto Total: H)'),
        ('sash_2h_w', 'Zócalo/Cabezal Hoja Corrediza 2H: (W + O) / 2'),
        ('sash_3h_w', 'Zócalo/Cabezal Hoja Corrediza 3H: (W + 2*O) / 3'),
        ('sash_4h_w', 'Zócalo/Cabezal Hoja Corrediza 4H: (W + 2*O) / 4'),
        ('sash_h', 'Parante Vertical Hoja: H - 65'),
        ('casement_w', 'Hoja Batiente Ancho: W - 74'),
        ('casement_h', 'Hoja Batiente Alto: H - 74'),
        ('bead_perim', 'Junquillo Perimetral Hoja: ((W + O) / 2) + (H - 65)'),
        ('glass_2h', 'Paño Vidrio Corrediza 2H: Av=((W + O) / 2) - 2*GP - 2*PC | Hv=H - 65 - 2*GP - 2*PC'),
        ('glass_fixed', 'Paño Vidrio Fijo: Av=W - 2*GP - 2*PC | Hv=H - 2*GP - 2*PC'),
        ('seal_m', 'Metros Lineales Felpa/Burlete: 2 * (W + H) / 1000'),
        ('trapezoid_hyp', 'Dintel Inclinado Trapecio: sqrt(W**2 + (H - 900)**2)'),
    ], string='Plantilla Rápida', default='custom')

    expression = fields.Char(string='Expresión Matemática / Paramétrica', default='(W + O) / 2', required=True)
    multiplier = fields.Integer(string='Multiplicador (Piezas)', default=2)
    discount_mm = fields.Float(string='Descuento Fijo (mm)', default=0.0)
    joint_type = fields.Selection([
        ('straight_90', 'Corte Recto 90°'),
        ('miter_45', 'Corte Inglete 45°'),
    ], string='Ángulo de Corte', default='straight_90')

    serie_id = fields.Many2one('product.serie', string='Serie (Carga O, GP, PC, EE)')
    width_mm = fields.Float(string='Ancho W / A (mm)', default=1600.0)
    height_mm = fields.Float(string='Alto H (mm)', default=1300.0)
    leaf_count = fields.Integer(string='Cant. Hojas (N)', default=2)
    overlap_mm = fields.Float(string='Traslape O (mm)', default=25.0)
    gp_mm = fields.Float(string='Prof. Galce GP (mm)', default=12.0)
    pc_mm = fields.Float(string='Holgura Perim. PC (mm)', default=4.0)
    ee_mm = fields.Float(string='Canal Vidrio EE (mm)', default=20.0)
    bar_length_mm = fields.Float(string='Largo Barra Comercial (mm)', default=6000.0)

    sim_status = fields.Selection([
        ('ok', 'Fórmula Correcta y Válida'),
        ('warn', 'Válida con Advertencia Técnica'),
        ('error', 'Fórmula Incorrecta / Error'),
    ], string='Diagnóstico', compute='_compute_simulation')
    sim_result_summary = fields.Char(string='Resultado Unitario', compute='_compute_simulation')
    sim_total_summary = fields.Char(string='Consumo Total', compute='_compute_simulation')
    validation_report_html = fields.Html(string='Diagnóstico Técnico de Fórmula', compute='_compute_simulation')
    sim_matrix_html = fields.Html(string='Tabla de Sensibilidad Multi-Medida', compute='_compute_simulation')
    last_feedback_html = fields.Html(string='Estado Última Acción', readonly=True)

    target_mode = fields.Selection([
        ('save_only', 'Guardar en Catálogo Maestro de Fórmulas (innova.formula)'),
        ('typology_line', 'Aplicar en Línea de Receta Técnica (product.typology.line)'),
        ('typology_new', 'Agregar Nueva Línea en Receta Técnica (product.typology)'),
        ('scheme_line', 'Aplicar en Línea de Diseño Ingeniería (product.scheme.line)'),
        ('scheme_new', 'Agregar Nueva Línea en Diseño Ingeniería (product.scheme.design)'),
    ], string='Acción de Aplicación', default='save_only', required=True)

    typology_id = fields.Many2one('product.typology', string='Receta Técnica Destino')
    typology_line_id = fields.Many2one('product.typology.line', string='Línea de Receta a Actualizar', domain="[('typology_id', '=', typology_id)]")
    scheme_id = fields.Many2one('product.scheme.design', string='Diseño de Ingeniería Destino')
    scheme_line_id = fields.Many2one('product.scheme.line', string='Línea de Diseño a Actualizar', domain="[('scheme_id', '=', scheme_id)]")
    piece_id = fields.Many2one('innova.piece', string='Pieza Paramétrica (si agrega línea)')
    product_id = fields.Many2one('product.product', string='Insumo Odoo (si agrega línea)')
    save_in_catalog = fields.Boolean(string='Registrar también en Catálogo de Fórmulas', default=True)

    def _reopen_modal(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Laboratorio de Fórmulas: Generador, Simulador e Inyector'),
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    @api.onchange('formula_id')
    def _onchange_formula_id(self):
        if self.formula_id:
            self.formula_name = self.formula_id.name
            self.component_type = self.formula_id.component_type or self.component_type
            self.expression = self.formula_id.expression

    @api.onchange('preset_pattern')
    def _onchange_preset_pattern(self):
        mapping = {
            'frame_w': ('perfil', 'W', 2, 'miter_45', 'Marco Horizontal (W)'),
            'frame_h': ('perfil', 'H', 2, 'miter_45', 'Jamba Vertical (H)'),
            'sash_2h_w': ('perfil', '(W + O) / 2', 4, 'straight_90', 'Zócalo/Cabezal Hoja 2H'),
            'sash_3h_w': ('perfil', '(W + 2*O) / 3', 6, 'straight_90', 'Zócalo/Cabezal Hoja 3H'),
            'sash_4h_w': ('perfil', '(W + 2*O) / 4', 8, 'straight_90', 'Zócalo/Cabezal Hoja 4H'),
            'sash_h': ('perfil', 'H - 65', 4, 'straight_90', 'Parante Hoja (H - 65)'),
            'casement_w': ('perfil', 'W - 74', 2, 'miter_45', 'Hoja Batiente Ancho (W - 74)'),
            'casement_h': ('perfil', 'H - 74', 2, 'miter_45', 'Hoja Batiente Alto (H - 74)'),
            'bead_perim': ('perfil', '((W + O) / 2) + (H - 65)', 4, 'straight_90', 'Junquillo Perimetral Hoja'),
            'glass_2h': ('vidrio', 'Av=((W + O) / 2) - 2*GP - 2*PC | Hv=H - 65 - 2*GP - 2*PC', 2, 'straight_90', 'Vidrio Corrediza 2H'),
            'glass_fixed': ('vidrio', 'Av=W - 2*GP - 2*PC | Hv=H - 2*GP - 2*PC', 1, 'straight_90', 'Vidrio Paño Fijo'),
            'seal_m': ('otro', '2 * (W + H) / 1000', 1, 'straight_90', 'Sellado Perimetral (m)'),
            'trapezoid_hyp': ('perfil', 'sqrt(W**2 + (H - 900)**2)', 1, 'miter_45', 'Dintel Inclinado Trapecio'),
        }
        if self.preset_pattern in mapping:
            ctype, expr, mult, jtype, label = mapping[self.preset_pattern]
            self.component_type = ctype
            self.expression = expr
            self.multiplier = mult
            self.joint_type = jtype
            self.formula_name = label

    @api.onchange('serie_id')
    def _onchange_serie_id(self):
        if self.serie_id:
            self.overlap_mm = getattr(self.serie_id, 'overlap_mm', 25.0) or 25.0
            self.gp_mm = getattr(self.serie_id, 'glazing_pocket_depth_mm', 12.0) or 12.0
            self.pc_mm = getattr(self.serie_id, 'perimeter_clearance_mm', 4.0) or 4.0
            self.ee_mm = getattr(self.serie_id, 'glazing_channel_depth_mm', 20.0) or 20.0
            self.bar_length_mm = getattr(self.serie_id, 'bar_length_mm', 6000.0) or 6000.0

    def _build_eval_ctx(self, w, h):
        return {
            'W': float(w), 'A': float(w), 'H': float(h),
            'N': float(self.leaf_count or 2),
            'O': float(self.overlap_mm or 0.0),
            'GP': float(self.gp_mm or 0.0),
            'PC': float(self.pc_mm or 0.0),
            'EE': float(self.ee_mm or 0.0),
            'Av': float(w) / 2.0,
            'Hv': float(h) - 65.0,
        }

    def _inspect_used_variables(self, expr):
        used = []
        for part in (expr or '').split('|'):
            rhs = part.split('=', 1)[1].strip() if '=' in part else part.strip()
            if not rhs:
                continue
            try:
                tree = ast.parse(rhs, mode='eval')
                for node in ast.walk(tree):
                    if isinstance(node, ast.Name) and node.id not in ALLOWED_FUNCS and node.id not in used:
                        used.append(node.id)
            except Exception:
                pass
        return used

    @api.depends('expression', 'component_type', 'width_mm', 'height_mm', 'leaf_count', 'overlap_mm', 'gp_mm', 'pc_mm', 'ee_mm', 'multiplier', 'discount_mm', 'bar_length_mm')
    def _compute_simulation(self):
        sample_sizes = [(1000, 1000), (1200, 1200), (1600, 1300), (2000, 1500), (2400, 2100)]
        for rec in self:
            expr = (rec.expression or '').strip()
            used_vars = rec._inspect_used_variables(expr)
            ctx = rec._build_eval_ctx(rec.width_mm, rec.height_mm)
            recommendations = []

            if rec.component_type == 'vidrio' and '|' not in expr:
                recommendations.append("Para componentes tipo <b>Vidrio / DVH</b> se recomienda separar ancho y alto con <code>|</code>. Ejemplo: <code>Av=W - 2*GP - 2*PC | Hv=H - 2*GP - 2*PC</code>.")
            if rec.component_type == 'vidrio' and ('GP' not in used_vars or 'PC' not in used_vars):
                recommendations.append("Incluye <code>GP</code> (profundidad de galce) y <code>PC</code> (holgura perimetral) para que el vidrio se adapte automáticamente al cambiar de serie.")
            if rec.component_type == 'perfil' and '|' in expr:
                recommendations.append("Un <b>Perfil Extruido</b> debe devolver una longitud lineal única (sin separador <code>|</code>).")
            if not used_vars and expr:
                recommendations.append("La expresión usa solo valores constantes; si deseas que escale con el vano, incluye <code>W</code> (ancho) o <code>H</code> (alto).")

            try:
                res = safe_eval_parametric(expr, ctx)
                mult = max(1, rec.multiplier or 1)
                disc = rec.discount_mm or 0.0
                status = 'ok'

                if res['mode'] == 'glass':
                    rec.sim_result_summary = f"Paño: {res['av']} x {res['hv']} mm ({res['area_m2']} m²)"
                    rec.sim_total_summary = f"{round(res['area_m2'] * mult, 4)} m² totales ({mult} paños)"
                    if res['av'] <= 0 or res['hv'] <= 0:
                        status = 'warn'
                        recommendations.append(f"Con las dimensiones actuales ({rec.width_mm}x{rec.height_mm} mm), el vidrio resultante es negativo o cero ({res['av']} x {res['hv']} mm). Revisa los descuentos.")
                else:
                    net_mm = res['value'] - disc
                    tot_m = round((max(0.0, net_mm) * mult) / 1000.0, 3)
                    rec.sim_result_summary = f"Corte neto: {round(net_mm, 2)} mm"
                    rec.sim_total_summary = f"{tot_m} m lineales ({mult} pzas)"
                    if net_mm <= 0:
                        status = 'warn'
                        recommendations.append(f"El corte neto resultante es <b>{round(net_mm, 2)} mm</b> (menor o igual a 0). Reduce el descuento fijo ({disc} mm) o revisa la resta en la expresión.")
                    elif net_mm > (rec.bar_length_mm or 6000.0):
                        status = 'warn'
                        recommendations.append(f"La pieza mide <b>{round(net_mm, 2)} mm</b> y supera el largo de barra comercial ({rec.bar_length_mm} mm).")

                if recommendations and status == 'ok':
                    status = 'warn'
                rec.sim_status = status

                vars_html = ", ".join(
                    f"<code>{html.escape(v)}</code>={ctx.get(v, '?')} ({html.escape(KNOWN_VARS.get(v, 'Variable'))})"
                    for v in used_vars
                ) or "<i>Ninguna (valor constante)</i>"

                rec_list = "".join(f"<li>{r}</li>" for r in recommendations)
                if status == 'ok':
                    rec.validation_report_html = (
                        '<div style="padding:10px 12px;border-left:4px solid #16a34a;background:#f0fdf4;border-radius:4px;color:#14532d;">'
                        '<strong>✔ Fórmula Correcta y Lista para Aplicar</strong><br/>'
                        f'<span style="font-size:12px;">Variables detectadas: {vars_html}</span>'
                        '</div>'
                    )
                else:
                    rec.validation_report_html = (
                        '<div style="padding:10px 12px;border-left:4px solid #d97706;background:#fffbeb;border-radius:4px;color:#78350f;">'
                        '<strong>⚠ Fórmula Sintácticamente Válida con Observaciones Técnicas</strong><br/>'
                        f'<span style="font-size:12px;">Variables detectadas: {vars_html}</span>'
                        f'<ul style="margin:6px 0 0 18px;font-size:12px;">{rec_list}</ul>'
                        '</div>'
                    )

                rows = []
                for sw, sh in sample_sizes:
                    sr = safe_eval_parametric(expr, rec._build_eval_ctx(sw, sh))
                    if sr['mode'] == 'glass':
                        detail = f"{sr['av']} x {sr['hv']} mm"
                        total = f"{round(sr['area_m2'] * mult, 3)} m²"
                        ok = sr['av'] > 50 and sr['hv'] > 50
                    else:
                        cut = round(sr['value'] - disc, 1)
                        detail = f"{cut} mm"
                        total = f"{round(max(0.0, cut) * mult / 1000.0, 2)} m"
                        ok = 0 < cut <= (rec.bar_length_mm or 6000.0)
                    badge = '<span style="color:#15803d;font-weight:600;">OK</span>' if ok else '<span style="color:#b91c1c;font-weight:600;">Revisar</span>'
                    rows.append(f"<tr><td>{sw} x {sh} mm</td><td>{detail}</td><td>{total}</td><td>{badge}</td></tr>")

                rec.sim_matrix_html = (
                    '<table class="table table-sm table-bordered mb-0" style="width:100%;">'
                    '<thead><tr><th>Vano Prueba (W x H)</th><th>Resultado Unit.</th><th>Total Receta</th><th>Estado</th></tr></thead>'
                    f'<tbody>{"".join(rows)}</tbody></table>'
                )
            except Exception as exc:
                err_msg = html.escape(str(exc))
                rec.sim_status = 'error'
                rec.sim_result_summary = f"Error: {exc}"
                rec.sim_total_summary = "-"
                rec.validation_report_html = (
                    '<div style="padding:10px 12px;border-left:4px solid #dc2626;background:#fef2f2;border-radius:4px;color:#7f1d1d;">'
                    f'<strong>✖ Fórmula Incorrecta:</strong> {err_msg}<br/>'
                    '<span style="font-size:12px;">Variables válidas disponibles: <code>W</code>, <code>A</code>, <code>H</code>, <code>O</code>, <code>GP</code>, <code>PC</code>, <code>EE</code>, <code>N</code>. '
                    'Verifica paréntesis cerrados y operadores (<code>+</code>, <code>-</code>, <code>*</code>, <code>/</code>).</span>'
                    '</div>'
                )
                rec.sim_matrix_html = f'<div class="alert alert-danger mb-0">{err_msg}</div>'

    def action_insert_token(self):
        token = self.env.context.get('token', '')
        for rec in self:
            cur = (rec.expression or '').strip()
            rec.expression = f"{cur} {token}".strip() if cur else token
        return self._reopen_modal()

    def action_simulate_now(self):
        """Recalcula y mantiene abierta la ventana modal mostrando el diagnóstico completo."""
        self.ensure_one()
        self._compute_simulation()
        self.last_feedback_html = (
            '<div style="padding:8px 12px;background:#eff6ff;border-left:4px solid #2563eb;border-radius:4px;color:#1e3a8a;font-size:12px;">'
            f'Simulación ejecutada para vano <b>{self.width_mm} x {self.height_mm} mm</b>. Revisa el diagnóstico arriba antes de aplicar.'
            '</div>'
        )
        return self._reopen_modal()

    def action_apply_formula(self):
        self.ensure_one()
        if self.sim_status == 'error':
            raise UserError(_('Corrija la sintaxis de la fórmula antes de aplicarla:\n%s') % self.sim_result_summary)

        Formula = self.env['innova.formula'].sudo()
        f_rec = self.formula_id
        if self.save_in_catalog or self.target_mode == 'save_only':
            vals = {
                'name': self.formula_name or f"Fórmula: {self.expression}",
                'expression': self.expression,
                'component_type': self.component_type,
            }
            if f_rec:
                f_rec.write(vals)
            else:
                f_rec = Formula.search([('expression', '=', self.expression), ('component_type', '=', self.component_type)], limit=1)
                if not f_rec:
                    f_rec = Formula.create(vals)
            self.formula_id = f_rec.id

        applied_msg = f"Fórmula <code>{html.escape(self.expression)}</code> guardada en Catálogo Maestro (ID #{f_rec.id})."

        if self.target_mode == 'typology_line':
            if not self.typology_line_id:
                raise UserError(_('Seleccione la línea de receta técnica a actualizar.'))
            self.typology_line_id.write({
                'formula': self.expression,
                'formula_id': f_rec.id if f_rec else False,
                'multiplier': self.multiplier,
                'discount': self.discount_mm,
                'joint_type': self.joint_type,
            })
            applied_msg = f"Línea de receta <b>{html.escape(self.typology_line_id.display_name)}</b> actualizada con <code>{html.escape(self.expression)}</code>."
        elif self.target_mode == 'typology_new':
            if not self.typology_id or not self.piece_id or not self.product_id:
                raise UserError(_('Indique la Receta Técnica, la Pieza y el Insumo para agregar la línea.'))
            self.env['product.typology.line'].create({
                'typology_id': self.typology_id.id,
                'component_type': self.component_type,
                'piece_id': self.piece_id.id,
                'product_id': self.product_id.id,
                'formula': self.expression,
                'formula_id': f_rec.id if f_rec else False,
                'multiplier': self.multiplier,
                'discount': self.discount_mm,
                'joint_type': self.joint_type,
            })
            applied_msg = f"Nueva línea agregada en receta <b>{html.escape(self.typology_id.display_name)}</b>."
        elif self.target_mode == 'scheme_line':
            if not self.scheme_line_id:
                raise UserError(_('Seleccione la línea del diseño de ingeniería a actualizar.'))
            scheme = self.scheme_line_id.scheme_id
            self.scheme_line_id.write({
                'formula': self.expression,
                'formula_id': f_rec.id if f_rec else False,
                'multiplier': self.multiplier,
                'discount': self.discount_mm,
                'joint_type': self.joint_type,
            })
            if hasattr(scheme, 'action_recalculate'):
                scheme.with_context(innova_preserve_multipliers=True).action_recalculate()
            applied_msg = f"Línea de diseño <b>{html.escape(scheme.display_name)}</b> actualizada y recalculada."
        elif self.target_mode == 'scheme_new':
            if not self.scheme_id or not self.piece_id or not self.product_id:
                raise UserError(_('Indique el Diseño de Ingeniería, la Pieza y el Insumo para agregar la línea.'))
            self.env['product.scheme.line'].create({
                'scheme_id': self.scheme_id.id,
                'component_type': self.component_type,
                'piece_id': self.piece_id.id,
                'product_id': self.product_id.id,
                'formula': self.expression,
                'formula_id': f_rec.id if f_rec else False,
                'multiplier': self.multiplier,
                'discount': self.discount_mm,
                'joint_type': self.joint_type,
                'cost_price': self.product_id.standard_price or 0.0,
            })
            if hasattr(self.scheme_id, 'action_recalculate'):
                self.scheme_id.with_context(innova_preserve_multipliers=True).action_recalculate()
            applied_msg = f"Nueva línea inyectada en diseño <b>{html.escape(self.scheme_id.display_name)}</b> y recalculada."

        self.last_feedback_html = (
            '<div style="padding:10px 12px;background:#ecfdf5;border-left:4px solid #059669;border-radius:4px;color:#065f46;font-size:13px;">'
            f'<strong>✔ Aplicación Exitosa:</strong> {applied_msg}'
            '</div>'
        )
        return self._reopen_modal()
