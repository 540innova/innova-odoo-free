# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import math
from datetime import timedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class InnovaPurchaseConsolidationLine(models.TransientModel):
    _name = 'innova.purchase.consolidation.line'
    _description = 'Línea de Compra Consolidada por Proveedor y Embalaje'

    wizard_id = fields.Many2one('innova.purchase.consolidation.wizard', required=True, ondelete='cascade')
    partner_id = fields.Many2one('res.partner', string='Proveedor', required=True)
    product_id = fields.Many2one('product.product', string='Insumo / Perfil / Vidrio', required=True)
    color_id = fields.Many2one('innova.color', string='Color / Acabado')
    component_type = fields.Char(string='Tipo')

    net_qty = fields.Float(string='Demanda Neta (m / m² / Ud)', digits=(12, 3))
    stock_available = fields.Float(string='Stock Disponible', digits=(12, 3))
    missing_net_qty = fields.Float(string='Faltante Neto', digits=(12, 3))

    purchase_uom_id = fields.Many2one('uom.uom', string='Unidad Embalaje Compra')
    pack_factor = fields.Float(string='Cant. por Embalaje', digits=(10, 2), default=1.0)
    order_pack_qty = fields.Float(string='Cantidad a Comprar (Embalajes)', digits=(10, 2))
    total_profile_kg = fields.Float(string='Peso Perfiles (kg)', digits=(10, 2))
    unit_pack_price = fields.Float(string='Costo Unit. Embalaje', digits=(12, 2))
    subtotal_price = fields.Float(string='Subtotal Compra', compute='_compute_subtotal', digits=(12, 2))
    is_price_outdated = fields.Boolean(string='Precio Desactualizado')

    @api.depends('order_pack_qty', 'unit_pack_price')
    def _compute_subtotal(self):
        for rec in self:
            rec.subtotal_price = round(float(rec.order_pack_qty or 0.0) * float(rec.unit_pack_price or 0.0), 2)


