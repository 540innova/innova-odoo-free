# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class InnovaOffcutMatchWizard(models.TransientModel):
    _name = 'innova.offcut.match.wizard'
    _description = 'Buscador y Reservador de Retazos Compatibles'

    sale_order_id = fields.Many2one('sale.order', string='Pedido / Obra')
    mo_id = fields.Many2one('mrp.production', string='Orden de Fabricación')
    allow_rotation_2d = fields.Boolean(string='Permitir Rotación 90° en Vidrio (2D)', default=True)

    # Filtros manuales opcionales si se busca ad-hoc
    filter_product_id = fields.Many2one('product.product', string='Filtrar Producto')
    filter_color_id = fields.Many2one('innova.color', string='Filtrar Color')
    min_req_length_mm = fields.Float(string='Largo Mínimo Requerido (mm)', default=0.0)
    min_req_width_mm = fields.Float(string='Ancho Mínimo 2D (mm)', default=0.0)
    min_req_height_mm = fields.Float(string='Alto Mínimo 2D (mm)', default=0.0)

    line_ids = fields.One2many('innova.offcut.match.wizard.line', 'wizard_id', string='Retazos Compatibles Encontrados')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        sale_id = res.get('sale_order_id') or self.env.context.get('default_sale_order_id')
        mo_id = res.get('mo_id') or self.env.context.get('default_mo_id')
        reqs = self._collect_requirements(sale_id=sale_id, mo_id=mo_id)
        matches = self._find_matching_offcuts(reqs, allow_rotation=True)
        if matches:
            res['line_ids'] = [
                (0, 0, {'offcut_id': oc.id, 'select_to_reserve': True, 'match_reason': reason})
                for oc, reason in matches
            ]
        return res

    @api.model
    def _collect_requirements(self, sale_id=False, mo_id=False):
        """Extract required products, colors and cut dimensions from sale.order (via scheme lines) or mrp.production."""
        reqs = []
        if sale_id:
            order = self.env['sale.order'].browse(sale_id)
            for sl in order.order_line.filtered(lambda l: l.innova_scheme_id):
                scheme = sl.innova_scheme_id
                color_id = sl.innova_color_id.id if sl.innova_color_id else (scheme.innova_color_id.id if scheme.innova_color_id else False)
                for pl in scheme.line_ids:
                    if not pl.product_id:
                        continue
                    ctype = getattr(pl, 'component_type', '') or ''
                    cw = getattr(pl, 'cut_width', 0.0) or 0.0
                    ch = getattr(pl, 'cut_height', 0.0) or 0.0
                    if ctype == 'glass' or (cw > 0 and ch > 0):
                        reqs.append({
                            'product_id': pl.product_id.id,
                            'offcut_type': 'sheet_2d',
                            'req_width': cw or sl.innova_width or 0.0,
                            'req_height': ch or sl.innova_height or 0.0,
                            'req_length': 0.0,
                            'color_id': False,
                            'label': f"{scheme.name} ({int(cw)}×{int(ch)} mm)",
                        })
                    else:
                        length = cw or ch or ((getattr(pl, 'calculated_value', 0.0) or 0.0) * 1000.0)
                        reqs.append({
                            'product_id': pl.product_id.id,
                            'offcut_type': 'linear_1d',
                            'req_length': length,
                            'req_width': 0.0,
                            'req_height': 0.0,
                            'color_id': color_id,
                            'label': f"{scheme.name} ({int(length)} mm)",
                        })
        if mo_id:
            mo = self.env['mrp.production'].browse(mo_id)
            mo_color = mo.innova_color_id.id if hasattr(mo, 'innova_color_id') and mo.innova_color_id else False
            for mv in mo.move_raw_ids:
                if mv.product_id:
                    reqs.append({
                        'product_id': mv.product_id.id,
                        'offcut_type': 'linear_1d',
                        'req_length': (mv.product_uom_qty or 0.0) * 1000.0 if mv.product_uom.name in ('m', 'M', 'Meter', 'Metro') else 0.0,
                        'req_width': 0.0,
                        'req_height': 0.0,
                        'color_id': mo_color,
                        'label': f"MO {mo.name}",
                    })
        return reqs

    @api.model
    def _find_matching_offcuts(self, reqs, allow_rotation=True):
        available = self.env['innova.offcut'].search([('state', '=', 'available')])
        seen = set()
        results = []
        if not reqs:
            return results
        for oc in available:
            if oc.id in seen:
                continue
            for r in reqs:
                if oc.matches_requirement(
                    product_id=r['product_id'],
                    offcut_type=r['offcut_type'],
                    req_length=r['req_length'],
                    req_width=r['req_width'],
                    req_height=r['req_height'],
                    color_id=r['color_id'],
                    allow_rotation=allow_rotation,
                ):
                    seen.add(oc.id)
                    results.append((oc, r['label']))
                    break
        return results

    def action_search_manual(self):
        self.ensure_one()
        self.line_ids.unlink()
        domain = [('state', '=', 'available')]
        if self.filter_product_id:
            domain.append(('product_id', '=', self.filter_product_id.id))
        if self.filter_color_id:
            domain.append(('color_id', '=', self.filter_color_id.id))
        candidates = self.env['innova.offcut'].search(domain)
        lines = []
        for oc in candidates:
            if oc.offcut_type == 'linear_1d' and self.min_req_length_mm > 0 and oc.length_mm < self.min_req_length_mm:
                continue
            if oc.offcut_type == 'sheet_2d' and (self.min_req_width_mm > 0 or self.min_req_height_mm > 0):
                fits_n = (oc.width_mm >= self.min_req_width_mm and oc.height_mm >= self.min_req_height_mm)
                fits_r = self.allow_rotation_2d and (oc.width_mm >= self.min_req_height_mm and oc.height_mm >= self.min_req_width_mm)
                if not (fits_n or fits_r):
                    continue
            lines.append((0, 0, {'offcut_id': oc.id, 'select_to_reserve': True, 'match_reason': _('Filtro manual')}))
        self.write({'line_ids': lines})
        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_reserve_selected(self):
        self.ensure_one()
        selected = self.line_ids.filtered(lambda l: l.select_to_reserve).mapped('offcut_id')
        if not selected:
            raise UserError(_('Seleccione al menos un retazo compatible para reservar.'))
        selected.action_reserve(sale_order=self.sale_order_id, mo=self.mo_id)
        return {'type': 'ir.actions.act_window_close'}


class InnovaOffcutMatchWizardLine(models.TransientModel):
    _name = 'innova.offcut.match.wizard.line'
    _description = 'Línea de Retazo Compatible'

    wizard_id = fields.Many2one('innova.offcut.match.wizard', required=True, ondelete='cascade')
    select_to_reserve = fields.Boolean(string='Reservar', default=True)
    offcut_id = fields.Many2one('innova.offcut', string='Retazo', required=True)
    product_id = fields.Many2one(related='offcut_id.product_id', readonly=True)
    color_id = fields.Many2one(related='offcut_id.color_id', readonly=True)
    offcut_type = fields.Selection(related='offcut_id.offcut_type', readonly=True)
    dimensions_display = fields.Char(related='offcut_id.dimensions_display', readonly=True)
    rack_position = fields.Char(related='offcut_id.rack_position', readonly=True)
    estimated_value = fields.Monetary(related='offcut_id.estimated_value', readonly=True)
    currency_id = fields.Many2one(related='offcut_id.currency_id', readonly=True)
    match_reason = fields.Char(string='Coincidencia')
