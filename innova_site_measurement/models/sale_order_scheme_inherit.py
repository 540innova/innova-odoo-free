# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ProductSchemeDesign(models.Model):
    _inherit = 'product.scheme.design'

    last_measurement_line_id = fields.Many2one(
        'innova.site.measurement.line',
        string='Última Medición Aplicada',
        readonly=True,
        copy=False,
    )
    is_site_measured = fields.Boolean(
        string='Medido en Obra',
        default=False,
        readonly=True,
        copy=False,
        tracking=True,
    )
    last_measurement_date = fields.Datetime(
        string='Fecha Última Medición',
        related='last_measurement_line_id.measurement_id.measurement_date',
        readonly=True,
    )


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    measurement_ids = fields.One2many(
        'innova.site.measurement',
        'sale_order_id',
        string='Órdenes de Medición',
    )
    measurement_count = fields.Integer(
        string='Mediciones',
        compute='_compute_measurement_summary',
    )
    measurement_state = fields.Selection([
        ('none', 'Sin Medición'),
        ('pending', 'Medición en Proceso'),
        ('approved', 'Medición Aprobada'),
        ('applied', 'Aplicada a Ingeniería'),
    ], string='Estado Medición', compute='_compute_measurement_summary')

    @api.depends('measurement_ids', 'measurement_ids.state')
    def _compute_measurement_summary(self):
        for order in self:
            valid = order.measurement_ids.filtered(lambda m: m.state != 'cancelled')
            order.measurement_count = len(valid)
            states = set(valid.mapped('state'))
            if 'applied' in states:
                order.measurement_state = 'applied'
            elif 'approved' in states:
                order.measurement_state = 'approved'
            elif valid:
                order.measurement_state = 'pending'
            else:
                order.measurement_state = 'none'

    def action_create_site_measurement(self):
        self.ensure_one()
        scheme_lines = self.order_line.filtered(lambda l: l.innova_scheme_id)
        if not scheme_lines:
            raise UserError(_('Este pedido no tiene líneas con Diseños de Ingeniería para medir en obra.'))

        icp = self.env['ir.config_parameter'].sudo()
        tol = float(icp.get_param('innova_site_measurement.default_tolerance_pct', '5.0') or 5.0)
        cw = float(icp.get_param('innova_site_measurement.default_clearance_w', '10.0') or 10.0)
        ch = float(icp.get_param('innova_site_measurement.default_clearance_h', '10.0') or 10.0)

        shipping = self.partner_shipping_id or self.partner_id
        addr_parts = [p for p in [shipping.street, shipping.street2, shipping.city] if p] if shipping else []

        meas = self.env['innova.site.measurement'].create({
            'sale_order_id': self.id,
            'company_id': self.company_id.id,
            'site_address': ', '.join(addr_parts),
            'tolerance_pct': tol,
            'default_clearance_w': cw,
            'default_clearance_h': ch,
        })
        meas.action_load_from_sale_order()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Orden de Medición en Obra'),
            'res_model': 'innova.site.measurement',
            'res_id': meas.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_view_site_measurements(self):
        self.ensure_one()
        action = self.env.ref('innova_site_measurement.action_innova_site_measurement').read()[0]
        action['domain'] = [('sale_order_id', '=', self.id)]
        action['context'] = {'default_sale_order_id': self.id}
        if len(self.measurement_ids) == 1:
            action['views'] = [(False, 'form')]
            action['res_id'] = self.measurement_ids.id
        return action

    def action_confirm(self):
        req_param = self.env['ir.config_parameter'].sudo().get_param(
            'innova_site_measurement.require_approved_measurement', 'False'
        )
        if str(req_param).lower() in ('true', '1', 'yes'):
            for order in self:
                innova_schemes = order.order_line.mapped('innova_scheme_id')
                unmeasured = innova_schemes.filtered(lambda s: not s.is_site_measured)
                if unmeasured:
                    raise UserError(
                        _('No se puede confirmar para fabricación el pedido "%s": existen %s diseño(s) sin Orden de Medición en Obra aprobada y aplicada (%s).')
                        % (order.name, len(unmeasured), ', '.join(unmeasured.mapped('name')[:3]))
                    )
        return super().action_confirm()


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    innova_require_approved_measurement = fields.Boolean(
        string='Exigir Medición en Obra antes de Fabricar',
        config_parameter='innova_site_measurement.require_approved_measurement',
        help='Bloquea la confirmación de Pedidos con diseños paramétricos si no tienen medición aprobada y aplicada.',
    )
    innova_measurement_tolerance_pct = fields.Float(
        string='Tolerancia por Defecto de Variación (%)',
        default=5.0,
        config_parameter='innova_site_measurement.default_tolerance_pct',
    )
    innova_measurement_clearance_w = fields.Float(
        string='Holgura Ancho por Defecto (mm)',
        default=10.0,
        config_parameter='innova_site_measurement.default_clearance_w',
    )
    innova_measurement_clearance_h = fields.Float(
        string='Holgura Alto por Defecto (mm)',
        default=10.0,
        config_parameter='innova_site_measurement.default_clearance_h',
    )
