# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import ast
import math
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

ALLOWED_FUNCS = {
    'min': min,
    'max': max,
    'round': round,
    'abs': abs,
    'ceil': math.ceil,
    'floor': math.floor,
    'sqrt': math.sqrt,
    'sin': lambda deg: math.sin(math.radians(deg)),
    'cos': lambda deg: math.cos(math.radians(deg)),
    'tan': lambda deg: math.tan(math.radians(deg)),
}


def safe_eval_parametric(expr, context_vars):
    """Evalúa expresiones paramétricas de cerramientos (soporta 'W - 60' y 'Av=... | Hv=...')."""
    raw = (expr or '').strip()
    if not raw:
        return {'mode': 'linear', 'value': 0.0, 'av': 0.0, 'hv': 0.0, 'area_m2': 0.0}

    env_vars = dict(context_vars)
    if '|' in raw:
        parts = [p.strip() for p in raw.split('|') if p.strip()]
        av = hv = 0.0
        for idx, p in enumerate(parts[:2]):
            rhs = p.split('=', 1)[1].strip() if '=' in p else p
            val = _eval_single_ast(rhs, env_vars)
            if idx == 0:
                av = val
                env_vars['Av'] = av
            else:
                hv = val
                env_vars['Hv'] = hv
        area_m2 = round((max(0.0, av) * max(0.0, hv)) / 1_000_000.0, 4)
        return {'mode': 'glass', 'value': area_m2, 'av': round(av, 2), 'hv': round(hv, 2), 'area_m2': area_m2}

    rhs = raw.split('=', 1)[1].strip() if '=' in raw else raw
    val = _eval_single_ast(rhs, env_vars)
    return {'mode': 'linear', 'value': round(val, 2), 'av': round(val, 2), 'hv': 0.0, 'area_m2': 0.0}


def _eval_single_ast(code_str, env_vars):
    tree = ast.parse(code_str, mode='eval')

    def _visit(node):
        if isinstance(node, ast.Expression):
            return _visit(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id in env_vars:
                return float(env_vars[node.id])
            raise ValueError(_("Variable no reconocida: '%s'") % node.id)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            v = _visit(node.operand)
            return v if isinstance(node.op, ast.UAdd) else -v
        if isinstance(node, ast.BinOp):
            left = _visit(node.left)
            right = _visit(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                if right == 0:
                    raise ValueError(_("División por cero en la fórmula."))
                return left / right
            if isinstance(node.op, ast.Pow):
                return left ** right
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fname = node.func.id
            if fname in ALLOWED_FUNCS:
                args = [_visit(a) for a in node.args]
                return float(ALLOWED_FUNCS[fname](*args))
            raise ValueError(_("Función no permitida: '%s'") % fname)
        raise ValueError(_("Operación no soportada en fórmula: %s") % ast.dump(node))

    return _visit(tree)


class InnovaFormulaStudioExtend(models.Model):
    _inherit = 'innova.formula'

    category_role = fields.Selection([
        ('frame', 'Marco Perimetral'),
        ('sash', 'Hoja / Batiente'),
        ('meeting', 'Encuentro Central / Traslape'),
        ('mullion', 'Montante / Travesaño'),
        ('glazing_bead', 'Junquillo / Contravidrio'),
        ('glass', 'Paño de Vidrio / DVH'),
        ('seal_hardware', 'Felpa, Burlete o Herraje'),
    ], string='Rol Constructivo', default='frame')
    notes = fields.Text(string='Descripción Técnica / Descuentos Aplicados')
    sample_w_mm = fields.Float(string='W Prueba (mm)', default=1500.0)
    sample_h_mm = fields.Float(string='H Prueba (mm)', default=1200.0)
    sample_preview = fields.Char(string='Vista Previa (1500x1200)', compute='_compute_sample_preview')

    @api.constrains('expression')
    def _check_expression_syntax(self):
        test_ctx = {
            'W': 1500.0, 'A': 1500.0, 'H': 1200.0,
            'O': 25.0, 'GP': 12.0, 'PC': 4.0, 'EE': 20.0,
            'N': 2.0, 'Av': 700.0, 'Hv': 1100.0,
        }
        for rec in self:
            if rec.expression:
                try:
                    safe_eval_parametric(rec.expression, test_ctx)
                except Exception as exc:
                    raise ValidationError(_("Fórmula inválida '%s': %s") % (rec.expression, exc))

    @api.depends('expression', 'sample_w_mm', 'sample_h_mm')
    def _compute_sample_preview(self):
        for rec in self:
            ctx = {
                'W': rec.sample_w_mm or 1500.0,
                'A': rec.sample_w_mm or 1500.0,
                'H': rec.sample_h_mm or 1200.0,
                'O': 25.0, 'GP': 12.0, 'PC': 4.0, 'EE': 20.0,
                'N': 2.0, 'Av': 700.0, 'Hv': 1100.0,
            }
            try:
                res = safe_eval_parametric(rec.expression, ctx)
                if res['mode'] == 'glass':
                    rec.sample_preview = f"Av={res['av']} mm | Hv={res['hv']} mm ({res['area_m2']} m²)"
                else:
                    rec.sample_preview = f"{res['value']} mm / ud"
            except Exception as exc:
                rec.sample_preview = f"Error: {exc}"

    def action_open_simulator_from_formula(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Simulador e Inyector de Fórmula'),
            'res_model': 'innova.formula.studio.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_formula_id': self.id,
                'default_formula_name': self.name,
                'default_component_type': self.component_type or 'perfil',
                'default_expression': self.expression or 'W',
            },
        }


class ProductTypologyLineFormulaExt(models.Model):
    _inherit = 'product.typology.line'

    def action_open_formula_studio(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Generador y Simulador de Fórmula (Receta)'),
            'res_model': 'innova.formula.studio.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_target_mode': 'typology_line',
                'default_typology_line_id': self.id,
                'default_typology_id': self.typology_id.id,
                'default_serie_id': self.typology_id.serie_id.id,
                'default_component_type': self.component_type or 'perfil',
                'default_expression': self.formula or (self.formula_id.expression if self.formula_id else 'W'),
                'default_multiplier': self.multiplier or 1,
                'default_discount_mm': self.discount or 0.0,
            },
        }


class ProductSchemeLineFormulaExt(models.Model):
    _inherit = 'product.scheme.line'

    def action_open_formula_studio(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Generador y Simulador de Fórmula (Diseño Ingeniería)'),
            'res_model': 'innova.formula.studio.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_target_mode': 'scheme_line',
                'default_scheme_line_id': self.id,
                'default_scheme_id': self.scheme_id.id,
                'default_serie_id': self.scheme_id.serie_id.id,
                'default_width_mm': self.scheme_id.width_std or 1500.0,
                'default_height_mm': self.scheme_id.height_std or 1200.0,
                'default_component_type': self.component_type or 'perfil',
                'default_expression': self.formula or (self.formula_id.expression if self.formula_id else 'W'),
                'default_multiplier': self.multiplier or 1,
                'default_discount_mm': self.discount or 0.0,
            },
        }
