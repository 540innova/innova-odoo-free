# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)

from odoo import models, _


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def action_open_glass_swap_wizard(self):
        self.ensure_one()
        wizard_helper = self.env['innova.glass.swap.wizard']
        schemes = self.order_line.mapped('innova_scheme_id').filtered(
            lambda s: s and wizard_helper._get_scheme_glass_products(s)
        )
        if not schemes:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Sin Diseños con Vidrio'),
                    'message': _('Esta cotización no tiene diseños con vidrio.'),
                    'type': 'warning',
                    'sticky': False,
                }
            }
        return {
            'name': _('Sustituir Vidrio en la Cotización'),
            'type': 'ir.actions.act_window',
            'res_model': 'innova.glass.swap.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_scheme_ids': [(6, 0, schemes.ids)]},
        }
