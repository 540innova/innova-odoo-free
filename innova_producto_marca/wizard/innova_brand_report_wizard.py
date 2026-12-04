# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)

from odoo import models, fields


class InnovaBrandReportWizard(models.TransientModel):
    _name = 'innova.brand.report.wizard'
    _description = 'Reporte de ventas por marca'

    date_from = fields.Date(
        string='Desde', required=True,
        default=fields.Date.context_today)
    date_to = fields.Date(
        string='Hasta', required=True,
        default=fields.Date.context_today)
    brand_ids = fields.Many2many(
        'innova.product.brand', string='Marcas (vacío = todas)')

    def get_rows(self):
        self.ensure_one()
        domain = [
            ('move_id.state', '=', 'posted'),
            ('move_id.move_type', 'in', ('out_invoice', 'out_refund')),
            ('move_id.date', '>=', self.date_from),
            ('move_id.date', '<=', self.date_to),
            ('innova_brand_id', '!=', False),
        ]
        if self.brand_ids:
            domain.append(('innova_brand_id', 'in', self.brand_ids.ids))
        lines = self.env['account.move.line'].search(domain)
        agg = {}
        for line in lines:
            brand = line.innova_brand_id
            d = agg.setdefault(brand.id, {
                'brand': brand, 'qty': 0.0, 'untaxed': 0.0,
                'total': 0.0, 'cost': 0.0})
            sign = -1.0 if line.move_id.move_type == 'out_refund' else 1.0
            d['qty'] += sign * line.quantity
            d['untaxed'] += sign * line.price_subtotal
            d['total'] += sign * line.price_total
            d['cost'] += sign * line.quantity * (line.product_id.standard_price or 0.0)
        for d in agg.values():
            d['margin'] = d['untaxed'] - d['cost']
        return sorted(agg.values(), key=lambda x: -x['untaxed'])

    def get_totals(self):
        rows = self.get_rows()
        return {
            'qty': sum(r['qty'] for r in rows),
            'untaxed': sum(r['untaxed'] for r in rows),
            'total': sum(r['total'] for r in rows),
            'cost': sum(r['cost'] for r in rows),
            'margin': sum(r['margin'] for r in rows),
        }

    def action_print(self):
        self.ensure_one()
        return self.env.ref(
            'innova_producto_marca.action_report_sales_by_brand'
        ).report_action(self)
