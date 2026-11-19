# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)

from odoo import models, fields, _


class ProductSchemeDesign(models.Model):
    _inherit = 'product.scheme.design'

    glass_swap_count = fields.Integer(
        string='Sustituciones',
        compute='_compute_glass_swap_count',
    )

    def _compute_glass_swap_count(self):
        for rec in self:
            rec.glass_swap_count = self.env['innova.glass.swap.log'].search_count(
                [('scheme_id', '=', rec.id)]
            )

    def action_view_swap_logs(self):
        self.ensure_one()
        return {
            'name': _('Historial de Sustituciones'),
            'type': 'ir.actions.act_window',
            'res_model': 'innova.glass.swap.log',
            'view_mode': 'tree,form',
            'domain': [('scheme_id', '=', self.id)],
        }
