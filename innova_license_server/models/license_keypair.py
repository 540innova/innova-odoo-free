# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
from odoo import api, fields, models, _
from ..services.crypto_service import compute_fingerprint, generate_ed25519_keypair


class InnovaLicenseKeypair(models.Model):
    _name = 'innova.license.keypair'
    _description = 'Par de Claves Criptográficas Ed25519'
    _order = 'is_default desc, id desc'

    name = fields.Char(string='Nombre de Clave', required=True, default=lambda self: _('Par Ed25519'))
    active = fields.Boolean(default=True)
    is_default = fields.Boolean(string='Clave Activa por Defecto', default=False)
    created_date = fields.Datetime(string='Fecha de Creación', default=fields.Datetime.now, readonly=True)
    fingerprint = fields.Char(string='Huella SHA-256', readonly=True)

    private_key_pem = fields.Text(
        string='Clave Privada Ed25519 (PEM)',
        readonly=True,
        groups='innova_license_server.group_license_manager',
    )
    public_key_pem = fields.Text(
        string='Clave Pública Ed25519 (PEM)',
        readonly=True,
    )
    private_key_file = fields.Binary(
        string='Descargar Clave Privada (.pem)',
        compute='_compute_pem_files',
        groups='innova_license_server.group_license_manager',
    )
    private_key_filename = fields.Char(compute='_compute_pem_files')
    public_key_file = fields.Binary(
        string='Descargar Clave Pública (.pem)',
        compute='_compute_pem_files',
    )
    public_key_filename = fields.Char(compute='_compute_pem_files')

    @api.depends('private_key_pem', 'public_key_pem', 'name')
    def _compute_pem_files(self):
        for rec in self:
            slug = (rec.fingerprint or str(rec.id or 'new')).replace(':', '')
            rec.private_key_filename = f"innova_ed25519_private_{slug}.pem"
            rec.public_key_filename = f"innova_ed25519_public_{slug}.pem"
            rec.private_key_file = base64.b64encode(rec.private_key_pem.encode('ascii')) if rec.private_key_pem else False
            rec.public_key_file = base64.b64encode(rec.public_key_pem.encode('ascii')) if rec.public_key_pem else False

    @api.model
    def action_create_new_keypair(self, name=None):
        priv_pem, pub_pem = generate_ed25519_keypair()
        fp = compute_fingerprint(pub_pem)
        self.sudo().search([('is_default', '=', True)]).write({'is_default': False})
        rec = self.sudo().create({
            'name': name or _('Clave Ed25519 (%s)') % fp[:9],
            'is_default': True,
            'fingerprint': fp,
            'private_key_pem': priv_pem,
            'public_key_pem': pub_pem,
        })
        return rec

    def action_generate_new_keypair_ui(self):
        rec = self.action_create_new_keypair()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Clave Ed25519 Generada'),
            'res_model': 'innova.license.keypair',
            'res_id': rec.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_set_default(self):
        self.ensure_one()
        self.sudo().search([('id', '!=', self.id), ('is_default', '=', True)]).write({'is_default': False})
        self.is_default = True

    @api.model
    def get_or_create_default(self):
        rec = self.sudo().search([('is_default', '=', True), ('active', '=', True)], limit=1)
        if not rec:
            rec = self.sudo().search([('active', '=', True)], limit=1)
        if not rec:
            rec = self.action_create_new_keypair(name=_('Clave Maestra Ed25519 (Automática)'))
        return rec
