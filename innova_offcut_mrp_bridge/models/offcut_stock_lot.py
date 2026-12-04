# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models


class StockLotInnovaOffcut(models.Model):
    _inherit = 'stock.lot'

    innova_offcut_id = fields.Many2one(
        'innova.offcut',
        string='Retazo Físico (540 Innova)',
        ondelete='set null',
        index=True,
    )
    innova_offcut_length_mm = fields.Float(
        string='Longitud Retazo (mm)',
        digits=(10, 1),
    )
    innova_color_id = fields.Many2one(
        'innova.color',
        string='Color / Acabado',
        index=True,
    )


class InnovaOffcutMrpBridge(models.Model):
    _inherit = 'innova.offcut'

    lot_id = fields.Many2one(
        'stock.lot',
        string='Lote de Trazabilidad (stock.lot)',
        readonly=True,
        copy=False,
    )
    origin_production_id = fields.Many2one(
        'mrp.production',
        string='Orden de Producción Origen',
        readonly=True,
        copy=False,
        index=True,
    )
    reserved_sale_order_id = fields.Many2one(
        'sale.order',
        string='Pedido Reservado',
        copy=False,
        index=True,
    )
    reserved_production_id = fields.Many2one(
        'mrp.production',
        string='OP Reservada',
        copy=False,
        index=True,
    )

    @api.model
    def _get_or_create_offcut_location(self, company=None):
        """Idempotently locate or create internal child location `WH/Stock/Retazos`."""
        company = company or self.env.company
        Location = self.env['stock.location'].sudo()
        Warehouse = self.env['stock.warehouse'].sudo()

        wh = Warehouse.search([('company_id', '=', company.id)], limit=1)
        parent_loc = wh.lot_stock_id if (wh and wh.lot_stock_id) else Location.search([
            ('usage', '=', 'internal'),
            ('company_id', 'in', [company.id, False]),
        ], limit=1)

        domain = [
            ('name', '=', 'Retazos'),
            ('usage', '=', 'internal'),
            ('company_id', 'in', [company.id, False]),
        ]
        if parent_loc:
            domain.append(('location_id', '=', parent_loc.id))
        offcut_loc = Location.search(domain, limit=1)
        if not offcut_loc:
            offcut_loc = Location.create({
                'name': 'Retazos',
                'usage': 'internal',
                'location_id': parent_loc.id if parent_loc else False,
                'company_id': company.id,
            })
        return offcut_loc

    def _compute_stock_uom_qty_for_length(self, product, length_mm, bar_len_mm=6000.0):
        """Convert offcut length in mm to product's base stock UoM (meters or fraction of bar/unit)."""
        len_mm = max(0.0, float(length_mm or 0.0))
        if not product or len_mm <= 0.0:
            return 0.0
        uom = product.uom_id
        uname = (uom.name or '').lower() if uom else ''
        cat_name = (uom.category_id.name or '').lower() if (uom and uom.category_id) else ''
        if uname in ('m', 'metro', 'metros') or 'length' in cat_name or 'longitud' in cat_name:
            return round(len_mm / 1000.0, 4)
        bar_l = float(bar_len_mm or 6000.0) if bar_len_mm and bar_len_mm > 0 else 6000.0
        return round(len_mm / bar_l, 4)

    def _sync_physical_quant_to_offcut_location(self, bar_len_mm=6000.0):
        """Create native `stock.lot` (matching RET-... code) and update `stock.quant` in `WH/Stock/Retazos` with color."""
        Lot = self.env['stock.lot'].sudo()
        Quant = self.env['stock.quant'].sudo()
        for offcut in self:
            if not offcut.product_id or (offcut.length_mm or 0.0) <= 0.0:
                continue
            comp = offcut.company_id or self.env.company
            loc = offcut.location_id if (offcut.location_id and offcut.location_id.usage == 'internal') else self._get_or_create_offcut_location(comp)
            if offcut.location_id != loc:
                offcut.location_id = loc.id

            # Ensure product tracking is enabled if lot is used, or create stock.lot safely
            lot = offcut.lot_id
            if not lot:
                lot = Lot.search([
                    ('name', '=', offcut.name),
                    ('product_id', '=', offcut.product_id.id),
                    ('company_id', '=', comp.id),
                ], limit=1)
                if not lot:
                    lot = Lot.create({
                        'name': offcut.name,
                        'product_id': offcut.product_id.id,
                        'company_id': comp.id,
                        'innova_offcut_id': offcut.id,
                        'innova_offcut_length_mm': offcut.length_mm,
                        'innova_color_id': offcut.color_id.id if offcut.color_id else False,
                    })
                offcut.lot_id = lot.id

            qty_uom = self._compute_stock_uom_qty_for_length(offcut.product_id, offcut.length_mm, bar_len_mm=bar_len_mm)
            if qty_uom > 0.0:
                Quant._update_available_quantity(offcut.product_id, loc, qty_uom, lot_id=lot)
                quants = Quant.search([
                    ('product_id', '=', offcut.product_id.id),
                    ('location_id', '=', loc.id),
                    ('lot_id', '=', lot.id),
                ])
                if quants and offcut.color_id and 'innova_color_id' in quants._fields:
                    quants.write({'innova_color_id': offcut.color_id.id})

    def _consume_physical_quant_from_offcut_location(self, bar_len_mm=6000.0):
        """Deduct physical stock from `WH/Stock/Retazos` when offcut is consumed in production."""
        Quant = self.env['stock.quant'].sudo()
        for offcut in self:
            if not offcut.product_id or not offcut.location_id:
                continue
            qty_uom = self._compute_stock_uom_qty_for_length(offcut.product_id, offcut.length_mm, bar_len_mm=bar_len_mm)
            if qty_uom > 0.0:
                Quant._update_available_quantity(
                    offcut.product_id,
                    offcut.location_id,
                    -qty_uom,
                    lot_id=offcut.lot_id if offcut.lot_id else False,
                )
