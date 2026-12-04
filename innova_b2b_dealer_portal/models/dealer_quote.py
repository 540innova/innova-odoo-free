# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class InnovaDealerQuote(models.Model):
    _name = 'innova.dealer.quote'
    _description = 'Proyecto / Presupuesto B2B de Distribuidor'
    _inherit = ['mail.thread', 'portal.mixin']
    _order = 'id desc'

    name = fields.Char(
        string='Referencia Proyecto B2B',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('Nuevo'),
    )
    dealer_partner_id = fields.Many2one(
        'res.partner',
        string='Distribuidor / Estudio',
        required=True,
        tracking=True,
        default=lambda self: self.env.user.partner_id.commercial_partner_id,
    )
    end_customer_name = fields.Char(
        string='Cliente Final (Propietario / Constructora)',
        required=True,
        default='Cliente Particular',
        tracking=True,
    )
    end_customer_phone = fields.Char(string='Teléfono / WhatsApp Cliente Final')
    project_reference = fields.Char(string='Obra / Edificio / Ubicación')
    notes = fields.Text(string='Observaciones del Proyecto')

    state = fields.Selection([
        ('draft', 'En Diseño'),
        ('quoted', 'Cotizado a Cliente Final'),
        ('ordered', 'Enviado a Fábrica'),
        ('cancelled', 'Cancelado'),
    ], string='Estado', default='draft', tracking=True)

    currency_id = fields.Many2one(
        'res.currency',
        string='Moneda',
        default=lambda self: self.env.company.currency_id,
    )
    dealer_discount_percent = fields.Float(
        string='Descuento Fábrica Aplicado (%)',
        compute='_compute_dealer_pricing_rules',
        store=True,
        readonly=False,
    )
    dealer_retail_markup_percent = fields.Float(
        string='Margen Cliente Final Aplicado (%)',
        compute='_compute_dealer_pricing_rules',
        store=True,
        readonly=False,
    )

    line_ids = fields.One2many(
        'innova.dealer.quote.line',
        'dealer_quote_id',
        string='Aberturas Configuradas',
    )
    factory_net_total = fields.Monetary(
        string='Total Neto Fábrica (Costo Distribuidor)',
        compute='_compute_totals',
        store=True,
        currency_field='currency_id',
    )
    end_customer_total = fields.Monetary(
        string='Total Venta Cliente Final (Marca Blanca)',
        compute='_compute_totals',
        store=True,
        currency_field='currency_id',
    )
    dealer_margin_amount = fields.Monetary(
        string='Ganancia Bruta Distribuidor',
        compute='_compute_totals',
        store=True,
        currency_field='currency_id',
    )
    sale_order_id = fields.Many2one(
        'sale.order',
        string='Pedido de Venta Fábrica',
        readonly=True,
        copy=False,
    )

    @api.depends('dealer_partner_id', 'dealer_partner_id.dealer_discount_percent', 'dealer_partner_id.dealer_retail_markup_percent')
    def _compute_dealer_pricing_rules(self):
        for rec in self:
            partner = rec.dealer_partner_id.commercial_partner_id
            rec.dealer_discount_percent = float(partner.dealer_discount_percent if partner else 15.0)
            rec.dealer_retail_markup_percent = float(partner.dealer_retail_markup_percent if partner else 35.0)

    @api.depends('line_ids.factory_net_subtotal', 'line_ids.end_customer_subtotal')
    def _compute_totals(self):
        for rec in self:
            net = sum(rec.line_ids.mapped('factory_net_subtotal'))
            retail = sum(rec.line_ids.mapped('end_customer_subtotal'))
            rec.factory_net_total = round(net, 2)
            rec.end_customer_total = round(retail, 2)
            rec.dealer_margin_amount = round(retail - net, 2)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('Nuevo')) == _('Nuevo'):
                vals['name'] = self.env['ir.sequence'].next_by_code('innova.dealer.quote') or _('B2B-0001')
        return super().create(vals_list)

    def _compute_access_url(self):
        super()._compute_access_url()
        for rec in self:
            rec.access_url = f'/my/carpentry-configurator/{rec.id}'

    def action_mark_quoted(self):
        self.write({'state': 'quoted'})

    def _resolve_scheme_product_variant(self, scheme):
        for fname in ('product_id', 'product_variant_id', 'product_tmpl_id', 'product_template_id'):
            if fname in scheme._fields and scheme[fname]:
                val = scheme[fname]
                return val.product_variant_id if val._name == 'product.template' else val
        if hasattr(scheme, 'action_generate_quotation'):
            try:
                scheme.action_generate_quotation()
                for fname in ('product_id', 'product_variant_id', 'product_tmpl_id', 'product_template_id'):
                    if fname in scheme._fields and scheme[fname]:
                        val = scheme[fname]
                        return val.product_variant_id if val._name == 'product.template' else val
            except Exception:
                pass
        return self.env['product.product'].create({
            'name': scheme.name or 'Abertura Paramétrica 540 Innova',
            'type': 'product',
            'sale_ok': True,
            'list_price': max(100.0, float(getattr(scheme, 'suggested_price', 1250.0) or 1250.0)),
        })

    def action_submit_to_factory_order(self):
        """Convert the B2B dealer project into an official factory sale.order at wholesale net prices."""
        self.ensure_one()
        if not self.line_ids:
            raise UserError(_('Agregue al menos una abertura configurada antes de enviar el pedido a fábrica.'))
        if self.sale_order_id:
            return self.sale_order_id

        SaleOrder = self.env['sale.order'].sudo()
        partner = self.dealer_partner_id.commercial_partner_id

        order_lines = []
        for idx, line in enumerate(self.line_ids, start=1):
            scheme = line.scheme_design_id
            if not scheme:
                continue
            prod = self._resolve_scheme_product_variant(scheme)
            desc = (
                f"[{line.item_code or f'POS-{idx:02d}'}] {scheme.name} | "
                f"Serie: {scheme.serie_id.name if scheme.serie_id else '-'} | "
                f"Medidas: {scheme.width_std:.0f} x {scheme.height_std:.0f} mm | "
                f"Obra: {self.project_reference or self.end_customer_name}"
            )
            order_lines.append((0, 0, {
                'product_id': prod.id,
                'name': desc,
                'product_uom_qty': max(1.0, float(line.quantity or 1.0)),
                'price_unit': line.factory_net_unit_price,
            }))

        so = SaleOrder.create({
            'partner_id': partner.id,
            'client_order_ref': f"{self.name} — {self.end_customer_name}",
            'origin': self.name,
            'order_line': order_lines,
        })
        self.write({
            'state': 'ordered',
            'sale_order_id': so.id,
        })
        self.message_post(
            body=_('Pedido enviado a fábrica exitosamente. Orden de Venta generada: <b>%s</b> (Total Neto: %s).')
            % (so.name, self.factory_net_total)
        )
        return so

    def action_open_factory_sale_order(self):
        self.ensure_one()
        if not self.sale_order_id:
            raise UserError(_('Este presupuesto B2B aún no ha sido convertido en Pedido de Fábrica.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Pedido de Fábrica — %s') % self.sale_order_id.name,
            'res_model': 'sale.order',
            'res_id': self.sale_order_id.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'current',
        }


