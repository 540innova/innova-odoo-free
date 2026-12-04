# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
import json
from datetime import timedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from ..services.crypto_service import sign_license_payload

LICENSE_DAYS = {
    'trial': 15,
    'monthly': 30,
    'quarterly': 90,
    'semiannual': 180,
    'annual': 365,
    'perpetual': 0,
}

COMPANY_TYPES = [
    ('holding', 'Casa Matriz / Holding'),
    ('commercial', 'Comercial / Distribución'),
    ('manufacturing', 'Industrial / Manufactura'),
    ('services', 'Servicios / Consultoría'),
    ('retail_pos', 'Retail / Punto de Venta'),
    ('branch', 'Sucursal'),
    ('custom', 'Personalizado'),
]

USER_TIERS = [
    ('admin', 'Administrador / Sistema (base.group_system)'),
    ('internal_full', 'Usuario Interno Estándar (base.group_user)'),
    ('portal', 'Usuario Portal / Cliente Externo (base.group_portal)'),
    ('custom_group', 'Grupo Técnico Específico'),
]


class InnovaLicenseContractCompany(models.Model):
    _name = 'innova.license.contract.company'
    _description = 'Cuota de Licencia por Empresa (Multi-Compañía)'
    _order = 'id'

    contract_id = fields.Many2one('innova.license.contract', string='Contrato', required=True, ondelete='cascade')
    company_name = fields.Char(string='Nombre de Empresa', required=True)
    company_vat = fields.Char(string='NIT / RUC / RFC')
    company_type = fields.Selection(COMPANY_TYPES, string='Tipo de Empresa', default='commercial', required=True)
    plan_id = fields.Many2one('innova.license.plan', string='Plan de Empresa (Opcional)')
    max_users = fields.Integer(string='Máx. Usuarios Internos', default=5, required=True)
    max_portal_users = fields.Integer(string='Máx. Usuarios Portal (0 = Ilimitado)', default=0, required=True)
    module_ids = fields.Many2many(
        'innova.license.catalog',
        'innova_license_contract_comp_mod_rel',
        'company_line_id',
        'catalog_id',
        string='Módulos Específicos (Opcional)',
    )

    @api.onchange('plan_id')
    def _onchange_plan_id(self):
        if self.plan_id:
            self.module_ids = [(6, 0, self.plan_id.module_ids.ids)]
            if not self.max_users or self.max_users == 5:
                self.max_users = self.plan_id.default_max_users

    @api.constrains('max_users', 'max_portal_users')
    def _check_max_users(self):
        for rec in self:
            if rec.max_users < 1:
                raise ValidationError(_('El cupo de usuarios internos por empresa debe ser al menos 1.'))
            if rec.max_portal_users < 0:
                raise ValidationError(_('El cupo de usuarios portal por empresa no puede ser negativo.'))

    def name_get(self):
        res = []
        for rec in self:
            label = rec.company_name or ''
            if rec.company_vat:
                label = f"{label} ({rec.company_vat})"
            res.append((rec.id, label))
        return res


class InnovaLicenseContractUserTier(models.Model):
    _name = 'innova.license.contract.user.tier'
    _description = 'Cuota de Licencia por Tipo de Usuario'
    _order = 'id'

    contract_id = fields.Many2one('innova.license.contract', string='Contrato', required=True, ondelete='cascade')
    user_tier = fields.Selection(USER_TIERS, string='Tipo de Usuario', default='internal_full', required=True)
    group_xml_id = fields.Char(
        string='XML ID de Grupo Técnico',
        help='Solo para "Grupo Técnico Específico", ej. point_of_sale.group_pos_user o sales_team.group_sale_salesman.',
    )
    company_line_id = fields.Many2one(
        'innova.license.contract.company',
        string='Empresa Específica (Vacío = Global)',
        domain="[('contract_id', '=', contract_id)]",
        ondelete='cascade',
    )
    max_users = fields.Integer(string='Máx. Usuarios en este Perfil', default=5, required=True)

    @api.constrains('max_users', 'user_tier', 'group_xml_id')
    def _check_tier_rules(self):
        for rec in self:
            if rec.max_users < 1:
                raise ValidationError(_('El cupo por tipo de usuario debe ser al menos 1.'))
            if rec.user_tier == 'custom_group' and not (rec.group_xml_id or '').strip():
                raise ValidationError(_('Debe indicar el XML ID del grupo técnico cuando el tipo es "Grupo Técnico Específico".'))


