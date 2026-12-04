# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    installation_ids = fields.One2many(
        'innova.installation.order',
        'sale_order_id',
        string='Órdenes de Instalación',
    )
    installation_count = fields.Integer(
        string='Instalaciones',
        compute='_compute_installation_summary',
    )
    incident_count = fields.Integer(
        string='Incidencias Obra',
        compute='_compute_installation_summary',
    )
    installation_progress = fields.Float(
        string='Avance Instalación (%)',
        compute='_compute_installation_summary',
        digits=(5, 1),
    )

    @api.depends(
        'installation_ids',
        'installation_ids.state',
        'installation_ids.total_qty',
        'installation_ids.installed_qty',
        'installation_ids.incident_ids',
    )
    def _compute_installation_summary(self):
        for order in self:
            valid = order.installation_ids.filtered(lambda o: o.state != 'cancelled')
            order.installation_count = len(valid)
            order.incident_count = sum(valid.mapped('incident_count'))
            tot = sum(valid.mapped('total_qty'))
            inst = sum(valid.mapped('installed_qty'))
            order.installation_progress = round((inst / tot) * 100.0, 1) if tot > 0 else 0.0

    def action_create_installation_order(self):
        self.ensure_one()
        scheme_lines = self.order_line.filtered(lambda l: l.innova_scheme_id)
        if not scheme_lines:
            raise UserError(_('Este pedido no tiene líneas con Diseños de Ingeniería para instalar en obra.'))

        shipping = self.partner_shipping_id or self.partner_id
        addr_parts = [p for p in [shipping.street, shipping.street2, shipping.city] if p] if shipping else []
        pickings = self.picking_ids.filtered(lambda p: p.state != 'cancel') if 'picking_ids' in self._fields else self.env['stock.picking']

        inst = self.env['innova.installation.order'].create({
            'sale_order_id': self.id,
            'company_id': self.company_id.id,
            'site_address': ', '.join(addr_parts),
            'picking_ids': [(6, 0, pickings.ids)] if pickings else False,
        })
        inst.action_load_from_sale_order()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Orden de Instalación en Obra'),
            'res_model': 'innova.installation.order',
            'res_id': inst.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_view_installation_orders(self):
        self.ensure_one()
        action = self.env.ref('innova_installation_orders.action_innova_installation_order').read()[0]
        action['domain'] = [('sale_order_id', '=', self.id)]
        action['context'] = {'default_sale_order_id': self.id}
        if len(self.installation_ids) == 1:
            action['views'] = [(False, 'form')]
            action['res_id'] = self.installation_ids.id
        return action

    def action_view_installation_incidents(self):
        self.ensure_one()
        action = self.env.ref('innova_installation_orders.action_innova_installation_incident').read()[0]
        action['domain'] = [('sale_order_id', '=', self.id)]
        return action
