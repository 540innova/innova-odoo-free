# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class InnovaLicenseServerNode(models.Model):
    _name = 'innova.license.server.node'
    _description = 'Nodo / Servidor Odoo Multi-Base de Datos'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'

    name = fields.Char(string='Nombre del Servidor', required=True, tracking=True)
    partner_id = fields.Many2one('res.partner', string='Cliente / Propietario', tracking=True)
    server_host = fields.Char(
        string='Hostname / IP / Dominio',
        required=True,
        tracking=True,
        help='Nombre de host, IP o dominio del servidor físico/VPS donde corren las bases Odoo.',
    )
    server_fingerprint = fields.Char(
        string='Huella del Servidor (Opcional)',
        help='Identificador de máquina o referencia de infraestructura.',
    )
    max_databases = fields.Integer(
        string='Máx. Bases de Datos (0 = Ilimitado)',
        default=0,
        required=True,
        tracking=True,
    )
    active = fields.Boolean(default=True)
    notes = fields.Text(string='Notas de Infraestructura')

    contract_ids = fields.One2many(
        'innova.license.contract',
        'server_node_id',
        string='Contratos / Bases de Datos',
    )

    active_db_count = fields.Integer(
        string='Bases Activas',
        compute='_compute_server_metrics',
    )
    total_companies_count = fields.Integer(
        string='Empresas Totales Licenciadas',
        compute='_compute_server_metrics',
    )
    total_users_count = fields.Integer(
        string='Usuarios Totales Licenciados',
        compute='_compute_server_metrics',
    )

    @api.constrains('max_databases')
    def _check_max_databases(self):
        for rec in self:
            if rec.max_databases < 0:
                raise ValidationError(_('El máximo de bases de datos no puede ser negativo.'))

    @api.depends('contract_ids', 'contract_ids.state', 'contract_ids.max_companies', 'contract_ids.max_users')
    def _compute_server_metrics(self):
        for rec in self:
            active_contracts = rec.contract_ids.filtered(lambda c: c.state in ('active', 'grace'))
            rec.active_db_count = len(active_contracts)
            rec.total_companies_count = sum(active_contracts.mapped('max_companies'))
            rec.total_users_count = sum(active_contracts.mapped('max_users'))
