# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class InnovaInstallationIncident(models.Model):
    _name = 'innova.installation.incident'
    _description = 'Incidencia en Sitio durante Instalación'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(
        string='Código Incidencia',
        required=True,
        copy=False,
        readonly=True,
        default='Nuevo',
        index=True,
    )
    installation_id = fields.Many2one(
        'innova.installation.order',
        string='Orden de Instalación',
        required=True,
        ondelete='cascade',
        tracking=True,
        index=True,
    )
    sale_order_id = fields.Many2one(
        'sale.order',
        string='Pedido / Obra',
        related='installation_id.sale_order_id',
        store=True,
        readonly=True,
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Cliente',
        related='installation_id.partner_id',
        store=True,
        readonly=True,
    )
    company_id = fields.Many2one(
        'res.company',
        string='Compañía',
        related='installation_id.company_id',
        store=True,
        readonly=True,
    )
    installation_line_id = fields.Many2one(
        'innova.installation.order.line',
        string='Abertura Afectada',
        domain="[('order_id', '=', installation_id)]",
        ondelete='set null',
        tracking=True,
    )
    scheme_design_id = fields.Many2one(
        'product.scheme.design',
        string='Diseño Técnico',
        related='installation_line_id.scheme_design_id',
        store=True,
        readonly=True,
    )

    incident_type = fields.Selection([
        ('broken_glass', 'Vidrio Roto en Traslado / Obra'),
        ('damaged_profile', 'Perfil Golpeado o Rayado'),
        ('measurement_mismatch', 'Desajuste de Vano / Obra Civil'),
        ('missing_hardware', 'Herraje / Accesorio Faltante'),
        ('water_leak', 'Filtración / Sellado Perimetral'),
        ('other', 'Otro'),
    ], string='Tipo de Incidencia', default='broken_glass', required=True, tracking=True)

    severity = fields.Selection([
        ('low', 'Baja (Estética / Menor)'),
        ('medium', 'Media (Ajuste en Sitio)'),
        ('high', 'Alta (Bloquea Entrega de Posición)'),
        ('critical', 'Crítica (Seguridad / Reposición Urgente)'),
    ], string='Severidad', default='medium', required=True, tracking=True)

    reported_by_id = fields.Many2one(
        'res.users',
        string='Reportado Por',
        default=lambda self: self.env.user,
        readonly=True,
    )
    assigned_to_id = fields.Many2one(
        'res.users',
        string='Responsable de Solución',
        default=lambda self: self.env.user,
        tracking=True,
    )
    reported_date = fields.Datetime(string='Fecha de Reporte', default=fields.Datetime.now, readonly=True)
    resolved_date = fields.Datetime(string='Fecha de Solución', readonly=True, tracking=True)

    description = fields.Text(string='Descripción del Problema en Obra', required=True)
    resolution_notes = fields.Text(string='Acción Correctiva / Solución Aplicada')

    photo_before = fields.Binary(string='Foto Evidencia (Antes)', attachment=True)
    photo_before_filename = fields.Char(string='Nombre Foto Antes')
    photo_after = fields.Binary(string='Foto Solución (Después)', attachment=True)
    photo_after_filename = fields.Char(string='Nombre Foto Después')

    state = fields.Selection([
        ('open', 'Abierta'),
        ('in_progress', 'En Atención'),
        ('resolved', 'Resuelta'),
        ('closed', 'Cerrada'),
    ], string='Estado', default='open', required=True, tracking=True, index=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nuevo') == 'Nuevo':
                vals['name'] = self.env['ir.sequence'].next_by_code('innova.installation.incident') or 'INC-NEW'
        records = super().create(vals_list)
        for rec in records:
            if rec.installation_line_id:
                rec.installation_line_id.line_state = 'incident'
        return records

    def action_start_progress(self):
        self.write({'state': 'in_progress'})

    def action_resolve(self):
        for rec in self:
            if not (rec.resolution_notes or '').strip():
                raise UserError(_('Debe describir la acción correctiva / solución aplicada antes de marcar como Resuelta.'))
            rec.write({
                'state': 'resolved',
                'resolved_date': fields.Datetime.now(),
            })
            if rec.installation_line_id:
                rec.installation_line_id._compute_line_status()

    def action_close(self):
        for rec in self:
            if rec.state != 'resolved':
                raise UserError(_('La incidencia debe estar en estado Resuelta antes de cerrarla.'))
            rec.write({'state': 'closed'})

    def action_reopen(self):
        for rec in self:
            rec.write({'state': 'open', 'resolved_date': False})
            if rec.installation_line_id:
                rec.installation_line_id.line_state = 'incident'
