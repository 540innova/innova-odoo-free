# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import json
from odoo import SUPERUSER_ID, api, models, _
from odoo.exceptions import UserError


class ResUsers(models.Model):
    _inherit = 'res.users'

    def _check_license_user_quota(self):
        lic = self.env['innova.license.state'].sudo().get_singleton()
        if lic.status not in ('valid', 'warning', 'grace'):
            return

        # 1. Cupo Global de usuarios internos activos (v1.2.0)
        if lic.max_users > 0:
            active_internal = lic._count_internal_active_users()
            if active_internal > lic.max_users:
                raise UserError(
                    _('Límite global de usuarios de licencia alcanzado (%s / %s usuarios internos activos).')
                    % (active_internal, lic.max_users)
                )

        # 2. Cupo Específico por Empresa (Multi-Compañía v1.2.0 + Portal v1.3.0)
        if lic.company_quotas_json and lic.company_quotas_json != '[]':
            all_internal = lic._get_internal_active_users()
            all_portal = lic._get_portal_active_users()
            touched_companies = self.mapped('company_id') | self.mapped('company_ids')
            for comp in touched_companies:
                rule = lic._get_company_quota_rule(comp)
                if not rule:
                    continue
                comp_max = int(rule.get('max_users') or 0)
                if comp_max > 0:
                    comp_users = all_internal.filtered(
                        lambda u: u.company_id.id == comp.id or comp.id in u.company_ids.ids
                    )
                    if len(comp_users) > comp_max:
                        raise UserError(
                            _('Límite de usuarios internos para la empresa "%s" alcanzado (%s / %s).')
                            % (comp.name, len(comp_users), comp_max)
                        )
                comp_portal_max = int(rule.get('max_portal_users') or 0)
                if comp_portal_max > 0:
                    comp_portals = all_portal.filtered(
                        lambda u: u.company_id.id == comp.id or comp.id in u.company_ids.ids
                    )
                    if len(comp_portals) > comp_portal_max:
                        raise UserError(
                            _('Límite de usuarios portal para la empresa "%s" alcanzado (%s / %s).')
                            % (comp.name, len(comp_portals), comp_portal_max)
                        )

        # 3. Cupo por Tipo de Usuario (user_tiers v1.3.0; omitido si está vacío o llave v1.2.0)
        if lic.user_tiers_json and lic.user_tiers_json != '[]':
            try:
                tier_rules = json.loads(lic.user_tiers_json or '[]')
            except Exception:
                tier_rules = []
            all_companies = self.env['res.company'].sudo().search([])
            for tr in tier_rules:
                t_max = int(tr.get('max_users') or 0)
                if t_max <= 0:
                    continue
                t_key = tr.get('tier') or ''
                t_grp = tr.get('group_xml_id') or ''
                t_cname = tr.get('company_name') or ''
                t_cvat = tr.get('company_vat') or ''
                target_comp = None
                if t_cname or t_cvat:
                    for comp in all_companies:
                        if lic._match_company_rule(comp, t_cname, t_cvat):
                            target_comp = comp
                            break
                    if not target_comp:
                        continue
                cnt = lic._count_users_for_tier(t_key, t_grp, company=target_comp)
                if cnt > t_max:
                    scope_txt = _(' en la empresa "%s"') % target_comp.name if target_comp else ''
                    tier_txt = f"{t_key} ({t_grp})" if (t_key == 'custom_group' and t_grp) else t_key
                    raise UserError(
                        _('Límite de usuarios para el perfil "%s"%s alcanzado (%s / %s).')
                        % (tier_txt, scope_txt, cnt, t_max)
                    )

    @api.model_create_multi
    def create(self, vals_list):
        users = super().create(vals_list)
        if any(u.active and u.id != SUPERUSER_ID for u in users):
            users._check_license_user_quota()
        return users

    def write(self, vals):
        res = super().write(vals)
        if vals.get('active') is True or 'groups_id' in vals or 'company_id' in vals or 'company_ids' in vals:
            self._check_license_user_quota()
        return res


class ResCompany(models.Model):
    _inherit = 'res.company'

    @api.model_create_multi
    def create(self, vals_list):
        companies = super().create(vals_list)
        lic = self.env['innova.license.state'].sudo().get_singleton()
        if lic.status in ('valid', 'warning', 'grace') and lic.max_companies > 0:
            total_c = self.sudo().search_count([])
            if total_c > lic.max_companies:
                raise UserError(
                    _('Límite de compañías de licencia alcanzado (%s / %s).')
                    % (total_c, lic.max_companies)
                )
        return companies