class InnovaDealerQuoteLine(models.Model):
    _name = 'innova.dealer.quote.line'
    _description = 'Línea de Abertura en Presupuesto B2B'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Ítem', default=10)
    dealer_quote_id = fields.Many2one(
        'innova.dealer.quote',
        string='Presupuesto B2B',
        required=True,
        ondelete='cascade',
    )
    item_code = fields.Char(string='Ubicación / Código Vano', default='V-01')
    scheme_design_id = fields.Many2one(
        'product.scheme.design',
        string='Diseño Técnico Paramétrico',
        ondelete='set null',
    )
    quantity = fields.Integer(string='Cantidad', default=1)
    currency_id = fields.Many2one(related='dealer_quote_id.currency_id')

    # Pricing breakdown (Base -> Factory Wholesale Net -> End Customer Retail)
    base_unit_price = fields.Monetary(
        string='Precio Base Lista',
        compute='_compute_line_prices',
        store=True,
        currency_field='currency_id',
    )
    factory_net_unit_price = fields.Monetary(
        string='Costo Unit. Neto Fábrica',
        compute='_compute_line_prices',
        store=True,
        currency_field='currency_id',
    )
    factory_net_subtotal = fields.Monetary(
        string='Subtotal Neto Fábrica',
        compute='_compute_line_prices',
        store=True,
        currency_field='currency_id',
    )
    end_customer_unit_price = fields.Monetary(
        string='Precio Unit. Cliente Final',
        compute='_compute_line_prices',
        store=True,
        currency_field='currency_id',
    )
    end_customer_subtotal = fields.Monetary(
        string='Subtotal Cliente Final',
        compute='_compute_line_prices',
        store=True,
        currency_field='currency_id',
    )

    @api.depends(
        'scheme_design_id', 'scheme_design_id.suggested_price',
        'quantity',
        'dealer_quote_id.dealer_discount_percent',
        'dealer_quote_id.dealer_retail_markup_percent',
    )
    def _compute_line_prices(self):
        for line in self:
            qty = max(1, int(line.quantity or 1))
            base = float(line.scheme_design_id.suggested_price if line.scheme_design_id else 0.0)
            disc = float(line.dealer_quote_id.dealer_discount_percent or 0.0)
            markup_pct = float(line.dealer_quote_id.dealer_retail_markup_percent or 0.0)

            net_unit = round(base * max(0.0, (1.0 - disc / 100.0)), 2)
            retail_unit = round(net_unit * (1.0 + markup_pct / 100.0), 2)

            line.base_unit_price = round(base, 2)
            line.factory_net_unit_price = net_unit
            line.factory_net_subtotal = round(net_unit * qty, 2)
            line.end_customer_unit_price = retail_unit
            line.end_customer_subtotal = round(retail_unit * qty, 2)
