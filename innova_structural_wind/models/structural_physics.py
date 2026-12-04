# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import ast
import math
import operator
from markupsafe import Markup
from odoo.addons.innova_pro_enterprise.models import product_scheme as _ps_mod

# Elastic Modulus E in kgf/cm²
ELASTIC_MODULUS_KGF_CM2 = {
    'aluminio': 700000.0,  # 70,000 MPa
    'pvc': 28000.0,        # 2,800 MPa
    'madera': 100000.0,    # 10,000 MPa
}

TERRAIN_EXPOSURE_FACTORS = {
    'urban': 0.85,
    'suburban': 1.00,
    'open_coastal': 1.25,
}

# Default reference moments of inertia (Ix_cm4, Iy_cm4, Wx_cm3) by series code
SERIE_DEFAULT_INERTIA = {
    'L20': (11.5, 4.2, 4.6),
    'L25': (18.5, 6.8, 6.4),
    'L30': (32.0, 11.4, 9.8),
    'SUP': (48.0, 15.2, 13.5),
    'PRB': (44.0, 14.0, 12.6),
    'MOD': (26.5, 9.5, 8.2),
    'HER': (14.0, 5.1, 5.2),
    'A30': (68.0, 21.0, 17.8),
    'PVC-60': (24.0, 9.0, 7.5),
    'PVC-C16-70': (38.0, 13.5, 11.0),
    'PVC-C16-82': (56.0, 18.0, 14.8),
    'RPT-65': (52.0, 16.5, 14.2),
    'RPT-75': (78.0, 24.0, 19.5),
    'RPT-LIFT': (135.0, 38.0, 29.0),
    'NA-VINYL': (30.0, 11.0, 9.0),
    'NA-ALU-TB': (58.0, 18.5, 15.2),
    'CW-STICK-50': (185.0, 46.0, 34.0),
    'SF-100': (145.0, 36.0, 28.5),
}


def innova_calc_wind_pressure(height_m=10.0, wind_speed_kmh=110.0, exposure='suburban'):
    """Compute design wind pressure in Pa and kgf/m² from building height z (m), basic wind speed (km/h), and terrain exposure."""
    z = max(1.0, float(height_m or 10.0))
    v_kmh = max(20.0, float(wind_speed_kmh or 110.0))
    v_ms = v_kmh / 3.6
    q0_pa = 0.613 * (v_ms ** 2)
    kz = max(0.85, ((max(z, 4.5) / 10.0) ** 0.22))
    ce = TERRAIN_EXPOSURE_FACTORS.get(exposure or 'suburban', 1.00)
    q_pa = round(q0_pa * kz * ce, 1)
    q_kgm2 = round(q_pa / 9.80665, 2)
    return q_pa, q_kgm2


def innova_calc_required_inertia(
    wind_pressure_pa,
    span_mm,
    tributary_width_mm,
    material_type='aluminio',
    deflection_ratio=200,
    provided_ix_cm4=0.0,
):
    """Compute required moment of inertia Ireq (cm^4) for a simply supported mullion/transom under uniform wind load:
        Ireq (cm^4) = (5 * q_kg_cm2 * b_cm * L_cm^4) / (384 * E_kg_cm2 * f_max_cm)
    Returns dictionary with required_ix_cm4, max_deflection_mm, actual_deflection_mm, safety_factor, status.
    """
    q_pa = max(50.0, float(wind_pressure_pa or 600.0))
    q_kgm2 = q_pa / 9.80665
    q_kg_cm2 = q_kgm2 / 10000.0  # 1 m² = 10,000 cm²

    L_mm = max(200.0, float(span_mm or 1500.0))
    b_mm = max(100.0, float(tributary_width_mm or 750.0))
    L_cm = L_mm / 10.0
    b_cm = b_mm / 10.0

    E_kg_cm2 = ELASTIC_MODULUS_KGF_CM2.get(material_type or 'aluminio', 700000.0)
    ratio = max(100.0, float(deflection_ratio or 200))

    f_max_cm = L_cm / ratio
    f_max_mm = L_mm / ratio

    numerator = 5.0 * q_kg_cm2 * b_cm * (L_cm ** 4)
    denominator = 384.0 * E_kg_cm2 * f_max_cm
    ireq_cm4 = numerator / denominator if denominator > 0 else 0.0

    prov_ix = max(0.0, float(provided_ix_cm4 or 0.0))
    if prov_ix > 0.0 and ireq_cm4 > 0.0:
        actual_def_mm = f_max_mm * (ireq_cm4 / prov_ix)
        sf = prov_ix / ireq_cm4
    elif prov_ix > 0.0:
        actual_def_mm = 0.0
        sf = 99.0
    else:
        actual_def_mm = 999.9
        sf = 0.0

    if prov_ix >= 1.15 * ireq_cm4:
        status = 'ok'
    elif prov_ix >= ireq_cm4:
        status = 'warning'
    else:
        status = 'fail'

    return {
        'wind_pressure_pa': round(q_pa, 1),
        'wind_pressure_kgm2': round(q_kgm2, 2),
        'critical_span_mm': round(L_mm, 1),
        'tributary_width_mm': round(b_mm, 1),
        'required_ix_cm4': round(ireq_cm4, 2),
        'provided_ix_cm4': round(prov_ix, 2),
        'max_allowable_deflection_mm': round(f_max_mm, 2),
        'actual_deflection_mm': round(actual_def_mm, 2),
        'safety_factor': round(sf, 2),
        'status': status,
    }


