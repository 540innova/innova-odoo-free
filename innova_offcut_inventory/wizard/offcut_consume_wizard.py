# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class InnovaOffcutConsumeWizard(models.TransientModel):
    _name = 'innova.offcut.consume.wizard'
    _description = 'Asistente de Consumo y División (Split) de Retazo'

    offcut_id = fields.Many2one('innova.offcut', string='Retazo a Consumir', required=True)
    offcut_type = fields.Selection(related='offcut_id.offcut_type', readonly=True)
    available_length_mm = fields.Float(related='offcut_id.length_mm', string='Largo Disponible (mm)', readonly=True)
    available_width_mm = fields.Float(related='offcut_id.width_mm', string='Ancho Disponible (mm)', readonly=True)
    available_height_mm = fields.Float(related='offcut_id.height_mm', string='Alto Disponible (mm)', readonly=True)

    cut_length_mm = fields.Float(string='Largo a Cortar (mm)', default=0.0)
    cut_width_mm = fields.Float(string='Ancho a Cortar (mm)', default=0.0)
    cut_height_mm = fields.Float(string='Alto a Cortar (mm)', default=0.0)
    kerf_mm = fields.Float(string='Descuento Sierra / Kerf (mm)', default=5.0)

    sale_order_id = fields.Many2one('sale.order', string='Pedido / Obra Destino')
    mo_id = fields.Many2one('mrp.production', string='Orden de Fabricación Destino')
    auto_create_remnant = fields.Boolean(
        string='Generar Retazo Hijo Automáticamente si Supera el Mínimo',
        default=True,
    )
    remnant_preview = fields.Char(string='Resultado Esperado del Sobrante', compute='_compute_remnant_preview')

    @api.depends(
        'offcut_type', 'available_length_mm', 'available_width_mm', 'available_height_mm',
        'cut_length_mm', 'cut_width_mm', 'cut_height_mm', 'kerf_mm', 'auto_create_remnant',
    )
    def _compute_remnant_preview(self):
        th = self.env['innova.offcut'].get_thresholds()
        for rec in self:
            if rec.offcut_type == 'linear_1d':
                rem = max(0.0, (rec.available_length_mm or 0.0) - (rec.cut_length_mm or 0.0) - (rec.kerf_mm or 0.0))
                if rec.auto_create_remnant and rem >= th['min_linear_mm']:
                    rec.remnant_preview = _('Se creará retazo hijo de %.0f mm (reutilizable).') % rem
                else:
                    rec.remnant_preview = _('Remanente de %.0f mm (< %.0f mm): se descartará como merma.') % (rem, th['min_linear_mm'])
            else:
                rem_w, rem_h = rec._compute_best_2d_remnant()
                if rec.auto_create_remnant and rem_w >= th['min_sheet_w'] and rem_h >= th['min_sheet_h']:
                    rec.remnant_preview = _('Se creará retazo hijo 2D de %.0f × %.0f mm (reutilizable).') % (rem_w, rem_h)
                else:
                    rec.remnant_preview = _('Remanente de %.0f × %.0f mm: por debajo del mínimo, se descartará como merma.') % (rem_w, rem_h)

    def _compute_best_2d_remnant(self):
        self.ensure_one()
        aw = self.available_width_mm or 0.0
        ah = self.available_height_mm or 0.0
        cw = self.cut_width_mm or 0.0
        ch = self.cut_height_mm or 0.0
        k = self.kerf_mm or 0.0
        # Guillotine remainder: pick the larger usable rectangle (strip along width or along height)
        cand1_w, cand1_h = max(0.0, aw - cw - k), ah
        cand2_w, cand2_h = aw, max(0.0, ah - ch - k)
        if (cand1_w * cand1_h) >= (cand2_w * cand2_h):
            return cand1_w, cand1_h
        return cand2_w, cand2_h

    def action_confirm_consume(self):
        self.ensure_one()
        offcut = self.offcut_id
        if offcut.state not in ('available', 'reserved'):
            raise UserError(_('El retazo %s ya no está disponible para consumir.') % offcut.name)

        th = self.env['innova.offcut'].get_thresholds()
        child = False

        if offcut.offcut_type == 'linear_1d':
            if self.cut_length_mm <= 0:
                raise UserError(_('Debe indicar un Largo a Cortar mayor a 0 mm.'))
            if self.cut_length_mm > offcut.length_mm:
                raise UserError(_('El largo a cortar (%.0f mm) excede el largo disponible (%.0f mm).') % (self.cut_length_mm, offcut.length_mm))
            rem_len = max(0.0, offcut.length_mm - self.cut_length_mm - (self.kerf_mm or 0.0))
            if self.auto_create_remnant and rem_len >= th['min_linear_mm']:
                child = self.env['innova.offcut'].create({
                    'offcut_type': 'linear_1d',
                    'company_id': offcut.company_id.id,
                    'location_id': offcut.location_id.id,
                    'rack_position': offcut.rack_position,
                    'product_id': offcut.product_id.id,
                    'serie_id': offcut.serie_id.id,
                    'color_id': offcut.color_id.id,
                    'length_mm': rem_len,
                    'unit_cost': offcut.unit_cost,
                    'origin_sale_order_id': self.sale_order_id.id or offcut.origin_sale_order_id.id,
                    'origin_mo_id': self.mo_id.id or offcut.origin_mo_id.id,
                    'parent_offcut_id': offcut.id,
                    'state': 'available',
                })
        else:
            if self.cut_width_mm <= 0 or self.cut_height_mm <= 0:
                raise UserError(_('Debe indicar Ancho y Alto a cortar mayores a 0 mm.'))
            fits_norm = (self.cut_width_mm <= offcut.width_mm and self.cut_height_mm <= offcut.height_mm)
            fits_rot = (self.cut_width_mm <= offcut.height_mm and self.cut_height_mm <= offcut.width_mm)
            if not (fits_norm or fits_rot):
                raise UserError(_('Las medidas a cortar exceden las dimensiones disponibles de la plancha.'))
            rem_w, rem_h = self._compute_best_2d_remnant()
            if self.auto_create_remnant and rem_w >= th['min_sheet_w'] and rem_h >= th['min_sheet_h']:
                child = self.env['innova.offcut'].create({
                    'offcut_type': 'sheet_2d',
                    'company_id': offcut.company_id.id,
                    'location_id': offcut.location_id.id,
                    'rack_position': offcut.rack_position,
                    'product_id': offcut.product_id.id,
                    'serie_id': offcut.serie_id.id,
                    'color_id': offcut.color_id.id,
                    'width_mm': rem_w,
                    'height_mm': rem_h,
                    'unit_cost': offcut.unit_cost,
                    'origin_sale_order_id': self.sale_order_id.id or offcut.origin_sale_order_id.id,
                    'origin_mo_id': self.mo_id.id or offcut.origin_mo_id.id,
                    'parent_offcut_id': offcut.id,
                    'state': 'available',
                })

        offcut.write({
            'state': 'consumed',
            'consumed_sale_order_id': self.sale_order_id.id if self.sale_order_id else False,
            'consumed_mo_id': self.mo_id.id if self.mo_id else False,
            'consumed_date': fields.Datetime.now(),
        })
        if child:
            offcut.message_post(body=_('Retazo consumido con división automática (Split). Retazo hijo generado: %s (%s).') % (child.name, child.dimensions_display))
            return {
                'type': 'ir.actions.act_window',
                'name': _('Nuevo Retazo Hijo Generado'),
                'res_model': 'innova.offcut',
                'res_id': child.id,
                'view_mode': 'form',
                'target': 'current',
            }

        offcut.message_post(body=_('Retazo consumido totalmente (remanente inferior al umbral descartado como merma).'))
        return {'type': 'ir.actions.act_window_close'}
