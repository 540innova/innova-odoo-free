# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import fields, models, _
from odoo.exceptions import UserError


class InnovaLabelGenerateWizard(models.TransientModel):
    _name = 'innova.label.generate.wizard'
    _description = 'Asistente de Generación de Etiquetas de Taller'

    sale_order_id = fields.Many2one('sale.order', string='Pedido / Obra')
    production_id = fields.Many2one('mrp.production', string='Orden de Fabricación')
    workorder_id = fields.Many2one('mrp.workorder', string='Orden de Trabajo')
    scheme_design_id = fields.Many2one('product.scheme.design', string='Diseño Técnico')

    include_profiles = fields.Boolean(string='Incluir Perfiles de Corte (Aluminio / PVC)', default=True)
    include_glass = fields.Boolean(string='Incluir Paños de Vidrio', default=True)
    include_units = fields.Boolean(string='Incluir Etiquetas de Abertura Armada (Conjunto)', default=True)

    paper_format_type = fields.Selection([
        ('thermal_100x50', 'Térmica Estándar (100 × 50 mm)'),
        ('thermal_70x35', 'Térmica Compacta Perfiles (70 × 35 mm)'),
        ('a4_grid_24', 'Hoja A4 Autoadhesiva (Grilla 3 × 8)'),
    ], string='Formato de Impresión', default='thermal_100x50', required=True)

    def _resolve_scope(self):
        self.ensure_one()
        if not (self.include_profiles or self.include_glass or self.include_units):
            raise UserError(_('Debe marcar al menos un tipo de etiqueta (Perfiles, Vidrios o Conjuntos).'))
        if self.include_profiles and self.include_glass and self.include_units:
            return 'all'
        if self.include_profiles and not self.include_glass and not self.include_units:
            return 'profiles_only'
        if self.include_glass and not self.include_profiles and not self.include_units:
            return 'glass_only'
        if self.include_units and not self.include_profiles and not self.include_glass:
            return 'units_only'
        return 'all'

    def _create_and_populate_batch(self):
        self.ensure_one()
        scope = self._resolve_scope()
        batch = self.env['innova.label.batch'].create({
            'sale_order_id': self.sale_order_id.id if self.sale_order_id else False,
            'production_id': self.production_id.id if self.production_id else False,
            'workorder_id': self.workorder_id.id if self.workorder_id else False,
            'scheme_design_id': self.scheme_design_id.id if self.scheme_design_id else False,
            'label_scope': scope,
            'paper_format_type': self.paper_format_type,
        })
        batch.action_generate_labels()
        # Filter out unchecked combinations when 2 of 3 checkboxes were selected
        to_remove = self.env['innova.workshop.label']
        if not self.include_profiles:
            to_remove |= batch.label_ids.filtered(lambda l: l.label_category == 'profile')
        if not self.include_glass:
            to_remove |= batch.label_ids.filtered(lambda l: l.label_category == 'glass')
        if not self.include_units:
            to_remove |= batch.label_ids.filtered(lambda l: l.label_category == 'unit')
        if to_remove:
            to_remove.unlink()
        if not batch.label_ids:
            raise UserError(_('No se generaron etiquetas con los filtros seleccionados.'))
        return batch

    def action_generate_and_open_batch(self):
        batch = self._create_and_populate_batch()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Lote de Etiquetas de Taller'),
            'res_model': 'innova.label.batch',
            'res_id': batch.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_generate_and_print_pdf(self):
        batch = self._create_and_populate_batch()
        return batch.action_print_batch_labels()
