# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class InnovaProductBrand(models.Model):
    _name = 'innova.product.brand'
    _description = 'Marca Comercial de Producto'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'
    _rec_name = 'name'

    name = fields.Char(string='Marca', required=True, tracking=True)
    code = fields.Char(string='Código', tracking=True)
    company_id = fields.Many2one(
        'res.company', string='Compañía', default=False, index=True,
        help='Dejar vacío para compartir la marca entre todas las compañías.')
    manufacturer = fields.Char(string='Fabricante')
    country_id = fields.Many2one('res.country', string='País de origen')
    website = fields.Char(string='Sitio web')
    logo = fields.Image(string='Logotipo', max_width=256, max_height=256)
    certifications = fields.Text(
        string='Certificaciones', help='ISO, ASTM, ensayos de laboratorio, etc.')
    warranty_months = fields.Integer(string='Garantía (meses)', default=12)
    support_email = fields.Char(string='Email de soporte')
    support_phone = fields.Char(string='Teléfono de soporte')
    notes = fields.Text(string='Notas internas')
    active = fields.Boolean(string='Activo', default=True, tracking=True)
    product_ids = fields.One2many(
        'product.template', 'innova_brand_id', string='Productos')
    product_count = fields.Integer(
        string='Productos', compute='_compute_product_count')
    inventory_qty_total = fields.Float(
        string='Stock Total (u.)', compute='_compute_inventory_metrics')
    inventory_value_total = fields.Float(
        string='Valor de Inventario', compute='_compute_inventory_metrics')

    _sql_constraints = [
        ('name_uniq', 'unique(name)',
         'Ya existe una marca con ese nombre.'),
    ]

    @api.constrains('code')
    def _check_code_unique(self):
        for rec in self:
            if not rec.code:
                continue
            dup = self.search_count([
                ('code', '=', rec.code), ('id', '!=', rec.id)])
            if dup:
                raise ValidationError(_(
                    'El código de marca %s ya está en uso.') % rec.code)

    @api.depends('product_ids')
    def _compute_product_count(self):
        for rec in self:
            rec.product_count = len(rec.product_ids)

    def _compute_inventory_metrics(self):
        for rec in self:
            totals = rec.get_inventory_totals()
            rec.inventory_qty_total = totals['qty']
            rec.inventory_value_total = totals['value']

    def action_view_products(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Productos de %s') % self.name,
            'res_model': 'product.template',
            'view_mode': 'tree,form,kanban',
            'domain': [('innova_brand_id', '=', self.id)],
            'context': {
                'default_innova_brand_id': self.id,
                'search_default_group_brand': 1,
            },
        }

    def get_inventory_rows(self):
        # Filas de inventario actual por producto de la marca
        self.ensure_one()
        rows = []
        for product in self.product_ids:
            variants = product.product_variant_ids
            qty = sum(variants.mapped('qty_available')) if variants else 0.0
            value = qty * (product.standard_price or 0.0)
            rows.append({'product': product, 'qty': qty, 'value': value})
        return rows

    def get_inventory_totals(self):
        rows = self.get_inventory_rows()
        return {
            'qty': sum(r['qty'] for r in rows),
            'value': sum(r['value'] for r in rows),
        }