class InnovaPurchaseConsolidationWizard(models.TransientModel):
    _name = 'innova.purchase.consolidation.wizard'
    _description = 'Asistente de Consolidación de Compras por Proveedor y Embalaje (OP 2.1)'

    sale_order_id = fields.Many2one('sale.order', string='Pedido / Obra')
    production_ids = fields.Many2many('mrp.production', string='Órdenes de Fabricación')
    price_outdated_days = fields.Integer(string='Alerta Vigencia Precios (Días)', default=30, required=True)
    deduct_available_stock = fields.Boolean(string='Descontar Stock Disponible en Almacén', default=True)

    line_ids = fields.One2many('innova.purchase.consolidation.line', 'wizard_id', string='Insumos Agrupados por Proveedor')

    total_profile_weight_kg = fields.Float(string='Total Kilogramos Perfiles Pedidos (kg)', compute='_compute_totals', digits=(10, 2))
    total_purchase_amount = fields.Float(string='Total Estimado Órdenes de Compra', compute='_compute_totals', digits=(12, 2))
    outdated_price_count = fields.Integer(string='Ítems con Precio Desactualizado', compute='_compute_totals')

    @api.depends('line_ids', 'line_ids.total_profile_kg', 'line_ids.subtotal_price', 'line_ids.is_price_outdated')
    def _compute_totals(self):
        for rec in self:
            rec.total_profile_weight_kg = round(sum(rec.line_ids.mapped('total_profile_kg')), 2)
            rec.total_purchase_amount = round(sum(rec.line_ids.mapped('subtotal_price')), 2)
            rec.outdated_price_count = len(rec.line_ids.filtered(lambda l: l.is_price_outdated))

    def _get_fallback_supplier(self):
        Partner = self.env['res.partner'].sudo()
        sup = Partner.search([('supplier_rank', '>', 0)], limit=1)
        if not sup:
            sup = Partner.create({
                'name': 'Proveedor General Aluminio / Vidrio (540 Innova)',
                'supplier_rank': 1,
            })
        return sup

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if 'line_ids' in fields_list and not res.get('line_ids'):
            dummy = self.new(res)
            res['line_ids'] = dummy._build_consolidated_lines_commands()
        return res

    def _build_consolidated_lines_commands(self):
        self.ensure_one()
        fallback_sup = self._get_fallback_supplier()
        cutoff_dt = fields.Datetime.now() - timedelta(days=max(1, int(self.price_outdated_days or 30)))

        # Aggregate demand by (supplier, product, color)
        agg = {}
        schemes_list = []
        if self.sale_order_id:
            for sl in self.sale_order_id.order_line.filtered(lambda l: l.innova_scheme_id):
                eff_c = sl._get_innova_effective_color() if hasattr(sl, '_get_innova_effective_color') else sl.innova_color_id
                schemes_list.append((sl.innova_scheme_id, max(1.0, float(sl.product_uom_qty or 1.0)), eff_c))
        elif self.production_ids:
            for mo in self.production_ids:
                sc = getattr(mo, 'innova_scheme_id', False)
                if sc:
                    eff_c = getattr(mo, 'innova_color_id', False) or sc.innova_color_id
                    schemes_list.append((sc, max(1.0, float(mo.product_qty or 1.0)), eff_c))

        for sc, qty_w, col_rec in schemes_list:
            sc_qty = sc.quotation_qty if sc.quotation_qty > 0 else 1
            ratio = qty_w / sc_qty
            for ln in sc.line_ids:
                prod = ln.product_id
                if not prod:
                    continue
                sellers = prod.seller_ids.filtered(lambda s: not s.company_id or s.company_id == self.env.company)
                sup = sellers[0].partner_id if sellers else fallback_sup
                c_id = col_rec.id if (col_rec and ln.component_type == 'perfil') else False
                key = (sup.id, prod.id, c_id)
                if key not in agg:
                    agg[key] = {
                        'sup': sup,
                        'prod': prod,
                        'color_id': c_id,
                        'ctype': ln.component_type,
                        'net_qty': 0.0,
                        'seller_price': sellers[0].price if sellers else 0.0,
                    }
                agg[key]['net_qty'] += float(ln.calculated_value or 0.0) * ratio

        cmds = [(5, 0, 0)]
        for (_sid, _pid, cid), item in agg.items():
            prod = item['prod']
            net_q = round(item['net_qty'], 3)
            if net_q <= 0.0:
                continue

            avail = float(prod.qty_available or 0.0) if self.deduct_available_stock else 0.0
            miss = max(0.0, round(net_q - avail, 3))

            # Determine packaging unit conversion (e.g., Barra 6m -> factor 6.0, Rollo 100m -> factor 100.0)
            uom_po = prod.uom_po_id or prod.uom_id
            uom_base = prod.uom_id
            factor = 1.0
            if uom_po and uom_base and uom_po != uom_base and uom_po.category_id == uom_base.category_id:
                try:
                    factor = uom_po._compute_quantity(1.0, uom_base, round=False) or 1.0
                except Exception:
                    factor = 1.0
            if factor <= 1.0 and 'barra' in (uom_po.name or '').lower():
                factor = 6.0

            packs_needed = float(math.ceil(miss / factor)) if miss > 0.0 else 0.0
            base_cost = float(item['seller_price'] or prod.standard_price or 0.0)
            unit_pack_cost = round(base_cost * factor, 2)

            # Profile weight in kg: total meters ordered * linear weight (kg/m)
            prof_kg = 0.0
            if item['ctype'] == 'perfil':
                lin_w = float(prod.weight or 0.0)
                prof_kg = round((packs_needed * factor) * lin_w, 2)

            is_old = bool(prod.write_date and prod.write_date < cutoff_dt)

            cmds.append((0, 0, {
                'partner_id': item['sup'].id,
                'product_id': prod.id,
                'color_id': cid,
                'component_type': item['ctype'],
                'net_qty': net_q,
                'stock_available': avail,
                'missing_net_qty': miss,
                'purchase_uom_id': uom_po.id if uom_po else False,
                'pack_factor': factor,
                'order_pack_qty': packs_needed,
                'total_profile_kg': prof_kg,
                'unit_pack_price': unit_pack_cost,
                'is_price_outdated': is_old,
            }))
        return cmds

    def action_recompute_consolidation(self):
        for rec in self:
            rec.line_ids = rec._build_consolidated_lines_commands()
        return True

    def action_create_purchase_orders(self):
        self.ensure_one()
        valid_lines = self.line_ids.filtered(lambda l: l.order_pack_qty > 0.0)
        if not valid_lines:
            raise UserError(_('No existen cantidades faltantes mayores a cero para generar Órdenes de Compra.'))

        PO = self.env['purchase.order']
        by_vendor = {}
        for ln in valid_lines:
            by_vendor.setdefault(ln.partner_id, []).append(ln)

        origin_ref = self.sale_order_id.name if self.sale_order_id else (
            ','.join(self.production_ids.mapped('name')) if self.production_ids else '540 Innova'
        )
        created_pos = PO
        for vendor, v_lines in by_vendor.items():
            po_lines = []
            for ln in v_lines:
                desc = ln.product_id.display_name
                if ln.color_id:
                    desc = f"{desc} [Color: {ln.color_id.name}]"
                if ln.total_profile_kg > 0:
                    desc = f"{desc} ({ln.total_profile_kg:.2f} kg)"
                po_lines.append((0, 0, {
                    'product_id': ln.product_id.id,
                    'name': desc,
                    'product_qty': ln.order_pack_qty,
                    'product_uom': ln.purchase_uom_id.id if ln.purchase_uom_id else ln.product_id.uom_po_id.id,
                    'price_unit': ln.unit_pack_price,
                    'date_planned': fields.Datetime.now(),
                }))
            created_pos |= PO.create({
                'partner_id': vendor.id,
                'origin': origin_ref,
                'order_line': po_lines,
            })

        action = self.env.ref('purchase.purchase_rfq').read()[0]
        action['domain'] = [('id', 'in', created_pos.ids)]
        if len(created_pos) == 1:
            action['views'] = [(False, 'form')]
            action['res_id'] = created_pos.id
        return action
