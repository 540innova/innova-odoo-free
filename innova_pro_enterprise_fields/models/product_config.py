# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)

from odoo import models, fields, api, _


class ProductSerie(models.Model):
    # Usar solo _name permite funcionar standalone y fusionarse limpiamente si innova_pro_enterprise esta instalado
    _name = 'product.serie'
    _inherit = 'product.serie'
    _description = 'Serie de Producto (Sistema)'

    name = fields.Char(string='Nombre de la Serie', required=True, translate=True)
    tipologia_count = fields.Integer(
        string='Cant. Tipologías', compute='_compute_tipologia_count')

    def _compute_tipologia_count(self):
        Tipologia = self.env['product.tipologia']
        for rec in self:
            rec.tipologia_count = Tipologia.search_count([('serie_id', '=', rec.id)])


class ProductTipoApertura(models.Model):
    _name = 'product.tipo.apertura'
    _description = 'Tipo de Apertura (Parametrizable)'
    _order = 'name asc'

    name = fields.Char(
        string='Tipo de Apertura', required=True, translate=True,
        help="Ej: Corrediza, Batiente, Proyectante, Pivotante, Fijo...")
    code = fields.Char(string='Código Técnico', help="Ej: CORR, BAT, PROY, FIJO")
    active = fields.Boolean(string='Activo', default=True)


class ProductNivelTrafico(models.Model):
    _name = 'product.nivel.trafico'
    _description = 'Nivel de Tráfico (Parametrizable)'
    _order = 'name asc'

    name = fields.Char(
        string='Nivel de Tráfico', required=True, translate=True,
        help="Ej: Residencial / Estándar, Comercial / Medio, Alto Tráfico / Industrial...")
    code = fields.Char(string='Código de Tráfico', help="Ej: RES, COM, IND")
    active = fields.Boolean(string='Activo', default=True)


class ProductTipologia(models.Model):
    _name = 'product.tipologia'
    _inherit = 'product.tipologia'
    _description = 'Tipología de Producto'
    _order = 'serie_id, name'

    name = fields.Char(string='Nombre de la Tipología', required=True, translate=True)
    serie_id = fields.Many2one(
        'product.serie', string='Serie (Sistema)', required=True, ondelete='cascade')
    tipo_apertura_id = fields.Many2one(
        'product.tipo.apertura', string='Tipo de Apertura', ondelete='set null')
    cantidad_hojas = fields.Integer(string='Cantidad de Hojas', default=0)
    aplicacion = fields.Char(
        string='Aplicación / Uso', translate=True,
        help="Ej: Baños, Comercial, Residencial, Fachadas...")
    requiere_vidrio = fields.Boolean(
        string='Requiere Vidrio', default=True,
        help="Útil para excluir mallas mosquiteras de los reportes de vidrio.")
    nivel_trafico_id = fields.Many2one(
        'product.nivel.trafico', string='Nivel de Tráfico', ondelete='set null')


class InnovaInventoryClassificationRule(models.Model):
    _name = 'innova.inventory.classification.rule'
    _description = 'Regla Parametrizable de Autoclasificación de Inventario'
    _order = 'sequence asc, id asc'

    name = fields.Char(string='Nombre de Regla', required=True)
    sequence = fields.Integer(string='Prioridad', default=10)
    active = fields.Boolean(string='Activo', default=True)

    # Condiciones de coincidencia
    keyword_match = fields.Char(
        string='Palabra Clave en Nombre',
        help='Texto a buscar (sin distinguir mayúsculas) en el nombre del producto.')
    sku_prefix = fields.Char(
        string='Prefijo de SKU (Referencia Interna)',
        help='Prefijo inicial de default_code (ej. L20-, VID-, HRR-).')
    category_id = fields.Many2one(
        'product.category', string='Categoría de Producto', ondelete='set null')

    # Valores a asignar automáticamente
    custom_serie_id = fields.Many2one('product.serie', string='Asignar Serie', ondelete='set null')
    custom_tipologia_id = fields.Many2one('product.tipologia', string='Asignar Tipología', ondelete='set null')
    custom_material_code = fields.Char(string='Asignar Código de Material')
    custom_category_code = fields.Char(string='Sugerir Código de Categoría')

    def matches_product(self, product):
        self.ensure_one()
        if not self.active:
            return False
        if self.category_id and product.categ_id != self.category_id:
            return False
        if self.sku_prefix:
            code = (product.default_code or '').strip().upper()
            if not code.startswith(self.sku_prefix.strip().upper()):
                return False
        if self.keyword_match:
            pname = (product.name or '').lower()
            if self.keyword_match.strip().lower() not in pname:
                return False
        return bool(self.category_id or self.sku_prefix or self.keyword_match)

    def action_apply_rules_to_unclassified(self):
        rules = self.sudo().search([('active', '=', True)], order='sequence asc, id asc')
        products = self.env['product.template'].sudo().search([
            '|', '|',
            ('custom_serie_id', '=', False),
            ('custom_tipologia_id', '=', False),
            ('custom_material_code', '=', False),
        ])
        updated = 0
        for prod in products:
            if prod._apply_classification_rules(rules=rules):
                updated += 1
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Autoclasificación Inteligente Completada'),
                'message': _('Se actualizaron %s productos sin sobrescribir clasificaciones previas.') % updated,
                'type': 'success',
                'sticky': False,
            },
        }
