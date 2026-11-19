# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)

from odoo import models, _


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    def action_change_line_glass(self):
        self.ensure_one()
        scheme = self.innova_scheme_id
        if not scheme:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Sin esquema'),
                    'message': _('La línea no tiene esquema técnico.'),
                    'type': 'warning',
                    'sticky': False,
                }
            }
        wizard_helper = self.env['innova.glass.swap.wizard']
        glass_products = wizard_helper._get_scheme_glass_products(scheme)
        return {
            'name': _('Cambiar Vidrio de la Línea'),
            'type': 'ir.actions.act_window',
            'res_model': 'innova.glass.line.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_order_line_id': self.id,
                'default_current_glass_id': glass_products[:1].id or False,
            },
        }
