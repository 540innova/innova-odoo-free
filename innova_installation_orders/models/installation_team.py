# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models


class InnovaInstallationTeam(models.Model):
    _name = 'innova.installation.team'
    _description = 'Cuadrilla / Equipo de Instalación en Obra'
    _order = 'name'

    name = fields.Char(string='Nombre de Cuadrilla', required=True)
    code = fields.Char(string='Código')
    leader_id = fields.Many2one('res.users', string='Líder de Cuadrilla', required=True, default=lambda self: self.env.user)
    member_ids = fields.Many2many(
        'res.users',
        'innova_installation_team_user_rel',
        'team_id',
        'user_id',
        string='Técnicos Instaladores',
    )
    vehicle_info = fields.Char(string='Vehículo / Placa Asignada')
    company_id = fields.Many2one(
        'res.company',
        string='Compañía',
        default=lambda self: self.env.company,
        required=True,
    )
    active = fields.Boolean(default=True)

    order_ids = fields.One2many('innova.installation.order', 'team_id', string='Órdenes Asignadas')
    order_count = fields.Integer(string='Órdenes Activas', compute='_compute_team_kpis')
    installed_openings_count = fields.Float(string='Aberturas Instaladas', compute='_compute_team_kpis')
    open_incidents_count = fields.Integer(string='Incidencias Abiertas', compute='_compute_team_kpis')

    @api.depends('order_ids', 'order_ids.state', 'order_ids.installed_qty', 'order_ids.incident_ids.state')
    def _compute_team_kpis(self):
        for team in self:
            valid_orders = team.order_ids.filtered(lambda o: o.state != 'cancelled')
            team.order_count = len(valid_orders)
            team.installed_openings_count = sum(valid_orders.mapped('installed_qty'))
            open_inc = valid_orders.mapped('incident_ids').filtered(lambda i: i.state in ('open', 'in_progress'))
            team.open_incidents_count = len(open_inc)
