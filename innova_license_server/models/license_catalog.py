# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _


class InnovaLicenseCatalog(models.Model):
    _name = 'innova.license.catalog'
    _description = 'Catálogo de Módulos Licenciables'
    _order = 'category, name'

    name = fields.Char(string='Nombre Comercial', required=True)
    technical_name = fields.Char(string='Nombre Técnico del Módulo', required=True, index=True)
    category = fields.Selection([
        ('native_odoo', 'Módulo Nativo de Odoo'),
        ('innova_ecosystem', 'Ecosistema 540 Innova'),
        ('third_party', 'Terceros / Personalizado'),
    ], string='Categoría', default='innova_ecosystem', required=True)
    installed_version = fields.Char(string='Versión Detectada', readonly=True)
    module_state = fields.Char(string='Estado en Instancia', readonly=True)
    protected_models = fields.Text(
        string='Modelos Protegidos (Opcional)',
        help='Lista separada por comas de modelos técnicos para bloqueo fino en el cliente.',
    )
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('technical_name_uniq', 'unique(technical_name)', 'El nombre técnico del módulo debe ser único en el catálogo.'),
    ]

    @api.model
    def _classify_module(self, mod):
        tech = (mod.name or '').lower()
        author = (mod.author or '').lower()
        if tech.startswith(('innova_', 'l10n_bo')) or '540 innova' in author:
            return 'innova_ecosystem'
        if 'odoo' in author or 'openerp' in author:
            return 'native_odoo'
        return 'third_party'

    @api.model
    def sync_from_ir_module(self):
        """Discover installed modules and applications automatically from ir.module.module."""
        IrModule = self.env['ir.module.module'].sudo()
        mods = IrModule.search(['|', ('state', '=', 'installed'), ('application', '=', True)])
        existing = {c.technical_name: c for c in self.sudo().with_context(active_test=False).search([])}
        created = updated = 0

        for mod in mods:
            if not mod.name:
                continue
            cat = self._classify_module(mod)
            vals = {
                'name': mod.shortdesc or mod.name,
                'category': cat,
                'installed_version': mod.installed_version or mod.latest_version or '',
                'module_state': mod.state or '',
            }
            if mod.name in existing:
                existing[mod.name].write(vals)
                updated += 1
            else:
                vals['technical_name'] = mod.name
                self.sudo().create(vals)
                created += 1
        return {'created': created, 'updated': updated}

    def action_sync_modules_now(self):
        res = self.sync_from_ir_module()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Catálogo Sincronizado'),
                'message': _('Se crearon %s módulos nuevos y se actualizaron %s desde ir.module.module.') % (res['created'], res['updated']),
                'type': 'success',
                'sticky': False,
            },
        }
