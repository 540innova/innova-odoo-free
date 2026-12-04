# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import json
from odoo import models

CORE_SAFE_MODULES = {
    'base', 'web', 'mail', 'bus', 'base_setup', 'auth_signup',
    'innova_license_client', 'innova_license_server',
}


class IrUiMenu(models.Model):
    _inherit = 'ir.ui.menu'

    def _get_effective_licensed_modules(self, lic):
        comp_rule = lic._get_company_quota_rule(self.env.company)
        if comp_rule and comp_rule.get('modules'):
            allowed = set(comp_rule.get('modules') or [])
        else:
            try:
                mods = json.loads(lic.allowed_modules_json or '{}')
            except Exception:
                mods = {}
            allowed = set(mods.get('native') or []) | set(mods.get('ecosystem') or [])

        if not allowed:
            return set()

        # Incluir submódulos técnicos dependientes (application=False) de los módulos licenciados
        # Ejemplo: licenciar 'sale_management' habilita automáticamente menús de 'sale' y 'sales_team'
        # sin habilitar otras aplicaciones independientes como 'account' o 'stock'.
        IrModule = self.env['ir.module.module'].sudo()
        licensed_recs = IrModule.search([('name', 'in', list(allowed)), ('state', '=', 'installed')])
        dep_names = set(licensed_recs.mapped('dependencies_id.name'))
        if dep_names:
            non_app_deps = IrModule.search([
                ('name', 'in', list(dep_names)),
                ('application', '=', False),
                ('state', '=', 'installed'),
            ]).mapped('name')
            allowed.update(non_app_deps)
        return allowed

    def _visible_menu_ids(self, debug=False):
        visible_ids = super()._visible_menu_ids(debug=debug)
        if not visible_ids or 'innova.license.state' not in self.env:
            return visible_ids

        lic = self.env['innova.license.state'].sudo().get_singleton()
        if lic.status == 'unlicensed':
            return visible_ids

        imd_rows = self.env['ir.model.data'].sudo().search_read(
            [('model', '=', 'ir.ui.menu'), ('res_id', 'in', list(visible_ids))],
            ['res_id', 'module'],
        )
        menu_module = {r['res_id']: r['module'] for r in imd_rows}

        if lic.status in ('expired', 'tampered'):
            allowed = set()
        else:
            allowed = self._get_effective_licensed_modules(lic)

        filtered = set()
        for mid in visible_ids:
            mod = menu_module.get(mid)
            if not mod or mod in CORE_SAFE_MODULES or mod in allowed:
                filtered.add(mid)
        return filtered
