# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError, ValidationError


class InnovaOffcut(models.Model):
    _name = 'innova.offcut'
    _description = 'Retazo / Sobrante Reutilizable (1D / 2D)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(
        string='Código de Retazo',
        required=True,
        copy=False,
        readonly=True,
        default='Nuevo',
        index=True,
    )
    offcut_type = fields.Selection([
        ('linear_1d', 'Perfil Lineal (1D)'),
        ('sheet_2d', 'Plancha de Vidrio (2D)'),
    ], string='Tipo de Retazo', default='linear_1d', required=True, tracking=True, index=True)

    company_id = fields.Many2one(
        'res.company',
        string='Compañía',
        default=lambda self: self.env.company,
        required=True,
        index=True,
    )
    currency_id = fields.Many2one(
        'res.currency',
        related='company_id.currency_id',
        readonly=True,
    )
    location_id = fields.Many2one(
        'stock.location',
        string='Ubicación de Almacén',
        domain="[('usage', '=', 'internal')]",
        default=lambda self: self._default_offcut_location(),
        tracking=True,
    )
    rack_position = fields.Char(
        string='Rack / Posición Física',
        help='Ubicación física exacta en taller (ej. Rack A-03, Caballete V-02).',
        tracking=True,
    )

    product_id = fields.Many2one(
        'product.product',
        string='Producto / Insumo',
        required=True,
        tracking=True,
        index=True,
    )
    serie_id = fields.Many2one(
        'product.serie',
        string='Serie / Sistema',
        tracking=True,
    )
    color_id = fields.Many2one(
        'innova.color',
        string='Color / Acabado',
        tracking=True,
        index=True,
    )

    # Dimensiones en milímetros
    length_mm = fields.Float(string='Largo Útil (mm)', default=0.0, tracking=True)
    width_mm = fields.Float(string='Ancho Útil (mm)', default=0.0, tracking=True)
    height_mm = fields.Float(string='Alto Útil (mm)', default=0.0, tracking=True)

    area_m2 = fields.Float(
        string='Área Útil (m²)',
        compute='_compute_metrics',
        store=True,
        digits=(12, 4),
    )
    qty_uom = fields.Float(
        string='Cantidad Útil (m / m²)',
        compute='_compute_metrics',
        store=True,
        digits=(12, 4),
        help='Metros lineales (m) para retazos 1D o metros cuadrados (m²) para retazos 2D.',
    )
    dimensions_display = fields.Char(
        string='Medidas',
        compute='_compute_metrics',
        store=True,
    )

    # Valorización y Ahorro
    unit_cost = fields.Float(
        string='Costo Unitario Ref.',
        compute='_compute_unit_cost',
        store=True,
        readonly=False,
        digits='Product Price',
    )
    estimated_value = fields.Monetary(
        string='Valor Estimado / Ahorro',
        compute='_compute_metrics',
        store=True,
        currency_field='currency_id',
    )

    # Trazabilidad Origen / Padre-Hijo / Consumo
    origin_sale_order_id = fields.Many2one('sale.order', string='Obra / Pedido Origen', tracking=True)
    origin_mo_id = fields.Many2one('mrp.production', string='Orden Fabricación Origen', tracking=True)
    parent_offcut_id = fields.Many2one('innova.offcut', string='Retazo Padre', readonly=True, index=True)
    child_offcut_ids = fields.One2many('innova.offcut', 'parent_offcut_id', string='Retazos Hijos (Split)')
    child_count = fields.Integer(string='Sub-Retazos', compute='_compute_child_count')

    reserved_sale_order_id = fields.Many2one('sale.order', string='Reservado para Pedido', tracking=True)
    reserved_mo_id = fields.Many2one('mrp.production', string='Reservado para MO', tracking=True)
    consumed_sale_order_id = fields.Many2one('sale.order', string='Consumido en Pedido', readonly=True)
    consumed_mo_id = fields.Many2one('mrp.production', string='Consumido en MO', readonly=True)
    consumed_date = fields.Datetime(string='Fecha de Consumo', readonly=True)

    state = fields.Selection([
        ('available', 'Disponible'),
        ('reserved', 'Reservado'),
        ('consumed', 'Consumido'),
        ('scrapped', 'Descartado / Merma'),
    ], string='Estado', default='available', required=True, tracking=True, index=True)

    notes = fields.Text(string='Observaciones')

    @api.model
    def _default_offcut_location(self):
        loc_id = self.env['ir.config_parameter'].sudo().get_param(
            'innova_offcut_inventory.default_offcut_location_id', False
        )
        if loc_id:
            loc = self.env['stock.location'].sudo().browse(int(loc_id)).exists()
            if loc:
                return loc.id
        wh = self.env['stock.warehouse'].sudo().search([('company_id', '=', self.env.company.id)], limit=1)
        return wh.lot_stock_id.id if wh else False

    @api.model
    def get_thresholds(self):
        icp = self.env['ir.config_parameter'].sudo()
        return {
            'min_linear_mm': float(icp.get_param('innova_offcut_inventory.min_linear_offcut_mm', '1000.0') or 1000.0),
            'min_sheet_w': float(icp.get_param('innova_offcut_inventory.min_sheet_width_mm', '400.0') or 400.0),
            'min_sheet_h': float(icp.get_param('innova_offcut_inventory.min_sheet_height_mm', '400.0') or 400.0),
        }

    @api.depends('product_id')
    def _compute_unit_cost(self):
        for rec in self:
            if rec.product_id and not rec.unit_cost:
                rec.unit_cost = rec.product_id.standard_price or 0.0

    @api.depends('offcut_type', 'length_mm', 'width_mm', 'height_mm', 'unit_cost')
    def _compute_metrics(self):
        for rec in self:
            if rec.offcut_type == 'linear_1d':
                qty = (rec.length_mm or 0.0) / 1000.0
                rec.area_m2 = 0.0
                rec.qty_uom = qty
                rec.dimensions_display = f"{int(rec.length_mm or 0)} mm"
            else:
                area = ((rec.width_mm or 0.0) * (rec.height_mm or 0.0)) / 1_000_000.0
                qty = area
                rec.area_m2 = area
                rec.qty_uom = area
                rec.dimensions_display = f"{int(rec.width_mm or 0)} × {int(rec.height_mm or 0)} mm"
            rec.estimated_value = qty * (rec.unit_cost or 0.0)

    @api.depends('child_offcut_ids')
    def _compute_child_count(self):
        for rec in self:
            rec.child_count = len(rec.child_offcut_ids)

    @api.constrains('offcut_type', 'length_mm', 'width_mm', 'height_mm')
    def _check_dimensions(self):
        for rec in self:
            if rec.offcut_type == 'linear_1d' and rec.length_mm <= 0:
                raise ValidationError(_('Para un retazo lineal 1D, el Largo Útil (mm) debe ser mayor a 0.'))
            if rec.offcut_type == 'sheet_2d' and (rec.width_mm <= 0 or rec.height_mm <= 0):
                raise ValidationError(_('Para un retazo 2D de vidrio, el Ancho y Alto (mm) deben ser mayores a 0.'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nuevo') == 'Nuevo':
                vals['name'] = self.env['ir.sequence'].next_by_code('innova.offcut') or 'RET-NEW'
        return super().create(vals_list)

    def matches_requirement(self, product_id, offcut_type, req_length=0.0, req_width=0.0, req_height=0.0, color_id=False, allow_rotation=True):
        """Check if this available offcut satisfies the requested dimensions & attributes."""
        self.ensure_one()
        if self.state != 'available':
            return False
        if self.product_id.id != product_id:
            return False
        if self.offcut_type != offcut_type:
            return False
        if offcut_type == 'linear_1d':
            if color_id and self.color_id and self.color_id.id != color_id:
                return False
            return self.length_mm >= (req_length or 0.0)
        # sheet_2d
        fits_normal = (self.width_mm >= req_width and self.height_mm >= req_height)
        fits_rotated = allow_rotation and (self.width_mm >= req_height and self.height_mm >= req_width)
        return fits_normal or fits_rotated

    def action_reserve(self, sale_order=False, mo=False):
        for rec in self:
            if rec.state != 'available':
                raise UserError(_('El retazo %s no está disponible para reservar.') % rec.name)
            vals = {'state': 'reserved'}
            if sale_order:
                vals['reserved_sale_order_id'] = sale_order.id
            if mo:
                vals['reserved_mo_id'] = mo.id
            rec.write(vals)
            rec.message_post(body=_('Retazo reservado para obra/producción.'))

    def action_release_reservation(self):
        for rec in self:
            if rec.state != 'reserved':
                continue
            rec.write({
                'state': 'available',
                'reserved_sale_order_id': False,
                'reserved_mo_id': False,
            })
            rec.message_post(body=_('Reserva liberada; retazo nuevamente disponible.'))

    def action_open_consume_wizard(self):
        self.ensure_one()
        if self.state not in ('available', 'reserved'):
            raise UserError(_('Solo se pueden consumir retazos en estado Disponible o Reservado.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Consumir / Cortar Retazo'),
            'res_model': 'innova.offcut.consume.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_offcut_id': self.id,
                'default_sale_order_id': self.reserved_sale_order_id.id if self.reserved_sale_order_id else False,
                'default_mo_id': self.reserved_mo_id.id if self.reserved_mo_id else False,
            },
        }

    def action_scrap(self):
        if not self.env.user.has_group('innova_offcut_inventory.group_offcut_supervisor') and not self.env.is_superuser():
            raise AccessError(_('Solo un Supervisor de Producción puede descartar retazos como merma.'))
        for rec in self:
            if rec.state == 'consumed':
                raise UserError(_('No se puede descartar un retazo ya consumido.'))
            rec.write({
                'state': 'scrapped',
                'reserved_sale_order_id': False,
                'reserved_mo_id': False,
            })
            rec.message_post(body=_('Retazo marcado como merma definitiva.'))

    def action_view_children(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Retazos Hijos (Split)'),
            'res_model': 'innova.offcut',
            'view_mode': 'tree,form',
            'domain': [('parent_offcut_id', '=', self.id)],
        }
