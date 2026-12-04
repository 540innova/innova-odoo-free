# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)

from odoo import models, fields, api, _


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    custom_serie_id = fields.Many2one(
        'product.serie', string='Serie (Sistema)', index=True,
        help="Sistema constructivo al que pertenece el producto (ej. Línea 20, Línea 25, Moderna 60, Moderna 85, Alvi 85).")
    custom_tipologia_id = fields.Many2one(
        'product.tipologia', string='Tipología Nombre', index=True,
        help="Tipología comercial vinculada al sistema seleccionado.")
    custom_material_code = fields.Char(
        string='Código de Material', index=True,
        help="Aleación o especificación técnica del material (ej. ALU-6063-T5, INOX-304, VID-DVH, SEL-EPDM).")

    custom_tipo_apertura_id = fields.Many2one(
        'product.tipo.apertura', string='Tipo de Apertura (Catálogo)',
        related='custom_tipologia_id.tipo_apertura_id', store=True, readonly=True)
    custom_nivel_trafico_id = fields.Many2one(
        'product.nivel.trafico', string='Nivel de Tráfico (Catálogo)',
        related='custom_tipologia_id.nivel_trafico_id', store=True, readonly=True)
    custom_requiere_vidrio = fields.Boolean(
        string='Requiere Vidrio',
        related='custom_tipologia_id.requiere_vidrio', store=True, readonly=True)

    @api.onchange('custom_serie_id')
    def _onchange_custom_serie_id(self):
        if self.custom_serie_id and self.custom_tipologia_id and self.custom_tipologia_id.serie_id != self.custom_serie_id:
            self.custom_tipologia_id = False

    def _apply_classification_rules(self, rules=None):
        self.ensure_one()
        if rules is None:
            rules = self.env['innova.inventory.classification.rule'].sudo().search(
                [('active', '=', True)], order='sequence asc, id asc'
            )
        vals = {}
        for rule in rules:
            if not rule.matches_product(self):
                continue
            if not self.custom_serie_id and not vals.get('custom_serie_id') and rule.custom_serie_id:
                vals['custom_serie_id'] = rule.custom_serie_id.id
            if not self.custom_tipologia_id and not vals.get('custom_tipologia_id') and rule.custom_tipologia_id:
                vals['custom_tipologia_id'] = rule.custom_tipologia_id.id
            if not self.custom_material_code and not vals.get('custom_material_code') and rule.custom_material_code:
                vals['custom_material_code'] = rule.custom_material_code
            if rule.custom_category_code and self.categ_id and not self.categ_id.custom_category_code:
                Cat = self.env['product.category'].sudo()
                if not Cat.search([('custom_category_code', '=', rule.custom_category_code)], limit=1):
                    self.categ_id.sudo().write({'custom_category_code': rule.custom_category_code})
        if vals:
            super(ProductTemplate, self.with_context(skip_innova_autoclassify=True)).write(vals)
            return True
        return False

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        if not self.env.context.get('skip_innova_autoclassify'):
            rules = self.env['innova.inventory.classification.rule'].sudo().search(
                [('active', '=', True)], order='sequence asc, id asc'
            )
            if rules:
                for rec in records:
                    rec._apply_classification_rules(rules=rules)
        return records

    def write(self, vals):
        res = super().write(vals)
        if not self.env.context.get('skip_innova_autoclassify') and any(
            k in vals for k in ('name', 'default_code', 'categ_id')
        ):
            rules = self.env['innova.inventory.classification.rule'].sudo().search(
                [('active', '=', True)], order='sequence asc, id asc'
            )
            if rules:
                for rec in self:
                    rec._apply_classification_rules(rules=rules)
        return res

    def action_auto_classify_innova_fields(self):
        from ..hooks import classify_existing_catalog_products
        classify_existing_catalog_products(self.env)
        rules = self.env['innova.inventory.classification.rule'].sudo().search(
            [('active', '=', True)], order='sequence asc, id asc'
        )
        for rec in self:
            rec._apply_classification_rules(rules=rules)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Clasificación Automática Completada'),
                'message': _('Se sincronizaron las Series, Tipologías, Códigos de Material y Reglas Parametrizables.'),
                'type': 'success',
                'sticky': False,
            },
        }