class InnovaLicenseContract(models.Model):
    _name = 'innova.license.contract'
    _description = 'Contrato de Licencia Emitida'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='Código de Licencia', required=True, copy=False, readonly=True, default='Nuevo')
    partner_id = fields.Many2one('res.partner', string='Cliente / Titular', required=True, tracking=True)
    server_node_id = fields.Many2one(
        'innova.license.server.node',
        string='Nodo / Servidor Odoo',
        tracking=True,
        help='Servidor físico/VPS donde corre esta base de datos (permite gestionar múltiples bases en un mismo servidor).',
    )
    db_name = fields.Char(
        string='Nombre de Base de Datos (Opcional)',
        tracking=True,
        help='Nombre técnico de la base PostgreSQL (ej. PARSIB, INNOVA).',
    )
    db_uuid = fields.Char(
        string='Huella de Base de Datos (database.uuid)',
        required=True,
        index=True,
        tracking=True,
    )
    odoo_version = fields.Selection([
        ('17.0', 'Odoo 17.0'),
        ('18.0', 'Odoo 18.0'),
        ('19.0', 'Odoo 19.0'),
        ('20.0', 'Odoo 20.0'),
    ], string='Versión Odoo Principal', default='17.0', required=True)

    keypair_id = fields.Many2one(
        'innova.license.keypair',
        string='Par de Claves Ed25519',
        default=lambda self: self.env['innova.license.keypair'].sudo().get_or_create_default().id,
    )
    public_key_pem = fields.Text(
        string='Clave Pública Ed25519 (Copiar al Cliente)',
        related='keypair_id.public_key_pem',
        readonly=True,
    )

    plan_id = fields.Many2one('innova.license.plan', string='Plan Base', tracking=True)
    module_ids = fields.Many2many(
        'innova.license.catalog',
        'innova_license_contract_catalog_rel',
        'contract_id',
        'catalog_id',
        string='Módulos Licenciados',
    )
    company_line_ids = fields.One2many(
        'innova.license.contract.company',
        'contract_id',
        string='Empresas y Cuotas Específicas',
    )
    user_tier_ids = fields.One2many(
        'innova.license.contract.user.tier',
        'contract_id',
        string='Cuotas por Tipo de Usuario',
    )

    license_type = fields.Selection([
        ('trial', 'Evaluación / Trial (15 días)'),
        ('monthly', 'Mensual (30 días)'),
        ('quarterly', 'Trimestral (90 días)'),
        ('semiannual', 'Semestral (180 días)'),
        ('annual', 'Anual (365 días)'),
        ('perpetual', 'Perpetua'),
    ], string='Modalidad', default='annual', required=True, tracking=True)

    issue_date = fields.Date(string='Fecha de Emisión', default=fields.Date.context_today, required=True)
    expiry_date = fields.Date(string='Fecha de Vencimiento', tracking=True)
    support_until = fields.Date(string='Soporte / Actualizaciones Hasta')
    grace_days = fields.Integer(string='Días de Gracia', default=7, required=True)

    max_users = fields.Integer(string='Máx. Usuarios Internos (Global)', default=10, required=True, tracking=True)
    max_companies = fields.Integer(string='Máx. Compañías', default=1, required=True, tracking=True)
    online_heartbeat = fields.Boolean(string='Habilitar Heartbeat Online', default=True)
    soft_lock_mode = fields.Selection([
        ('readonly', 'Solo Lectura al Vencer'),
        ('menu_hide', 'Ocultar Menús al Vencer'),
    ], string='Modo al Vencer', default='readonly', required=True)

    state = fields.Selection([
        ('draft', 'Borrador'),
        ('active', 'Activa'),
        ('grace', 'En Gracia'),
        ('expired', 'Vencida'),
        ('revoked', 'Revocada'),
    ], string='Estado', default='draft', required=True, tracking=True)

    key_version = fields.Integer(string='Versión de Llave', default=0, readonly=True, copy=False)
    signed_key = fields.Text(string='Llave Firmada (INNOVA-LIC-V1...)', readonly=True, copy=False)
    payload_preview_json = fields.Text(string='Vista Previa del Payload JSON', readonly=True, copy=False)
    lic_file = fields.Binary(string='Archivo .lic', readonly=True, copy=False, attachment=True)
    lic_filename = fields.Char(string='Nombre Archivo .lic', readonly=True, copy=False)

    audit_ids = fields.One2many('innova.license.audit', 'contract_id', string='Auditoría')

    @api.onchange('plan_id')
    def _onchange_plan_id(self):
        if self.plan_id:
            self.module_ids = [(6, 0, self.plan_id.module_ids.ids)]
            self.max_users = self.plan_id.default_max_users
            self.max_companies = self.plan_id.default_max_companies
            self.grace_days = self.plan_id.default_grace_days

    @api.onchange('license_type', 'issue_date')
    def _onchange_license_type(self):
        if self.license_type == 'perpetual':
            self.expiry_date = False
        elif self.issue_date:
            days = LICENSE_DAYS.get(self.license_type, 365)
            self.expiry_date = self.issue_date + timedelta(days=days)

    @api.constrains('max_users', 'max_companies', 'grace_days')
    def _check_positive_limits(self):
        for rec in self:
            if rec.max_users < 1:
                raise ValidationError(_('El límite máximo de usuarios debe ser al menos 1.'))
            if rec.max_companies < 1:
                raise ValidationError(_('El límite máximo de compañías debe ser al menos 1.'))
            if rec.grace_days < 0:
                raise ValidationError(_('Los días de gracia no pueden ser negativos.'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nuevo') == 'Nuevo':
                vals['name'] = self.env['ir.sequence'].next_by_code('innova.license.contract') or 'LIC-NEW'
            if vals.get('license_type') != 'perpetual' and not vals.get('expiry_date'):
                base_date = fields.Date.to_date(vals.get('issue_date')) if vals.get('issue_date') else fields.Date.context_today(self)
                days = LICENSE_DAYS.get(vals.get('license_type', 'annual'), 365)
                vals['expiry_date'] = base_date + timedelta(days=days)
        return super().create(vals_list)

    def _build_payload_dict(self, next_version):
        self.ensure_one()
        native_mods = sorted(self.module_ids.filtered(lambda m: m.category == 'native_odoo').mapped('technical_name'))
        eco_mods = sorted(self.module_ids.filtered(lambda m: m.category != 'native_odoo').mapped('technical_name'))
        companies_list = []
        for cl in self.company_line_ids:
            companies_list.append({
                'name': (cl.company_name or '').strip(),
                'vat': (cl.company_vat or '').strip(),
                'company_type': cl.company_type or 'commercial',
                'max_users': int(cl.max_users),
                'max_portal_users': int(cl.max_portal_users or 0),
                'modules': sorted(cl.module_ids.mapped('technical_name')),
            })
        user_tiers_list = []
        for ut in self.user_tier_ids:
            user_tiers_list.append({
                'tier': ut.user_tier,
                'group_xml_id': (ut.group_xml_id or '').strip(),
                'company_name': (ut.company_line_id.company_name or '').strip() if ut.company_line_id else '',
                'company_vat': (ut.company_line_id.company_vat or '').strip() if ut.company_line_id else '',
                'max_users': int(ut.max_users),
            })
        return {
            'v': 1,
            'lic_id': self.name,
            'key_ver': next_version,
            'issuer': self.env.company.name or '540 Innova',
            'customer': self.partner_id.name,
            'db_uuid': (self.db_uuid or '').strip(),
            'db_name': (self.db_name or '').strip(),
            'server_host': (self.server_node_id.server_host or '').strip() if self.server_node_id else '',
            'odoo_versions': ['17.0', '18.0', '19.0', '20.0'],
            'type': self.license_type,
            'issued_at': fields.Date.to_string(self.issue_date or fields.Date.context_today(self)),
            'expires_at': fields.Date.to_string(self.expiry_date) if (self.license_type != 'perpetual' and self.expiry_date) else None,
            'support_until': fields.Date.to_string(self.support_until) if self.support_until else None,
            'grace_days': int(self.grace_days or 0),
            'limits': {
                'max_users': int(self.max_users),
                'max_companies': int(self.max_companies),
            },
            'companies': companies_list,
            'user_tiers': user_tiers_list,
            'modules': {
                'native': native_mods,
                'ecosystem': eco_mods,
            },
            'features': {
                'online_heartbeat': bool(self.online_heartbeat),
                'soft_lock_mode': self.soft_lock_mode,
            },
        }

    def _sign_and_store(self, event_type='issued', notes=''):
        for rec in self:
            if not rec.module_ids:
                raise UserError(_('Debe seleccionar al menos un módulo licenciado antes de emitir la llave.'))
            if rec.license_type != 'perpetual' and not rec.expiry_date:
                raise UserError(_('Debe indicar una fecha de vencimiento para licencias no perpetuas.'))
            if rec.server_node_id and rec.server_node_id.max_databases > 0:
                other_active = rec.server_node_id.contract_ids.filtered(
                    lambda c: c.id != rec.id and c.state in ('active', 'grace')
                )
                if len(other_active) + 1 > rec.server_node_id.max_databases:
                    raise UserError(
                        _('El servidor "%s" alcanzó su límite máximo de bases de datos activas (%s).')
                        % (rec.server_node_id.name, rec.server_node_id.max_databases)
                    )
            kp = rec.keypair_id or self.env['innova.license.keypair'].sudo().get_or_create_default()
            if not kp.private_key_pem:
                kp = self.env['innova.license.keypair'].sudo().action_create_new_keypair()
            next_ver = (rec.key_version or 0) + 1
            payload = rec._build_payload_dict(next_ver)
            token = sign_license_payload(payload, kp.private_key_pem)
            filename = f"{rec.name}_v{next_ver}.lic"
            rec.write({
                'keypair_id': kp.id,
                'key_version': next_ver,
                'signed_key': token,
                'payload_preview_json': json.dumps(payload, indent=2, ensure_ascii=False),
                'lic_file': base64.b64encode(token.encode('utf-8')),
                'lic_filename': filename,
                'state': 'active',
            })
            self.env['innova.license.audit'].create({
                'contract_id': rec.id,
                'event_type': event_type,
                'key_version': next_ver,
                'notes': notes or _('Llave Ed25519 v%s generada.') % next_ver,
            })

    def action_issue_license(self):
        self._sign_and_store(event_type='issued', notes=_('Generación / emisión de llave INNOVA-LIC-V1.'))

    def action_sync_catalog_now(self):
        return self.env['innova.license.catalog'].action_sync_modules_now()

    def action_open_renew_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Renovar / Ampliar Licencia'),
            'res_model': 'innova.license.renew.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_contract_id': self.id,
                'default_license_type': self.license_type,
                'default_max_users': self.max_users,
                'default_max_companies': self.max_companies,
                'default_module_ids': [(6, 0, self.module_ids.ids)],
            },
        }

    def action_revoke_license(self):
        for rec in self:
            rec.write({'state': 'revoked'})
            self.env['innova.license.audit'].create({
                'contract_id': rec.id,
                'event_type': 'revoked',
                'key_version': rec.key_version,
                'notes': _('Licencia revocada por el administrador.'),
            })
