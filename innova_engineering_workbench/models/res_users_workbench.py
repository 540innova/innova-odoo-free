# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models


class ResUsersInnovaWorkbenchPreference(models.Model):
    _inherit = 'res.users'

    innova_default_design_ui = fields.Selection([
        ('auto', 'Automático por Rol (Workbench 3 Paneles para Comercial / Ficha Completa para Ing. Avanzada)'),
        ('workbench', 'Siempre Workbench Unificado 3 Paneles (Estilo OP 2.1)'),
        ('classic', 'Siempre Ficha Técnica Multipestaña Completa'),
    ], string='Interfaz Predeterminada de Diseños 540', default='auto', required=True)

    @property
    def SELF_READABLE_FIELDS(self):
        return super().SELF_READABLE_FIELDS + ['innova_default_design_ui']

    @property
    def SELF_WRITEABLE_FIELDS(self):
        return super().SELF_WRITEABLE_FIELDS + ['innova_default_design_ui']

    def _should_use_3d_workbench_by_default(self):
        """Return True when the user should land on the unified 3-Panel Workbench by default."""
        self.ensure_one()
        pref = self.innova_default_design_ui or 'auto'
        if pref == 'workbench':
            return True
        if pref == 'classic':
            return False
        # 'auto': Advanced Engineering group opens multi-tab sheet; commercial/standard users open 3-Panel Workbench
        is_adv = self.has_group('innova_engineering_workbench.group_innova_advanced_engineering')
        return not is_adv
