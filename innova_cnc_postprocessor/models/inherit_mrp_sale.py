# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from .cnc_export_job import pack_profiles_1d_detailed


class SaleOrderCncInherit(models.Model):
    _inherit = 'sale.order'

    cnc_export_ids = fields.One2many(
        'innova.cnc.export.job',
        'sale_order_id',
        string='Exportaciones CNC',
    )
    cnc_export_count = fields.Integer(
        string='Archivos CNC',
        compute='_compute_cnc_export_count',
    )

    @api.depends('cnc_export_ids')
    def _compute_cnc_export_count(self):
        for order in self:
            order.cnc_export_count = len(order.cnc_export_ids)

    def _pack_profiles_1d_detailed(self, cuts_dicts, bar_length=6000.0, saw_kerf=5.0, bar_trim=10.0, min_scrap=1000.0):
        return pack_profiles_1d_detailed(
            cuts_dicts,
            bar_length=bar_length,
            saw_kerf=saw_kerf,
            bar_trim=bar_trim,
            min_scrap=min_scrap,
        )

    def action_open_cnc_export_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Exportar Corte CNC (Tronzadora)'),
            'res_model': 'innova.cnc.export.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_sale_order_id': self.id},
        }

    def action_view_cnc_exports(self):
        self.ensure_one()
        action = self.env.ref('innova_cnc_postprocessor.action_innova_cnc_export_job').read()[0]
        action['domain'] = [('sale_order_id', '=', self.id)]
        if len(self.cnc_export_ids) == 1:
            action['views'] = [(False, 'form')]
            action['res_id'] = self.cnc_export_ids.id
        return action


class MrpProductionCncInherit(models.Model):
    _inherit = 'mrp.production'

    cnc_export_count = fields.Integer(
        string='Archivos CNC',
        compute='_compute_cnc_export_count',
    )

    def _compute_cnc_export_count(self):
        Job = self.env['innova.cnc.export.job']
        for mo in self:
            mo.cnc_export_count = Job.search_count([('production_ids', 'in', mo.id)])

    def action_open_cnc_export_wizard(self):
        so_ids = self.mapped('innova_sale_order_id')
        ctx = {
            'default_production_ids': [(6, 0, self.ids)],
        }
        if len(so_ids) == 1:
            ctx['default_sale_order_id'] = so_ids.id
        return {
            'type': 'ir.actions.act_window',
            'name': _('Exportar Corte CNC (Tronzadora)'),
            'res_model': 'innova.cnc.export.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': ctx,
        }

    def action_view_cnc_exports(self):
        self.ensure_one()
        action = self.env.ref('innova_cnc_postprocessor.action_innova_cnc_export_job').read()[0]
        action['domain'] = [('production_ids', 'in', self.id)]
        return action
