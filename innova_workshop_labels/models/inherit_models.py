# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    workshop_label_count = fields.Integer(string='Etiquetas Taller', compute='_compute_workshop_label_count')

    def _compute_workshop_label_count(self):
        Label = self.env['innova.workshop.label']
        for order in self:
            order.workshop_label_count = Label.search_count([('sale_order_id', '=', order.id)])

    def action_open_label_generate_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Generar Etiquetas de Taller (QR)'),
            'res_model': 'innova.label.generate.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_sale_order_id': self.id},
        }

    def action_view_workshop_labels(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Etiquetas de Taller'),
            'res_model': 'innova.workshop.label',
            'view_mode': 'tree,form',
            'domain': [('sale_order_id', '=', self.id)],
        }


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    workshop_label_count = fields.Integer(string='Etiquetas Taller', compute='_compute_workshop_label_count')

    def _compute_workshop_label_count(self):
        Label = self.env['innova.workshop.label']
        for mo in self:
            mo.workshop_label_count = Label.search_count([('production_id', '=', mo.id)])

    def action_open_label_generate_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Generar Etiquetas de Taller (QR)'),
            'res_model': 'innova.label.generate.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_production_id': self.id,
                'default_sale_order_id': self.innova_sale_order_id.id if getattr(self, 'innova_sale_order_id', False) else False,
            },
        }

    def action_view_workshop_labels(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Etiquetas de Producción'),
            'res_model': 'innova.workshop.label',
            'view_mode': 'tree,form',
            'domain': [('production_id', '=', self.id)],
        }


class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'

    def action_open_label_generate_wizard(self):
        self.ensure_one()
        mo = self.production_id
        return {
            'type': 'ir.actions.act_window',
            'name': _('Generar Etiquetas de Estación (QR)'),
            'res_model': 'innova.label.generate.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_workorder_id': self.id,
                'default_production_id': mo.id if mo else False,
                'default_sale_order_id': mo.innova_sale_order_id.id if (mo and getattr(mo, 'innova_sale_order_id', False)) else False,
            },
        }


class ProductSchemeDesign(models.Model):
    _inherit = 'product.scheme.design'

    workshop_label_count = fields.Integer(string='Etiquetas', compute='_compute_workshop_label_count')

    def _compute_workshop_label_count(self):
        Label = self.env['innova.workshop.label']
        for rec in self:
            rec.workshop_label_count = Label.search_count([('scheme_design_id', '=', rec.id)])

    def action_open_label_generate_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Generar Etiquetas de Diseño (QR)'),
            'res_model': 'innova.label.generate.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_scheme_design_id': self.id,
                'default_sale_order_id': self.sale_order_id.id if self.sale_order_id else False,
            },
        }

    def action_view_workshop_labels(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Etiquetas del Diseño'),
            'res_model': 'innova.workshop.label',
            'view_mode': 'tree,form',
            'domain': [('scheme_design_id', '=', self.id)],
        }
