# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    offcut_reserved_ids = fields.One2many(
        'innova.offcut',
        'reserved_sale_order_id',
        string='Retazos Reservados',
    )
    offcut_count = fields.Integer(
        string='Retazos',
        compute='_compute_offcut_count',
    )

    def _compute_offcut_count(self):
        Offcut = self.env['innova.offcut']
        for order in self:
            order.offcut_count = Offcut.search_count([
                '|', '|',
                ('reserved_sale_order_id', '=', order.id),
                ('consumed_sale_order_id', '=', order.id),
                ('origin_sale_order_id', '=', order.id),
            ])

    def action_view_offcuts(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Retazos de la Obra'),
            'res_model': 'innova.offcut',
            'view_mode': 'tree,kanban,form',
            'domain': [
                '|', '|',
                ('reserved_sale_order_id', '=', self.id),
                ('consumed_sale_order_id', '=', self.id),
                ('origin_sale_order_id', '=', self.id),
            ],
            'context': {'default_origin_sale_order_id': self.id},
        }

    def action_open_offcut_match_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Buscar y Reservar Retazos Disponibles'),
            'res_model': 'innova.offcut.match.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_sale_order_id': self.id},
        }

    def action_register_offcut_from_sale(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Registrar Retazo Aprovechable'),
            'res_model': 'innova.offcut',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_origin_sale_order_id': self.id,
                'default_company_id': self.company_id.id,
            },
        }


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    offcut_count = fields.Integer(
        string='Retazos',
        compute='_compute_offcut_count',
    )

    def _compute_offcut_count(self):
        Offcut = self.env['innova.offcut']
        for mo in self:
            mo.offcut_count = Offcut.search_count([
                '|', '|',
                ('reserved_mo_id', '=', mo.id),
                ('consumed_mo_id', '=', mo.id),
                ('origin_mo_id', '=', mo.id),
            ])

    def action_view_offcuts(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Retazos de la Producción'),
            'res_model': 'innova.offcut',
            'view_mode': 'tree,kanban,form',
            'domain': [
                '|', '|',
                ('reserved_mo_id', '=', self.id),
                ('consumed_mo_id', '=', self.id),
                ('origin_mo_id', '=', self.id),
            ],
            'context': {'default_origin_mo_id': self.id},
        }

    def action_open_offcut_match_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Buscar y Reservar Retazos Disponibles'),
            'res_model': 'innova.offcut.match.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_mo_id': self.id},
        }

    def action_register_offcut_from_mo(self):
        self.ensure_one()
        ctx = {
            'default_origin_mo_id': self.id,
            'default_company_id': self.company_id.id,
        }
        if hasattr(self, 'innova_color_id') and self.innova_color_id:
            ctx['default_color_id'] = self.innova_color_id.id
        return {
            'type': 'ir.actions.act_window',
            'name': _('Registrar Retazo Aprovechable'),
            'res_model': 'innova.offcut',
            'view_mode': 'form',
            'target': 'current',
            'context': ctx,
        }


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    innova_min_linear_offcut_mm = fields.Float(
        string='Largo Mínimo Retazo 1D (mm)',
        default=1000.0,
        config_parameter='innova_offcut_inventory.min_linear_offcut_mm',
        help='Longitud mínima en mm para que un sobrante de perfil sea almacenado como retazo reutilizable.',
    )
    innova_min_sheet_width_mm = fields.Float(
        string='Ancho Mínimo Retazo 2D (mm)',
        default=400.0,
        config_parameter='innova_offcut_inventory.min_sheet_width_mm',
    )
    innova_min_sheet_height_mm = fields.Float(
        string='Alto Mínimo Retazo 2D (mm)',
        default=400.0,
        config_parameter='innova_offcut_inventory.min_sheet_height_mm',
    )
    innova_default_offcut_location_id = fields.Many2one(
        'stock.location',
        string='Ubicación por Defecto de Retazos',
        domain="[('usage', '=', 'internal')]",
        config_parameter='innova_offcut_inventory.default_offcut_location_id',
    )
