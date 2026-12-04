# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import math
from markupsafe import Markup
from odoo import api, fields, models, _


class ProductSchemeDesignThermalAcoustic(models.Model):
    _inherit = 'product.scheme.design'

    # Geometric Area & Perimeter Decomposition (ISO 10077-1)
    window_total_area_m2 = fields.Float(
        string='Área Total Ventana Aw (m²)',
        compute='_compute_thermal_acoustic_performance',
        store=True,
        digits=(10, 3),
    )
    frame_area_af_m2 = fields.Float(
        string='Área Proyectada Marco Af (m²)',
        compute='_compute_thermal_acoustic_performance',
        store=True,
        digits=(10, 3),
    )
    glass_area_ag_m2 = fields.Float(
        string='Área Visible Vidrio Ag (m²)',
        compute='_compute_thermal_acoustic_performance',
        store=True,
        digits=(10, 3),
    )
    glass_edge_perimeter_lg_m = fields.Float(
        string='Perímetro Borde Vidrio lg (m)',
        compute='_compute_thermal_acoustic_performance',
        store=True,
        digits=(10, 2),
    )

    # Effective Physical Input Parameters (Auto-resolved from Serie & Glass/DVH, or manually overridable)
    override_thermal_acoustic = fields.Boolean(
        string='Sobrescribir Parámetros Físicos Manualmente',
        default=False,
    )
    effective_uf_w_m2k = fields.Float(
        string='Uf Marco Aplicado (W/m²K)',
        compute='_compute_thermal_acoustic_performance',
        inverse='_inverse_manual_thermal_params',
        store=True,
        digits=(10, 2),
    )
    effective_ug_w_m2k = fields.Float(
        string='Ug Vidrio Aplicado (W/m²K)',
        compute='_compute_thermal_acoustic_performance',
        inverse='_inverse_manual_thermal_params',
        store=True,
        digits=(10, 2),
    )
    effective_psi_w_mk = fields.Float(
        string='Ψ Intercalario Aplicado (W/mK)',
        compute='_compute_thermal_acoustic_performance',
        inverse='_inverse_manual_thermal_params',
        store=True,
        digits=(10, 3),
    )
    effective_g_factor = fields.Float(
        string='Factor Solar Vidrio g',
        compute='_compute_thermal_acoustic_performance',
        store=True,
        digits=(10, 2),
    )
    effective_glass_rw_db = fields.Float(
        string='Rw Vidrio Aplicado (dB)',
        compute='_compute_thermal_acoustic_performance',
        store=True,
        digits=(10, 1),
    )
    effective_frame_rw_db = fields.Float(
        string='Rw Marco Aplicado (dB)',
        compute='_compute_thermal_acoustic_performance',
        store=True,
        digits=(10, 1),
    )

    # Normative Output Results (ISO 10077-1, NFRC, ISO 717-1)
    uw_window_w_m2k = fields.Float(
        string='Transmitancia Térmica Global Uw (W/m²K)',
        compute='_compute_thermal_acoustic_performance',
        store=True,
        digits=(10, 2),
    )
    uw_nfrc_btu = fields.Float(
        string='U-Factor NFRC (BTU/h·ft²·°F)',
        compute='_compute_thermal_acoustic_performance',
        store=True,
        digits=(10, 3),
    )
    shgc_effective = fields.Float(
        string='SHGC Global Ventana (Factor Solar Efectivo)',
        compute='_compute_thermal_acoustic_performance',
        store=True,
        digits=(10, 2),
    )
    rw_window_db = fields.Float(
        string='Aislamiento Acústico Global Rw (dB)',
        compute='_compute_thermal_acoustic_performance',
        store=True,
        digits=(10, 1),
    )

    # Energy Rating & LEED / EDGE Tender Targets
    energy_efficiency_class = fields.Selection([
        ('A+++', 'A+++ (Pasiva / Uw ≤ 1.00)'),
        ('A++', 'A++ (Ultra Eficiente / Uw ≤ 1.30)'),
        ('A+', 'A+ (Alta Eficiencia / Uw ≤ 1.60)'),
        ('A', 'A (Eficiente / Uw ≤ 2.00)'),
        ('B', 'B (Estándar Mejorado / Uw ≤ 2.50)'),
        ('C', 'C (Moderado / Uw ≤ 3.20)'),
        ('D', 'D (Básico / Uw ≤ 4.20)'),
        ('E', 'E (Sin Rotura / Monolítico / Uw > 4.20)'),
    ], string='Clase Eficiencia Energética', compute='_compute_thermal_acoustic_performance', store=True)

    target_max_uw = fields.Float(
        string='Objetivo Proyecto Uw Máx. (W/m²K)',
        default=2.20,
        digits=(10, 2),
    )
    target_min_rw = fields.Float(
        string='Objetivo Proyecto Rw Mín. (dB)',
        default=35.0,
        digits=(10, 1),
    )
    thermal_compliance_status = fields.Selection([
        ('pass', 'CUMPLE PLIEGO TÉRMICO (LEED / EDGE)'),
        ('fail', 'NO CUMPLE Uw MÁXIMO'),
    ], string='Cumplimiento Térmico', compute='_compute_thermal_acoustic_performance', store=True)
    acoustic_compliance_status = fields.Selection([
        ('pass', 'CUMPLE PLIEGO ACÚSTICO (ISO 717-1)'),
        ('fail', 'NO CUMPLE Rw MÍNIMO'),
    ], string='Cumplimiento Acústico', compute='_compute_thermal_acoustic_performance', store=True)

    thermal_acoustic_badge_html = fields.Html(
        string='Etiqueta Energética y Acústica',
        compute='_compute_thermal_acoustic_performance',
        sanitize=False,
    )

    def _inverse_manual_thermal_params(self):
        # Allows explicit user override when override_thermal_acoustic is enabled
        pass

    @api.depends(
        'width_std', 'height_std', 'leaf_count', 'material_type',
        'serie_id', 'serie_id.uf_frame_w_m2k', 'serie_id.frame_projected_width_mm', 'serie_id.frame_rw_db',
        'glazing_spec_mode', 'effective_glass_thickness_mm',
        'div_v_config', 'div_h_config',
        'line_ids', 'line_ids.product_id', 'line_ids.component_type',
        'override_thermal_acoustic', 'target_max_uw', 'target_min_rw',
    )
    def _compute_thermal_acoustic_performance(self):
        for rec in self:
            w_m = max(0.25, float(rec.width_std or 1200.0) / 1000.0)
            h_m = max(0.25, float(rec.height_std or 1200.0) / 1000.0)
            aw = w_m * h_m

            # Frame projected width and Uf/Rw from serie
            proj_w_m = float(rec.serie_id.frame_projected_width_mm if rec.serie_id else 75.0) / 1000.0
            leaves = max(1, int(rec.leaf_count or 1))
            v_divs = len([x for x in (rec.div_v_config or '').split(',') if x.strip()])
            h_divs = len([x for x in (rec.div_h_config or '').split(',') if x.strip()])

            # Projected frame area Af (outer perimeter + internal mullions/transoms + meeting stiles)
            perim_ext = 2.0 * (w_m + h_m)
            internal_bars_len = (max(0, leaves - 1) + v_divs) * h_m + h_divs * w_m
            af = min(aw * 0.65, (perim_ext + internal_bars_len) * proj_w_m)
            ag = max(0.05, aw - af)

            # Total glass edge perimeter lg (sum of perimeters of each glazed pane)
            panes_x = max(1, leaves + v_divs)
            panes_y = max(1, 1 + h_divs)
            pane_w = max(0.10, (w_m - (panes_x + 1) * proj_w_m) / panes_x)
            pane_h = max(0.10, (h_m - (panes_y + 1) * proj_w_m) / panes_y)
            lg = panes_x * panes_y * 2.0 * (pane_w + pane_h)

            rec.window_total_area_m2 = round(aw, 3)
            rec.frame_area_af_m2 = round(af, 3)
            rec.glass_area_ag_m2 = round(ag, 3)
            rec.glass_edge_perimeter_lg_m = round(lg, 2)

            # Resolve Uf and Rw_frame
            if rec.serie_id:
                uf = float(rec.serie_id.uf_frame_w_m2k or 2.40)
                rw_f = float(rec.serie_id.frame_rw_db or 34.0)
            else:
                mat = rec.material_type or 'aluminio'
                uf = 1.35 if mat == 'pvc' else (1.45 if mat == 'madera' else 3.80)
                rw_f = 36.0 if mat in ('pvc', 'madera') else 32.0

            # Resolve Ug, Psi, g, and Rw_glass from DVH composition or glass line
            is_dvh = (getattr(rec, 'glazing_spec_mode', 'simple') == 'dvh')
            dvh_comp = False
            for line in rec.line_ids:
                if getattr(line, 'dvh_composition_id', False):
                    dvh_comp = line.dvh_composition_id
                    break

            if dvh_comp:
                ug = float(dvh_comp.ug_glass_w_m2k or 2.70)
                psi = float(dvh_comp.spacer_psi_w_mk or 0.060)
                g_val = float(dvh_comp.solar_factor_g or 0.62)
                rw_g = float(dvh_comp.glass_rw_db or 32.0)
            elif is_dvh:
                ug = 2.60
                psi = 0.060
                g_val = 0.62
                rw_g = 33.0
            else:
                glass_line = rec.line_ids.filtered(lambda l: l.component_type == 'vidrio')[:1]
                if glass_line and glass_line.product_id:
                    pt = glass_line.product_id.product_tmpl_id
                    ug = float(pt.ug_glass_w_m2k or 5.70)
                    g_val = float(pt.solar_factor_g or 0.82)
                    rw_g = float(pt.glass_rw_db or 29.0)
                else:
                    thick = float(getattr(rec, 'effective_glass_thickness_mm', 6.0) or 6.0)
                    ug = 5.70 if thick <= 6.0 else 5.50
                    g_val = 0.82 if thick <= 6.0 else 0.78
                    # Mass law approximation for monolithic glass Rw ~ 20*log10(m) + 10
                    mass_kg_m2 = max(10.0, thick * 2.5)
                    rw_g = round(min(38.0, 18.0 * math.log10(mass_kg_m2) + 8.0), 1)
                psi = 0.0  # No spacer edge thermal bridge in single glazing

            if rec.override_thermal_acoustic and rec.effective_uf_w_m2k > 0.0:
                uf = rec.effective_uf_w_m2k
            if rec.override_thermal_acoustic and rec.effective_ug_w_m2k > 0.0:
                ug = rec.effective_ug_w_m2k
            if rec.override_thermal_acoustic and rec.effective_psi_w_mk >= 0.0:
                psi = rec.effective_psi_w_mk

            rec.effective_uf_w_m2k = round(uf, 2)
            rec.effective_ug_w_m2k = round(ug, 2)
            rec.effective_psi_w_mk = round(psi, 3)
            rec.effective_g_factor = round(g_val, 2)
            rec.effective_glass_rw_db = round(rw_g, 1)
            rec.effective_frame_rw_db = round(rw_f, 1)

            # ISO 10077-1 Formula: Uw = (Ag*Ug + Af*Uf + lg*Psi) / (Ag + Af)
            denom = max(0.05, ag + af)
            uw = (ag * ug + af * uf + lg * psi) / denom
            rec.uw_window_w_m2k = round(uw, 2)
            rec.uw_nfrc_btu = round(uw * 0.17611, 3)
            rec.shgc_effective = round(g_val * (ag / max(0.05, aw)), 2)

            # ISO 717-1 Logarithmic Acoustic Combination
            tau_g = ag * (10.0 ** (-rw_g / 10.0))
            tau_f = af * (10.0 ** (-rw_f / 10.0))
            rw_win = -10.0 * math.log10(max(1e-9, (tau_g + tau_f) / denom))
            rec.rw_window_db = round(rw_win, 1)

            # Energy Efficiency Rating (A+++ to E)
            if uw <= 1.00:
                e_class = 'A+++'
            elif uw <= 1.30:
                e_class = 'A++'
            elif uw <= 1.60:
                e_class = 'A+'
            elif uw <= 2.00:
                e_class = 'A'
            elif uw <= 2.50:
                e_class = 'B'
            elif uw <= 3.20:
                e_class = 'C'
            elif uw <= 4.20:
                e_class = 'D'
            else:
                e_class = 'E'
            rec.energy_efficiency_class = e_class

            t_uw = float(rec.target_max_uw or 2.20)
            t_rw = float(rec.target_min_rw or 35.0)
            rec.thermal_compliance_status = 'pass' if uw <= t_uw else 'fail'
            rec.acoustic_compliance_status = 'pass' if rw_win >= t_rw else 'fail'

            badge_colors = {
                'A+++': '#00843d', 'A++': '#19a149', 'A+': '#52b848',
                'A': '#9aca3c', 'B': '#fff200', 'C': '#fdb913',
                'D': '#f37021', 'E': '#ed1c24',
            }
            c_hex = badge_colors.get(e_class, '#1e293b')
            txt_col = '#111827' if e_class in ('A', 'B') else '#ffffff'
            th_badge = (
                "<span class='badge text-bg-success'>CUMPLE TÉRMICO LEED/EDGE</span>"
                if rec.thermal_compliance_status == 'pass'
                else "<span class='badge text-bg-danger'>EXCEDE Uw OBJETIVO</span>"
            )
            ac_badge = (
                "<span class='badge text-bg-success'>CUMPLE ACÚSTICO ISO 717-1</span>"
                if rec.acoustic_compliance_status == 'pass'
                else "<span class='badge text-bg-warning'>BAJO Rw OBJETIVO</span>"
            )
            rec.thermal_acoustic_badge_html = Markup(f"""
                <div class="d-flex flex-wrap align-items-center justify-content-between gap-3 p-3 border rounded bg-light">
                    <div class="d-flex align-items-center gap-3">
                        <div style="background:{c_hex}; color:{txt_col}; font-weight:800; font-size:1.35rem; padding:8px 16px; border-radius:6px;">
                            CLASE {e_class}
                        </div>
                        <div>
                            <div class="fw-bold">Transmitancia Global Uw: <span class="text-primary">{uw:.2f} W/m²K</span> ({rec.uw_nfrc_btu:.3f} NFRC)</div>
                            <div class="small text-muted">Uf={uf:.2f} · Ug={ug:.2f} · Ψ={psi:.3f} · SHGC={rec.shgc_effective:.2f}</div>
                        </div>
                    </div>
                    <div>
                        <div class="fw-bold">Aislamiento Acústico Rw: <span class="text-dark">{rw_win:.1f} dB</span></div>
                        <div class="mt-1 d-flex gap-1">{th_badge} {ac_badge}</div>
                    </div>
                </div>
            """)

    def action_print_thermal_acoustic_certificate(self):
        self.ensure_one()
        return self.env.ref('innova_thermal_acoustic_lab.action_report_thermal_acoustic_certificate').report_action(self)
