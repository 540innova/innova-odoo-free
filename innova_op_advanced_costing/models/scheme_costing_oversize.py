# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import math
from odoo import api, fields, models, _


def split_oversized_profile_cuts(cuts, bar_length=6000.0, bar_trim=10.0):
    """Split any single cut longer than `usable_len = bar_length - 2*bar_trim` into full usable bars + splice segment."""
    bar_len = max(100.0, float(bar_length or 6000.0))
    trim = max(0.0, float(bar_trim if bar_trim is not None else 10.0))
    usable_len = max(50.0, bar_len - (2.0 * trim))

    expanded = []
    for raw_c in (cuts or []):
        rem = float(raw_c or 0.0)
        if rem <= 0.0:
            continue
        while rem > usable_len + 1e-6:
            expanded.append(round(usable_len, 1))
            rem -= usable_len
        if rem > 0.0:
            expanded.append(round(rem, 1))
    return expanded


class ProductSchemeDesignOpCostingInherit(models.Model):
    _inherit = 'product.scheme.design'

    labor_calculation_mode = fields.Selection([
        ('percent', 'Porcentaje sobre Materiales (%)'),
        ('fixed_plus_m2', 'Fijo por Abertura + Variable por m² (OP 2.1)'),
        ('by_tasks_minutes', 'Por Tareas y Tiempos Estándar en Minutos (P1–P10)'),
    ], string='Modalidad Mano de Obra', default='percent', required=True, tracking=True)

    labor_fixed_per_unit = fields.Float(
        string='MO Fija por Abertura',
        default=0.0,
        digits=(10, 2),
        help='Importe fijo base por cada unidad de abertura (ej. 70.00 Bs) sumado a MO por m².',
    )
    labor_total_minutes = fields.Float(
        string='Tiempo Estimado Taller (min)',
        compute='_compute_financials_local',
        store=True,
        digits=(10, 1),
    )
    equalize_scrap_to_waste = fields.Boolean(
        string='Igualar Recuperos a Rezagos (No Generar Retazos)',
        default=False,
        help='Útil para colores especiales: evita generar retazos en WH/Stock/Retazos y minimiza el desperdicio neto.',
    )

    def _compute_tasks_minutes_labor_cost(self, qty, area_m2_total):
        """Compute total workshop labor minutes and monetary cost from `innova.labor.task.rate` P1-P10."""
        self.ensure_one()
        self.env['innova.labor.task.rate'].sudo()._ensure_default_labor_tasks()
        TaskRate = self.env['innova.labor.task.rate'].sudo()
        rates = TaskRate.search([('active', '=', True)])
        by_cat = {}
        for r in rates:
            by_cat.setdefault(r.task_category, []).append(r)

        def _pick_rate(cat, weight_kg_m=0.5, joint='straight_90'):
            cands = by_cat.get(cat, [])
            if not cands:
                return 0.0, 0.0
            wband = 'light' if weight_kg_m < 0.35 else ('medium' if weight_kg_m <= 0.75 else 'heavy')
            for r in cands:
                if (r.weight_band in ('all', wband)) and (r.joint_filter in ('all', joint)):
                    if r.weight_band == wband or r.joint_filter == joint:
                        return r.standard_minutes, r.unit_task_cost
            r0 = cands[0]
            return r0.standard_minutes, r0.unit_task_cost

        tot_mins = 0.0
        tot_cost = 0.0

        for line in self.line_ids:
            mult_total = max(1, int(line.multiplier or 1)) * qty
            if line.component_type == 'perfil':
                w_kg = float(line.product_id.weight if line.product_id else 0.5) or 0.5
                jtype = getattr(line, 'joint_type', 'straight_90') or 'straight_90'
                is_bead = 'junquillo' in ((line.piece_id.name if line.piece_id else '') or '').lower()
                if is_bead:
                    m_u, c_u = _pick_rate('p6_glazing_bead', w_kg, jtype)
                    meters = float(line.calculated_value or 0.0)
                    tot_mins += m_u * meters
                    tot_cost += c_u * meters
                else:
                    m_u, c_u = _pick_rate('p1_cut_profile', w_kg, jtype)
                    tot_mins += m_u * mult_total
                    tot_cost += c_u * mult_total
            elif line.component_type == 'herraje':
                m_u, c_u = _pick_rate('p3_hardware_install')
                tot_mins += m_u * mult_total
                tot_cost += c_u * mult_total
            elif line.component_type == 'vidrio':
                m_u, c_u = _pick_rate('p4_glass_glaze')
                m2_val = float(line.calculated_value or 0.0)
                tot_mins += m_u * m2_val
                tot_cost += c_u * m2_val
            else:
                m_u, c_u = _pick_rate('p5_gasket_felpa')
                lin_m = float(line.calculated_value or 0.0)
                tot_mins += m_u * lin_m
                tot_cost += c_u * lin_m

        # Add P9 QC/Assembly per opening
        m_qc, c_qc = _pick_rate('p9_qc_dispatch')
        tot_mins += m_qc * qty
        tot_cost += c_qc * qty
        return round(tot_mins, 1), round(tot_cost, 2)

    def _compute_financials_local(self):
        super()._compute_financials_local()
        for rec in self:
            mode = rec.labor_calculation_mode or 'percent'
            if mode == 'percent':
                rec.labor_total_minutes = 0.0
                continue

            qty = rec.quotation_qty if rec.quotation_qty > 0 else 1
            area_m2_unit = (rec.width_std * rec.height_std) / 1000000.0
            area_m2_total = area_m2_unit * qty
            base_mat_cost = sum(line.subtotal_cost for line in rec.line_ids)

            if mode == 'fixed_plus_m2':
                new_labor = (float(rec.labor_fixed_per_unit or 0.0) * qty) + (area_m2_total * float(rec.labor_cost_m2 or 0.0))
                rec.labor_total_minutes = 0.0
            else:
                mins, new_labor = rec._compute_tasks_minutes_labor_cost(qty, area_m2_total)
                rec.labor_total_minutes = mins

            rec.labor_cost = round(new_labor, 2)
            com_fixed = area_m2_total * rec.commission_m2
            t_cost = rec.material_cost + rec.labor_cost + rec.admin_cost + rec.indirect_cost + com_fixed
            rec.total_cost = t_cost
            if not rec.is_price_locked:
                margin_factor = 1 - (rec.margin_percent / 100.0) - (rec.commission_percent / 100.0)
                if margin_factor <= 0:
                    margin_factor = 0.01
                total_price = t_cost / margin_factor
                com_var = total_price * (rec.commission_percent / 100.0)
                rec.commission_cost = com_fixed + com_var
                rec.profit_amount = total_price - t_cost - com_var
                rec.suggested_price = total_price / qty if qty > 0 else total_price


class SaleOrderOversized1DCutsInherit(models.Model):
    _inherit = 'sale.order'

    equalize_scrap_to_waste = fields.Boolean(
        string='Igualar Recuperos a Rezagos (Sin Retazos en Obra)',
        default=False,
    )

    def _pack_profiles_1d(self, cuts, bar_length=6000.0, saw_kerf=5.0, bar_trim=10.0, product=None, color=None):
        """Split any oversized cuts (> bar_length - 2*bar_trim) before invoking 1D FFD bin packing."""
        split_cuts = split_oversized_profile_cuts(cuts, bar_length=bar_length, bar_trim=bar_trim)
        return super()._pack_profiles_1d(
            split_cuts,
            bar_length=bar_length,
            saw_kerf=saw_kerf,
            bar_trim=bar_trim,
            product=product,
            color=color,
        )

    def action_open_purchase_consolidation_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Consolidar Compras por Proveedor y Embalaje'),
            'res_model': 'innova.purchase.consolidation.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_sale_order_id': self.id},
        }
