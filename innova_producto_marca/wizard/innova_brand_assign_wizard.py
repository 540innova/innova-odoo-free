# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)

import ast
from odoo import models, fields, api, _
from odoo.exceptions import UserError


class InnovaBrandAssignWizard(models.TransientModel):
    _name = 'innova.brand.assign.wizard'
    _description = 'Asignación masiva de marca a productos'

    brand_id = fields.Many2one(
        'innova.product.brand', string='Marca a asignar', required=True)
    only_unbranded = fields.Boolean(
        string='Solo productos sin marca', default=True)
    name_contains = fields.Char(
        string='Nombre contiene', help='Filtro parcial por nombre.')
    serie_name_filter = fields.Char(
        string='Serie contiene (opcional)',
        help='Si innova_pro_enterprise_fields está instalado, filtra por nombre de Serie.')
    material_code_filter = fields.Char(
        string='Código de Material contiene (opcional)',
        help='Si innova_pro_enterprise_fields está instalado, filtra por Código de Material.')
    has_innova_fields = fields.Boolean(
        string='Tiene campos Innova', compute='_compute_has_innova_fields')
    filter_domain = fields.Char(
        string='Dominio adicional', default='[]',
        help='Dominio Python sobre product.template. Ej: '
             "[('categ_id.name','ilike','Perfiles')]")
    product_count_preview = fields.Integer(
        string='Productos afectados', compute='_compute_preview')

    def _compute_has_innova_fields(self):
        tmpl_fields = self.env['product.template']._fields
        enabled = 'custom_serie_id' in tmpl_fields or 'custom_material_code' in tmpl_fields
        for rec in self:
            rec.has_innova_fields = enabled

    @api.depends('only_unbranded', 'name_contains', 'serie_name_filter', 'material_code_filter', 'filter_domain')
    def _compute_preview(self):
        for rec in self:
            rec.product_count_preview = len(rec._build_domain_products())

    def _build_domain_products(self):
        self.ensure_one()
        domain = []
        raw = (self.filter_domain or '[]').strip()
        try:
            extra = ast.literal_eval(raw)
            if isinstance(extra, list):
                domain += extra
        except Exception:
            raise UserError(_('Dominio adicional inválido: %s') % raw)
        if self.only_unbranded:
            domain.append(('innova_brand_id', '=', False))
        if self.name_contains:
            domain.append(('name', 'ilike', self.name_contains))

        tmpl_fields = self.env['product.template']._fields
        if self.serie_name_filter and 'custom_serie_id' in tmpl_fields:
            domain.append(('custom_serie_id.name', 'ilike', self.serie_name_filter.strip()))
        if self.material_code_filter and 'custom_material_code' in tmpl_fields:
            domain.append(('custom_material_code', 'ilike', self.material_code_filter.strip()))

        return self.env['product.template'].search(domain)

    def action_assign(self):
        self.ensure_one()
        products = self._build_domain_products()
        if not products:
            raise UserError(_('No hay productos que cumplan el filtro.'))
        products.write({'innova_brand_id': self.brand_id.id})
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Asignación masiva completada'),
                'message': _('Se asignó la marca %s a %s productos.') % (self.brand_id.name, len(products)),
                'type': 'success',
                'sticky': False,
            },
        }
