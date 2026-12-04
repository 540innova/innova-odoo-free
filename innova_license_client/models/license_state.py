# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
import html
import json
import socket
import urllib.request
from datetime import timedelta
from odoo import SUPERUSER_ID, api, fields, models, release, _
from odoo.exceptions import AccessError, UserError
from ..services.crypto_verify import DEFAULT_PUBLIC_KEY_PEM, verify_license_token

COMPANY_TYPE_LABELS = {
    'holding': 'Casa Matriz / Holding',
    'commercial': 'Comercial / Distribución',
    'manufacturing': 'Industrial / Manufactura',
    'services': 'Servicios / Consultoría',
    'retail_pos': 'Retail / POS',
    'branch': 'Sucursal',
    'custom': 'Personalizado',
}

TIER_LABELS = {
    'admin': 'Administrador / Sistema',
    'internal_full': 'Usuario Interno Estándar',
    'portal': 'Usuario Portal / Externo',
    'custom_group': 'Grupo Técnico Específico',
}


def _norm(val):
    return (val or '').strip().lower()


class InnovaLicenseState(models.Model):
    _name = 'innova.license.state'
    _description = 'Estado de Licencia Local (Cliente)'

    name = fields.Char(string='Referencia', default='Licencia de Instancia', readonly=True)

    # Datos de Instancia, Servidor, Base de Datos y Empresa Principal
    db_uuid = fields.Char(string='Huella de Base de Datos (database.uuid)', compute='_compute_runtime_metrics')
    db_name = fields.Char(string='Base de Datos (db_name)', compute='_compute_runtime_metrics')
    server_host = fields.Char(string='Servidor (server_host)', compute='_compute_runtime_metrics')
    odoo_version = fields.Char(string='Versión de Odoo', compute='_compute_runtime_metrics')
    main_company_name = fields.Char(string='Empresa Principal', compute='_compute_runtime_metrics')
    main_company_vat = fields.Char(string='NIT / RUC / VAT', compute='_compute_runtime_metrics')
    main_company_email = fields.Char(string='Correo Empresa', compute='_compute_runtime_metrics')
    main_company_phone = fields.Char(string='Teléfono Empresa', compute='_compute_runtime_metrics')
    base_url = fields.Char(string='Dominio / URL Base', compute='_compute_runtime_metrics')

    # Activación
    public_key_pem = fields.Text(
        string='Clave Pública Ed25519 (PEM)',
        default=lambda self: DEFAULT_PUBLIC_KEY_PEM,
    )
    lic_file = fields.Binary(string='Subir Archivo .lic', attachment=False)
    lic_filename = fields.Char(string='Nombre Archivo')
    signed_key = fields.Text(string='Llave Firmada (INNOVA-LIC-V1...)')

    status = fields.Selection([
        ('unlicensed', 'Sin Licencia'),
        ('valid', 'Vigente'),
        ('warning', 'Próxima a Vencer'),
        ('grace', 'Período de Gracia'),
        ('expired', 'Vencida'),
        ('tampered', 'Inválida / Manipulada'),
    ], string='Estado', default='unlicensed', readonly=True)

    license_id = fields.Char(string='Código de Licencia', readonly=True)
    key_version = fields.Integer(string='Versión de Llave', readonly=True)
    customer_name = fields.Char(string='Cliente Autorizado', readonly=True)
    license_type = fields.Char(string='Modalidad', readonly=True)
    expiry_date = fields.Date(string='Fecha de Vencimiento', readonly=True)
    grace_until = fields.Date(string='Gracia Hasta', readonly=True)
    days_remaining = fields.Integer(string='Días Restantes', compute='_compute_runtime_metrics')

    max_users = fields.Integer(string='Máx. Usuarios Contratados (Global)', readonly=True)
    active_users = fields.Integer(string='Usuarios Internos Activos', compute='_compute_runtime_metrics')
    max_companies = fields.Integer(string='Máx. Compañías Contratadas', readonly=True)
    active_companies = fields.Integer(string='Compañías Activas', compute='_compute_runtime_metrics')

    allowed_modules_json = fields.Text(string='Módulos Autorizados (JSON)', readonly=True)
    company_quotas_json = fields.Text(string='Cuotas por Empresa (JSON)', readonly=True)
    user_tiers_json = fields.Text(string='Cuotas por Tipo de Usuario (JSON)', readonly=True)
    last_seen_utc = fields.Datetime(string='Última Verificación UTC', readonly=True)
    status_message = fields.Char(string='Detalle de Estado', readonly=True)

    # Sincronización Online Opcional
    online_sync_enabled = fields.Boolean(string='Sincronización Online (Heartbeat)', default=False)
    sync_server_url = fields.Char(string='URL Servidor de Licencias')
    last_sync_utc = fields.Datetime(string='Último Heartbeat UTC', readonly=True)
    last_sync_status = fields.Char(string='Estado de Sincronización', readonly=True)

    # Tablas en Tiempo Real
    companies_users_html = fields.Html(string='Empresas y Usuarios', compute='_compute_live_dashboards', sanitize=False)
    installed_modules_html = fields.Html(string='Módulos Instalados vs Licencia', compute='_compute_live_dashboards', sanitize=False)
    instance_snapshot_json = fields.Text(string='Solicitud de Licencia (JSON Copiable)', compute='_compute_live_dashboards')

    @api.model
    def _get_db_uuid(self):
        return (self.env['ir.config_parameter'].sudo().get_param('database.uuid') or '').strip()

    @api.model
    def _get_server_host(self):
        try:
            return socket.gethostname()
        except Exception:
            return ''

    @api.model
    def _get_internal_active_users(self):
        return self.env['res.users'].sudo().search([
            ('active', '=', True),
            ('share', '=', False),
            ('id', '!=', SUPERUSER_ID),
        ])

    @api.model
    def _get_portal_active_users(self):
        grp_portal = self.env.ref('base.group_portal', raise_if_not_found=False)
        if not grp_portal:
            return self.env['res.users'].sudo().browse()
        return self.env['res.users'].sudo().search([
            ('active', '=', True),
            ('share', '=', True),
            ('groups_id', 'in', [grp_portal.id]),
            ('id', '!=', SUPERUSER_ID),
        ])

    @api.model
    def _count_internal_active_users(self):
        return len(self._get_internal_active_users())

    @api.model
    def get_singleton(self):
        rec = self.sudo().search([], limit=1)
        if not rec:
            rec = self.sudo().create({'name': 'Licencia de Instancia'})
        return rec

    def _match_company_rule(self, company, rule_name, rule_vat):
        c_vat = _norm(company.vat)
        c_name = _norm(company.name)
        r_vat = _norm(rule_vat)
        r_name = _norm(rule_name)
        if c_vat and r_vat and c_vat == r_vat:
            return True
        if c_name and r_name and c_name == r_name:
            return True
        return False

    def _get_company_quota_rule(self, company):
        self.ensure_one()
        if not company:
            return None
        try:
            rules = json.loads(self.company_quotas_json or '[]')
        except Exception:
            rules = []
        for r in rules:
            if self._match_company_rule(company, r.get('name'), r.get('vat')):
                return r
        return None

    def _count_users_for_tier(self, tier, group_xml_id='', company=None):
        """Count active users matching a user tier (admin, internal_full, portal, custom_group), optionally scoped to a company."""
        grp_sys = self.env.ref('base.group_system', raise_if_not_found=False)
        Users = self.env['res.users'].sudo()

        if tier == 'admin':
            if not grp_sys:
                pool = Users.browse()
            else:
                pool = Users.search([
                    ('active', '=', True),
                    ('share', '=', False),
                    ('id', '!=', SUPERUSER_ID),
                    ('groups_id', 'in', [grp_sys.id]),
                ])
        elif tier == 'internal_full':
            internal = self._get_internal_active_users()
            if grp_sys:
                pool = internal.filtered(lambda u: grp_sys.id not in u.groups_id.ids)
            else:
                pool = internal
        elif tier == 'portal':
            pool = self._get_portal_active_users()
        elif tier == 'custom_group':
            grp = self.env.ref((group_xml_id or '').strip(), raise_if_not_found=False) if group_xml_id else False
            if not grp:
                return 0
            pool = Users.search([
                ('active', '=', True),
                ('id', '!=', SUPERUSER_ID),
                ('groups_id', 'in', [grp.id]),
            ])
        else:
            return 0

        if company:
            pool = pool.filtered(lambda u: u.company_id.id == company.id or company.id in u.company_ids.ids)
        return len(pool)

    @api.depends('expiry_date', 'status')
    def _compute_runtime_metrics(self):
        today = fields.Date.context_today(self)
        icp = self.env['ir.config_parameter'].sudo()
        uuid_val = self._get_db_uuid()
        db_name_val = self.env.cr.dbname
        host_val = self._get_server_host()
        base_url = icp.get_param('web.base.url', '')
        main_comp = self.env['res.company'].sudo().search([], order='id asc', limit=1)
        active_u = self._count_internal_active_users()
        active_c = self.env['res.company'].sudo().search_count([])

        for rec in self:
            rec.db_uuid = uuid_val
            rec.db_name = db_name_val
            rec.server_host = host_val
            rec.odoo_version = release.version
            rec.main_company_name = main_comp.name if main_comp else ''
            rec.main_company_vat = main_comp.vat or '' if main_comp else ''
            rec.main_company_email = main_comp.email or '' if main_comp else ''
            rec.main_company_phone = main_comp.phone or '' if main_comp else ''
            rec.base_url = base_url
            rec.active_users = active_u
            rec.active_companies = active_c
            if rec.expiry_date:
                rec.days_remaining = (rec.expiry_date - today).days
            else:
                rec.days_remaining = 9999 if rec.license_type == 'perpetual' else 0

    @api.depends('allowed_modules_json', 'company_quotas_json', 'user_tiers_json', 'status')
    def _compute_live_dashboards(self):
        companies = self.env['res.company'].sudo().search([], order='id asc')
        users = self._get_internal_active_users()
        portal_users = self._get_portal_active_users()
        installed_mods = self.env['ir.module.module'].sudo().search(
            [('state', '=', 'installed')], order='name asc'
        )
        uuid_val = self._get_db_uuid()
        db_name_val = self.env.cr.dbname
        host_val = self._get_server_host()

        for rec in self:
            try:
                mods_cfg = json.loads(rec.allowed_modules_json or '{}')
            except Exception:
                mods_cfg = {}
            allowed_set = set(mods_cfg.get('native') or []) | set(mods_cfg.get('ecosystem') or [])

            # --- 1. Companies Table ---
            comp_rows = []
            snap_companies = []
            for comp in companies:
                primary_u = users.filtered(lambda u: u.company_id.id == comp.id)
                multi_u = users.filtered(lambda u: comp.id in u.company_ids.ids or u.company_id.id == comp.id)
                comp_portal = portal_users.filtered(lambda u: u.company_id.id == comp.id or comp.id in u.company_ids.ids)
                rule = rec._get_company_quota_rule(comp)
                q_max = int(rule['max_users']) if (rule and rule.get('max_users')) else 0
                c_type = COMPANY_TYPE_LABELS.get((rule or {}).get('company_type'), 'Estándar') if rule else 'Global'
                if q_max > 0:
                    badge = '<span class="badge text-bg-danger">Excedido</span>' if len(multi_u) > q_max else '<span class="badge text-bg-success">OK</span>'
                    q_txt = str(q_max)
                else:
                    badge = '<span class="badge text-bg-secondary">Global</span>'
                    q_txt = 'Global'
                comp_rows.append(
                    f"<tr><td>{html.escape(comp.name or '')}</td>"
                    f"<td>{html.escape(comp.vat or '-')}</td>"
                    f"<td>{html.escape(c_type)}</td>"
                    f"<td class='text-center'>{len(primary_u)}</td>"
                    f"<td class='text-center'><b>{len(multi_u)}</b></td>"
                    f"<td class='text-center'>{len(comp_portal)}</td>"
                    f"<td class='text-center'>{q_txt}</td>"
                    f"<td class='text-center'>{badge}</td></tr>"
                )
                snap_companies.append({
                    'name': comp.name or '',
                    'vat': comp.vat or '',
                    'primary_users': len(primary_u),
                    'assigned_users': len(multi_u),
                    'portal_users': len(comp_portal),
                })

            # --- 2. User Tiers Summary Table ---
            try:
                tier_rules = json.loads(rec.user_tiers_json or '[]')
            except Exception:
                tier_rules = []

            tier_rows = []
            if tier_rules:
                for tr in tier_rules:
                    t_key = tr.get('tier') or ''
                    t_grp = tr.get('group_xml_id') or ''
                    t_max = int(tr.get('max_users') or 0)
                    t_cname = tr.get('company_name') or ''
                    t_cvat = tr.get('company_vat') or ''
                    target_comp = None
                    if t_cname or t_cvat:
                        for comp in companies:
                            if rec._match_company_rule(comp, t_cname, t_cvat):
                                target_comp = comp
                                break
                    cnt = rec._count_users_for_tier(t_key, t_grp, company=target_comp)
                    lbl = TIER_LABELS.get(t_key, t_key)
                    if t_key == 'custom_group' and t_grp:
                        lbl = f"{lbl} ({t_grp})"
                    scope_lbl = target_comp.name if target_comp else (t_cname or 'Global (Toda la BD)')
                    t_badge = '<span class="badge text-bg-danger">Excedido</span>' if (t_max and cnt > t_max) else '<span class="badge text-bg-success">OK</span>'
                    tier_rows.append(
                        f"<tr><td>{html.escape(lbl)}</td>"
                        f"<td>{html.escape(scope_lbl)}</td>"
                        f"<td class='text-center'><b>{cnt}</b></td>"
                        f"<td class='text-center'>{t_max}</td>"
                        f"<td class='text-center'>{t_badge}</td></tr>"
                    )
            else:
                # Default live breakdown by standard user types even before tier rules are configured
                for t_key in ('admin', 'internal_full', 'portal'):
                    cnt = rec._count_users_for_tier(t_key)
                    tier_rows.append(
                        f"<tr><td>{html.escape(TIER_LABELS[t_key])}</td>"
                        f"<td>Global (Toda la BD)</td>"
                        f"<td class='text-center'><b>{cnt}</b></td>"
                        f"<td class='text-center'>-</td>"
                        f"<td class='text-center'><span class='badge text-bg-secondary'>Informativo</span></td></tr>"
                    )

            # --- 3. Internal Users Table ---
            user_rows = []
            grp_sys = self.env.ref('base.group_system', raise_if_not_found=False)
            for u in users:
                allowed_c = ', '.join(u.company_ids.mapped('name'))
                login_dt = fields.Datetime.to_string(u.login_date) if u.login_date else '-'
                u_profile = 'Administrador' if (grp_sys and grp_sys.id in u.groups_id.ids) else 'Interno Estándar'
                user_rows.append(
                    f"<tr><td>{html.escape(u.name or '')}</td>"
                    f"<td><code>{html.escape(u.login or '')}</code></td>"
                    f"<td>{u_profile}</td>"
                    f"<td>{html.escape(u.company_id.name or '-')}</td>"
                    f"<td>{html.escape(allowed_c)}</td>"
                    f"<td>{html.escape(login_dt)}</td></tr>"
                )

            rec.companies_users_html = (
                "<h5>Empresas Configuradas en esta Instancia</h5>"
                "<div class='table-responsive mb-4'><table class='table table-sm table-bordered'>"
                "<thead class='table-light'><tr><th>Empresa</th><th>NIT / VAT</th><th>Perfil / Tipo</th>"
                "<th class='text-center'>Usuarios Princ.</th><th class='text-center'>Usuarios Acceso</th>"
                "<th class='text-center'>Portal</th><th class='text-center'>Cupo Licencia</th><th class='text-center'>Estado</th></tr></thead>"
                f"<tbody>{''.join(comp_rows)}</tbody></table></div>"
                "<h5>Usuarios por Tipo y Empresa</h5>"
                "<div class='table-responsive mb-4'><table class='table table-sm table-bordered'>"
                "<thead class='table-light'><tr><th>Tipo de Usuario</th><th>Alcance / Empresa</th>"
                "<th class='text-center'>Activos</th><th class='text-center'>Cupo Contratado</th><th class='text-center'>Estado</th></tr></thead>"
                f"<tbody>{''.join(tier_rows)}</tbody></table></div>"
                "<h5>Usuarios Internos Activos</h5>"
                "<div class='table-responsive'><table class='table table-sm table-striped table-bordered'>"
                "<thead class='table-light'><tr><th>Usuario</th><th>Login</th><th>Perfil</th><th>Empresa Principal</th><th>Empresas Permitidas</th><th>Último Acceso</th></tr></thead>"
                f"<tbody>{''.join(user_rows)}</tbody></table></div>"
            )

            # --- 4. Installed Modules Table ---
            mod_rows = []
            snap_mods = []
            for m in installed_mods:
                tech = m.name or ''
                author = (m.author or '').lower()
                if tech.startswith(('innova_', 'l10n_bo')) or '540 innova' in author:
                    cat_lbl = 'Ecosistema 540 Innova'
                elif 'odoo' in author or 'openerp' in author:
                    cat_lbl = 'Nativo Odoo'
                else:
                    cat_lbl = 'Terceros'
                is_auth = tech in allowed_set
                auth_badge = '<span class="badge text-bg-success">Autorizado</span>' if is_auth else '<span class="badge text-bg-secondary">No listado</span>'
                mod_rows.append(
                    f"<tr><td>{html.escape(m.shortdesc or tech)}</td>"
                    f"<td><code>{html.escape(tech)}</code></td>"
                    f"<td>{cat_lbl}</td>"
                    f"<td>{html.escape(m.installed_version or '-')}</td>"
                    f"<td class='text-center'>{auth_badge}</td></tr>"
                )
                if m.application or tech.startswith(('innova_', 'l10n_bo')):
                    snap_mods.append(tech)

            rec.installed_modules_html = (
                f"<p class='text-muted small'>Total módulos instalados detectados automáticamente: <b>{len(installed_mods)}</b></p>"
                "<div class='table-responsive'><table class='table table-sm table-striped table-bordered'>"
                "<thead class='table-light'><tr><th>Módulo</th><th>Nombre Técnico</th><th>Categoría</th><th>Versión</th><th class='text-center'>Licencia</th></tr></thead>"
                f"<tbody>{''.join(mod_rows)}</tbody></table></div>"
            )

            # --- 5. Copyable License Request Snapshot ---
            snapshot = {
                'db_uuid': uuid_val,
                'db_name': db_name_val,
                'server_host': host_val,
                'odoo_version': release.version,
                'active_internal_users': len(users),
                'active_portal_users': len(portal_users),
                'user_breakdown': {
                    'admin': rec._count_users_for_tier('admin'),
                    'internal_full': rec._count_users_for_tier('internal_full'),
                    'portal': len(portal_users),
                },
                'companies': snap_companies,
                'key_installed_modules': sorted(snap_mods),
            }
            rec.instance_snapshot_json = json.dumps(snapshot, indent=2, ensure_ascii=False)

    def _evaluate_and_save(self, token, pub_pem):
        self.ensure_one()
        now_dt = fields.Datetime.now()
        today = fields.Date.context_today(self)

        try:
            payload = verify_license_token(token, pub_pem)
        except Exception as exc:
            self.write({'status': 'tampered', 'status_message': str(exc)})
            raise UserError(str(exc))

        local_uuid = self._get_db_uuid()
        lic_uuid = (payload.get('db_uuid') or '').strip()
        if lic_uuid and local_uuid and lic_uuid != local_uuid:
            msg = _('La licencia pertenece a otra base de datos (UUID no coincide).')
            self.write({'status': 'tampered', 'status_message': msg})
            raise UserError(msg)

        if self.last_seen_utc and now_dt < (self.last_seen_utc - timedelta(hours=24)):
            msg = _('Se detectó un retroceso anómalo en el reloj del servidor.')
            self.write({'status': 'tampered', 'status_message': msg})
            return False

        lic_type = payload.get('type') or 'annual'
        exp_str = payload.get('expires_at')
        exp_date = fields.Date.to_date(exp_str) if exp_str else False
        grace_days = int(payload.get('grace_days') or 0)
        grace_until = (exp_date + timedelta(days=grace_days)) if exp_date else False

        if lic_type == 'perpetual' or not exp_date:
            status = 'valid'
            msg = _('Licencia perpetua vigente.')
        elif today <= exp_date:
            rem = (exp_date - today).days
            status = 'warning' if rem <= 15 else 'valid'
            msg = _('Licencia próxima a vencer en %s día(s).') % rem if rem <= 15 else _('Licencia vigente.')
        elif grace_until and today <= grace_until:
            rem_g = (grace_until - today).days
            status = 'grace'
            msg = _('Licencia vencida: en período de gracia (%s día(s) restantes).') % rem_g
        else:
            status = 'expired'
            msg = _('Licencia vencida. Cargue una nueva llave para reactivar los módulos.')

        limits = payload.get('limits') or {}
        modules = payload.get('modules') or {}
        companies_quotas = payload.get('companies') or []
        user_tiers = payload.get('user_tiers') or []

        self.write({
            'signed_key': token.strip(),
            'public_key_pem': pub_pem.strip(),
            'status': status,
            'license_id': payload.get('lic_id') or '',
            'key_version': int(payload.get('key_ver') or 1),
            'customer_name': payload.get('customer') or '',
            'license_type': lic_type,
            'expiry_date': exp_date,
            'grace_until': grace_until,
            'max_users': int(limits.get('max_users') or 0),
            'max_companies': int(limits.get('max_companies') or 0),
            'allowed_modules_json': json.dumps(modules),
            'company_quotas_json': json.dumps(companies_quotas),
            'user_tiers_json': json.dumps(user_tiers),
            'last_seen_utc': now_dt if (not self.last_seen_utc or now_dt > self.last_seen_utc) else self.last_seen_utc,
            'status_message': msg,
        })
        return True

    def action_activate_license(self):
        self.ensure_one()
        token = (self.signed_key or '').strip()
        if self.lic_file:
            token = base64.b64decode(self.lic_file).decode('utf-8').strip()
        if not token:
            raise UserError(_('Pegue la llave firmada o suba un archivo .lic antes de activar.'))
        pub_pem = (self.public_key_pem or DEFAULT_PUBLIC_KEY_PEM or '').strip()
        self._evaluate_and_save(token, pub_pem)
        if self.lic_file:
            self.write({'lic_file': False, 'lic_filename': False})
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Licencia Validada'),
                'message': self.status_message or _('Licencia activada correctamente.'),
                'type': 'success' if self.status in ('valid', 'warning') else 'warning',
                'sticky': False,
            },
        }

    def action_sync_heartbeat(self):
        self.ensure_one()
        url_base = (self.sync_server_url or '').strip().rstrip('/')
        if not url_base or not self.license_id:
            raise UserError(_('Configure la URL del Servidor y active una licencia antes de sincronizar.'))
        endpoint = f"{url_base}/api/v1/license/heartbeat"
        body = json.dumps({
            'lic_id': self.license_id,
            'db_uuid': self._get_db_uuid(),
            'key_ver': int(self.key_version or 0),
            'active_users': self._count_internal_active_users(),
            'active_companies': self.env['res.company'].sudo().search_count([]),
        }).encode('utf-8')
        req = urllib.request.Request(endpoint, data=body, headers={'Content-Type': 'application/json'}, method='POST')
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode('utf-8'))
        except Exception as exc:
            self.write({'last_sync_status': f'Error: {exc}'})
            raise UserError(_('No se pudo conectar al servidor de licencias: %s') % exc)

        now_dt = fields.Datetime.now()
        if data.get('revoked'):
            self.write({
                'status': 'expired',
                'status_message': _('Licencia revocada remotamente por el proveedor.'),
                'last_sync_utc': now_dt,
                'last_sync_status': 'revoked',
            })
        elif data.get('status') == 'renewed' and data.get('signed_key'):
            pub_pem = (self.public_key_pem or DEFAULT_PUBLIC_KEY_PEM or '').strip()
            self._evaluate_and_save(data['signed_key'], pub_pem)
            self.write({'last_sync_utc': now_dt, 'last_sync_status': f"Renovada a v{data.get('key_ver')}"})
        else:
            self.write({'last_sync_utc': now_dt, 'last_sync_status': f"OK ({data.get('status', 'active')})"})
        return {'type': 'ir.actions.client', 'tag': 'reload'}

    @api.model
    def _cron_check_license_health(self):
        rec = self.get_singleton()
        if rec.signed_key and (rec.public_key_pem or DEFAULT_PUBLIC_KEY_PEM):
            try:
                rec._evaluate_and_save(rec.signed_key, rec.public_key_pem or DEFAULT_PUBLIC_KEY_PEM)
            except Exception:
                pass
        if rec.online_sync_enabled and rec.sync_server_url and rec.license_id:
            try:
                rec.action_sync_heartbeat()
            except Exception:
                pass

    @api.model
    def check_module_licensed(self, technical_name, company=None):
        """Check module entitlement globally or for a specific company profile (backwards-compatible)."""
        rec = self.get_singleton()
        if rec.status in ('unlicensed', 'expired', 'tampered'):
            raise AccessError(_('El módulo "%s" requiere una licencia vigente.') % technical_name)

        target_company = company or self.env.company
        if target_company:
            comp_rule = rec._get_company_quota_rule(target_company)
            if comp_rule and comp_rule.get('modules'):
                comp_allowed = set(comp_rule.get('modules') or [])
                if technical_name not in comp_allowed:
                    raise AccessError(
                        _('El módulo "%s" no está habilitado para la empresa "%s" en su licencia (%s).')
                        % (technical_name, target_company.name, rec.license_id or 'N/A')
                    )
                return True

        try:
            mods = json.loads(rec.allowed_modules_json or '{}')
        except Exception:
            mods = {}
        allowed = set(mods.get('native') or []) | set(mods.get('ecosystem') or [])
        if technical_name not in allowed:
            raise AccessError(_('El módulo "%s" no está incluido en su licencia (%s).') % (technical_name, rec.license_id or 'N/A'))
        return True

    @api.model
    def get_banner_status(self):
        rec = self.get_singleton()
        if rec.status == 'unlicensed':
            return {'show': False}
        if rec.status in ('expired', 'tampered'):
            return {'show': True, 'level': 'danger', 'message': rec.status_message or _('Licencia inválida o vencida.')}
        if rec.status in ('grace', 'warning'):
            return {'show': True, 'level': 'warning', 'message': rec.status_message or _('Atención con su licencia.')}
        if rec.max_users and rec.active_users >= int(rec.max_users * 0.9):
            return {'show': True, 'level': 'info', 'message': _('Usuarios activos al límite: %s / %s.') % (rec.active_users, rec.max_users)}
        return {'show': False}
