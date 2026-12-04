# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class InnovaSystemTourRefactor(models.Model):
    _name = 'innova.system.tour.refactor'
    _description = 'Recorrido Automatizado y Funcional de Módulos 540 Innova Pro'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Orden', default=10)
    name = fields.Char(string='Nombre del Módulo / Subsistema', required=True)
    technical_code = fields.Char(string='Nombre Técnico (Technical Name)', required=True)
    action_xmlid = fields.Char(string='Acción de Odoo (XML ID)', required=True)
    functional_description = fields.Text(string='Explicación de Funcionalidad', required=True)
    target_audience = fields.Char(string='Perfil de Usuario / Destinatario')
    active = fields.Boolean(default=True)

    def action_open_module_interface(self):
        """Abre y muestra la interfaz principal del módulo seleccionado de forma segura."""
        self.ensure_one()
        action = False
        
        # Intentar resolver mediante XML ID directo
        if self.action_xmlid:
            try:
                parts = self.action_xmlid.split('.')
                if len(parts) == 2:
                    action = self.env["ir.actions.actions"]._for_xml_id(self.action_xmlid)
            except Exception:
                action = False

        # Si falla el XML ID, buscar por modelo o acciones disponibles del módulo técnico
        if not action and self.technical_code:
            act_window = self.env['ir.actions.act_window'].search([
                ('res_model', 'ilike', self.technical_code.replace('_', '.'))
            ], limit=1)
            if not act_window:
                act_window = self.env['ir.actions.act_window'].search([
                    ('name', 'ilike', self.name)
                ], limit=1)
            if act_window:
                action = act_window.read()[0]

        if not action:
            action = {
                'type': 'ir.actions.act_window',
                'name': self.name,
                'res_model': 'innova.system.tour.refactor',
                'view_mode': 'tree,form',
                'target': 'current',
            }

        return action

    @api.model
    def get_complete_system_architecture_overview(self):
        modules = self.search([], order='sequence asc')
        overview = []
        for m in modules:
            overview.append({
                'id': m.id,
                'sequence': m.sequence,
                'name': m.name,
                'technical_code': m.technical_code,
                'action_xmlid': m.action_xmlid,
                'functional_description': m.functional_description,
                'target_audience': m.target_audience,
            })
        return overview
