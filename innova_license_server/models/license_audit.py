# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import fields, models


class InnovaLicenseAudit(models.Model):
    _name = 'innova.license.audit'
    _description = 'Bitácora de Auditoría de Licencias'
    _order = 'timestamp desc, id desc'

    contract_id = fields.Many2one('innova.license.contract', string='Contrato', required=True, ondelete='cascade', index=True)
    event_type = fields.Selection([
        ('issued', 'Emitida'),
        ('renewed', 'Renovada'),
        ('upgraded', 'Ampliada'),
        ('revoked', 'Revocada'),
        ('heartbeat_ok', 'Heartbeat OK'),
        ('heartbeat_mismatch', 'Alerta / Discrepancia'),
    ], string='Evento', required=True)
    key_version = fields.Integer(string='Versión Llave', default=1)
    remote_ip = fields.Char(string='IP Remota')
    reported_users = fields.Integer(string='Usuarios Reportados')
    reported_companies = fields.Integer(string='Compañías Reportadas')
    notes = fields.Char(string='Detalle')
    user_id = fields.Many2one('res.users', string='Responsable', default=lambda self: self.env.user)
    timestamp = fields.Datetime(string='Fecha/Hora', default=fields.Datetime.now, required=True)
