# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class InnovaGlassLineWizard(models.TransientModel):
    _name = 'innova.glass.line.wizard'
    _description = 'Cambio de Vidrio desde Línea de Venta'

    order_line_id = fields.Many2one(
        'sale.order.line',
        string='Línea de venta',
        required=True,
    )
    scheme_id = fields.Many2one(
        related='order_line_id.innova_scheme_id',
        string='Esquema',
    )
    is_compound_scheme = fields.Boolean(
        string='Diseño Compuesto',
        compute='_compute_is_compound_scheme',
    )
    available_glass_ids = fields.Many2many(
        'product.product',
        string='Vidrios disponibles',
        compute='_compute_available_glass_ids',
    )
    current_glass_id = fields.Many2one(
        'product.product',
        string='Vidrio actual',
    )
    new_glass_id = fields.Many2one(
        'product.product',
        string='Vidrio nuevo',
        required=True,
        domain="[('id', 'in', available_glass_ids)]",
    )
    new_thickness_mm = fields.Float(
        string='Espesor (mm)',
        default=4.0,
    )
    apply_all_scheme = fields.Boolean(
        string='Aplicar a todo el esquema',
        default=True,
        help='Si está marcado, cambia todas las líneas o celdas del vidrio actual en el esquema.',
    )

    @api.depends('scheme_id')
    def _compute_is_compound_scheme(self):
        wizard_helper = self.env['innova.glass.swap.wizard']
        for rec in self:
            rec.is_compound_scheme = wizard_helper._is_compound_scheme(rec.scheme_id) if rec.scheme_id else False

    @api.depends('order_line_id')
    def _compute_available_glass_ids(self):
        wizard_helper = self.env['innova.glass.swap.wizard']
        products = self.env['product.product'].search([('active', '=', True)])
        glass_prods = products.filtered(lambda p: wizard_helper._is_glass_product(p))
        for rec in self:
            rec.available_glass_ids = glass_prods

    @api.onchange('new_glass_id')
    def _onchange_new_glass_id(self):
        if self.new_glass_id:
            self.new_thickness_mm = self.env['innova.glass.swap.wizard']._extract_thickness_from_product(
                self.new_glass_id
            )

    def action_apply(self):
        self.ensure_one()
        scheme = self.order_line_id.innova_scheme_id
        if not scheme:
            raise UserError(_('La línea no tiene esquema técnico vinculado.'))
        wizard_helper = self.env['innova.glass.swap.wizard']
        if not wizard_helper._is_glass_product(self.new_glass_id):
            raise ValidationError(_('El producto %s no parece vidrio.') % self.new_glass_id.name)
        if self.new_thickness_mm <= 0 or self.new_thickness_mm > 100:
            raise ValidationError(_('Espesor fuera de rango (0.1 - 100 mm).'))

        target_old_glass = self.current_glass_id
        if not target_old_glass:
            prods = wizard_helper._get_scheme_glass_products(scheme)
            target_old_glass = prods[:1]
        if not target_old_glass:
            raise UserError(_('No se encontraron líneas o celdas de vidrio para cambiar.'))

        updated_count, old_thickness, is_compound = wizard_helper._apply_swap_to_scheme(
            scheme, target_old_glass, self.new_glass_id, self.new_thickness_mm
        )
        if not updated_count:
            raise UserError(_('No se encontraron coincidencias de vidrio para actualizar en el esquema.'))

        self.env['innova.glass.swap.log'].create({
            'scheme_id': scheme.id,
            'is_compound_scheme': is_compound,
            'old_glass_id': target_old_glass.id,
            'new_glass_id': self.new_glass_id.id,
            'old_thickness_mm': old_thickness,
            'new_thickness_mm': self.new_thickness_mm,
            'lines_count': updated_count,
        })
        scheme.message_post(
            body=_('<b>Cambio de Vidrio desde Línea de Venta</b><br/>Usuario: %s<br/>%s -> %s (%s mm) en %s elementos.') % (
                self.env.user.name, target_old_glass.name, self.new_glass_id.name,
                self.new_thickness_mm, updated_count),
            message_type='notification',
            subtype_xmlid='mail.mt_note'
        )
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Vidrio actualizado'),
                'message': _('%s elementos recalculados en %s.') % (updated_count, scheme.name),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            }
        }