def _innova_eval_math_structural(expr_str, allowed_names=None):
    """Enhanced AST math evaluator exposing structural functions `innova_wind_pa(z, v, ce)` and `innova_ireq(q_pa, L_mm, b_mm, E, ratio)`."""
    variables = dict(allowed_names or {})
    safe_math_funcs = {
        'ceil': math.ceil,
        'floor': math.floor,
        'sqrt': math.sqrt,
        'sin': math.sin,
        'cos': math.cos,
        'tan': math.tan,
        'fabs': math.fabs,
        'round': round,
        'abs': abs,
        'min': min,
        'max': max,
        'int': int,
        'float': float,
        'innova_wind_pa': lambda z, v=110.0, ce=1.0: innova_calc_wind_pressure(z, v, 'suburban')[0] * float(ce),
        'innova_ireq': lambda q_pa, L_mm, b_mm, E=700000.0, ratio=200.0: (
            (5.0 * ((float(q_pa) / 9.80665) / 10000.0) * (float(b_mm) / 10.0) * ((float(L_mm) / 10.0) ** 4))
            / (384.0 * float(E) * ((float(L_mm) / 10.0) / float(ratio)))
        ),
    }
    ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }

    def _eval_node(node):
        if isinstance(node, ast.Expression):
            return _eval_node(node.body)
        if isinstance(node, ast.Constant):
            return float(node.value)
        if isinstance(node, ast.Num):
            return float(node.n)
        if isinstance(node, ast.Name):
            if node.id in variables and not hasattr(variables[node.id], '__name__'):
                return float(variables[node.id])
            raise ValueError(f"Variable desconocida: {node.id}")
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            return float(ops[type(node.op)](_eval_node(node.left), _eval_node(node.right)))
        if isinstance(node, ast.UnaryOp) and type(node.op) in ops:
            return float(ops[type(node.op)](_eval_node(node.operand)))
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                if node.func.value.id == 'math' and node.func.attr in safe_math_funcs:
                    args = [_eval_node(a) for a in node.args]
                    return float(safe_math_funcs[node.func.attr](*args))
            elif isinstance(node.func, ast.Name) and node.func.id in safe_math_funcs:
                args = [_eval_node(a) for a in node.args]
                return float(safe_math_funcs[node.func.id](*args))
            raise ValueError("Funcion no soportada")
        raise ValueError("Expresion no soportada")

    tree = ast.parse(str(expr_str).strip(), mode='eval')
    return _eval_node(tree)


# Hook structural functions into core AST evaluator seamlessly
_ps_mod._innova_eval_math = _innova_eval_math_structural


def render_structural_report_html(res_dict, profile_name='', serie_name='', material_type='aluminio', ratio_str='200'):
    st = res_dict.get('status', 'ok')
    if st == 'ok':
        badge_bg, badge_txt = '#16a34a', 'APROBADO (SEMÁFORO VERDE)'
    elif st == 'warning':
        badge_bg, badge_txt = '#d97706', 'AL LÍMITE (SEMÁFORO ÁMBAR)'
    else:
        badge_bg, badge_txt = '#dc2626', 'ALERTA ESTRUCTURAL: FLECHA EXCEDIDA (SEMÁFORO ROJO)'

    html = f"""
    <div style="border:1px solid #cbd5e1; border-left:5px solid {badge_bg}; border-radius:8px; padding:12px; background:#ffffff; font-family:sans-serif; font-size:12px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; border-bottom:1px solid #e2e8f0; padding-bottom:6px;">
            <div>
                <strong style="font-size:13px; color:#0f172a;">Memoria Rápida de Verificación Estructural (Flexión por Viento)</strong>
                <div style="font-size:11px; color:#64748b;">Serie: <b>{serie_name or 'N/A'}</b> · Material: <b>{(material_type or 'aluminio').upper()}</b> · Perfil Evaluado: <b>{profile_name or 'Estándar de Serie'}</b></div>
            </div>
            <span style="background:{badge_bg}; color:#ffffff; padding:3px 10px; border-radius:12px; font-weight:bold; font-size:11px;">{badge_txt}</span>
        </div>
        <table class="table table-sm table-bordered mb-0" style="font-size:11.5px;">
            <thead class="table-light">
                <tr>
                    <th>Presión Viento (q)</th>
                    <th>Luz Crítica (L)</th>
                    <th>Ancho Tributario (b)</th>
                    <th>Criterio Flecha</th>
                    <th>Inercia Requerida (Ireq)</th>
                    <th>Inercia Provista (Ix)</th>
                    <th>Flecha Real vs Máx.</th>
                    <th>Factor Seg. (FS)</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td><b>{res_dict['wind_pressure_pa']:.1f} Pa</b><br/><small>({res_dict['wind_pressure_kgm2']:.2f} kgf/m²)</small></td>
                    <td><b>{res_dict['critical_span_mm']:.0f} mm</b></td>
                    <td><b>{res_dict['tributary_width_mm']:.0f} mm</b></td>
                    <td><b>L / {ratio_str}</b><br/><small>(f_máx = {res_dict['max_allowable_deflection_mm']:.2f} mm)</small></td>
                    <td style="color:#1e3a8a; font-weight:bold;">{res_dict['required_ix_cm4']:.2f} cm⁴</td>
                    <td style="color:{badge_bg}; font-weight:bold;">{res_dict['provided_ix_cm4']:.2f} cm⁴</td>
                    <td style="color:{badge_bg}; font-weight:bold;">{res_dict['actual_deflection_mm']:.2f} / {res_dict['max_allowable_deflection_mm']:.2f} mm</td>
                    <td><b>{res_dict['safety_factor']:.2f}x</b></td>
                </tr>
            </tbody>
        </table>
    </div>
    """
    return Markup(html)
