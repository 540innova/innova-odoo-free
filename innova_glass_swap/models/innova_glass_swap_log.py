# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)

from odoo import models, fields, _


class InnovaGlassSwapLog(models.Model):
    _name = 'innova.glass.swap.log'
    _description = 'Registro de Sustitución de Vidrios'
    _order = 'id desc'

    date = fields.Datetime(string='Fecha', default=fields.Datetime.now)
    user_id = fields.Many2one('res.users', string='Usuario', default=lambda self: self.env.user)
    scheme_id = fields.Many2one('product.scheme.design', string='Diseño', required=True, ondelete='cascade')
    is_compound_scheme = fields.Boolean(string='Diseño Compuesto', default=False)
    old_glass_id = fields.Many2one('product.product', string='Vidrio anterior')
    new_glass_id = fields.Many2one('product.product', string='Vidrio nuevo')
    old_thickness_mm = fields.Float(string='Espesor anterior (mm)')
    new_thickness_mm = fields.Float(string='Espesor nuevo (mm)')
    lines_count = fields.Integer(string='Elementos')

    def action_revert(self):
        wizard_helper = self.env['innova.glass.swap.wizard']
        for log in self:
            if not log.scheme_id or not log.old_glass_id or not log.new_glass_id:
                continue
            old_thickness = log.old_thickness_mm or wizard_helper._extract_thickness_from_product(log.old_glass_id)
            reverted_count, _dummy, _is_comp = wizard_helper._apply_swap_to_scheme(
                log.scheme_id, log.new_glass_id, log.old_glass_id, old_thickness
            )
            if not reverted_count:
                continue
            log.scheme_id.message_post(
                body=_('<b>Reversión de Sustitución</b><br/>Usuario: %s<br/>Se restauró %s (%s mm) en %s elementos.') % (
                    self.env.user.name, log.old_glass_id.name, old_thickness, reverted_count),
                message_type='notification',
                subtype_xmlid='mail.mt_note'
            )
        return True
