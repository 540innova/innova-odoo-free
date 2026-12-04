# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import models


class IrModuleModule(models.Model):
    _inherit = 'ir.module.module'

    def _trigger_license_catalog_sync(self):
        if 'innova.license.catalog' in self.env:
            try:
                with self.env.cr.savepoint():
                    self.env['innova.license.catalog'].sudo().sync_from_ir_module()
            except Exception:
                pass

    def button_immediate_install(self):
        res = super().button_immediate_install()
        self._trigger_license_catalog_sync()
        return res

    def button_immediate_upgrade(self):
        res = super().button_immediate_upgrade()
        self._trigger_license_catalog_sync()
        return res

    def update_list(self):
        res = super().update_list()
        self._trigger_license_catalog_sync()
        return res
