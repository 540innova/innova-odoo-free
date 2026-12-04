# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from datetime import timedelta
from odoo import fields, models, _
from ..models.license_contract import LICENSE_DAYS


class InnovaLicenseRenewWizard(models.TransientModel):
    _name = 'innova.license.renew.wizard'
    _description = 'Asistente de Renovación y Ampliación de Licencia'

    contract_id = fields.Many2one('innova.license.contract', string='Contrato', required=True)
    action_mode = fields.Selection([
        ('renew', 'Renovar Vigencia'),
        ('upgrade', 'Ampliar Usuarios / Módulos'),
    ], string='Tipo de Operación', default='renew', required=True)
    license_type = fields.Selection([
        ('trial', 'Evaluación / Trial (15 días)'),
        ('monthly', 'Mensual (30 días)'),
        ('quarterly', 'Trimestral (90 días)'),
        ('semiannual', 'Semestral (180 días)'),
        ('annual', 'Anual (365 días)'),
        ('perpetual', 'Perpetua'),
    ], string='Modalidad', required=True)
    max_users = fields.Integer(string='Máx. Usuarios Internos', required=True)
    max_companies = fields.Integer(string='Máx. Compañías', required=True)
    module_ids = fields.Many2many('innova.license.catalog', string='Módulos Licenciados')
    notes = fields.Char(string='Motivo / Referencia')

    def action_confirm(self):
        self.ensure_one()
        c = self.contract_id
        vals = {
            'license_type': self.license_type,
            'max_users': self.max_users,
            'max_companies': self.max_companies,
            'module_ids': [(6, 0, self.module_ids.ids)],
        }
        if self.license_type == 'perpetual':
            vals['expiry_date'] = False
        elif self.action_mode == 'renew':
            today = fields.Date.context_today(self)
            base_date = c.expiry_date if (c.expiry_date and c.expiry_date > today) else today
            vals['expiry_date'] = base_date + timedelta(days=LICENSE_DAYS.get(self.license_type, 365))

        c.write(vals)
        ev = 'renewed' if self.action_mode == 'renew' else 'upgraded'
        c._sign_and_store(event_type=ev, notes=self.notes or _('Actualización desde asistente.'))
        return {'type': 'ir.actions.act_window_close'}
