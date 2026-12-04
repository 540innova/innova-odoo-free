# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, models


class ProductSchemeLinePieceSafeguard(models.Model):
    _inherit = 'product.scheme.line'

    @api.model_create_multi
    def create(self, vals_list):
        Piece = self.env['innova.piece'].sudo()
        Product = self.env['product.product'].sudo()
        default_labels = {
            'perfil': 'Perfil Extruido',
            'vidrio': 'Paño de Vidrio',
            'herraje': 'Herraje / Accesorio',
            'otro': 'Insumo / Sellado',
        }
        for vals in vals_list:
            if not vals.get('piece_id'):
                label = (vals.get('component_name') or '').strip()
                if not label and vals.get('product_id'):
                    prod = Product.browse(vals['product_id'])
                    if prod.exists():
                        label = (prod.name or '').strip()
                if not label:
                    label = default_labels.get(vals.get('component_type'), 'Componente General')

                piece = Piece.search([('name', '=ilike', label)], limit=1)
                if not piece:
                    piece = Piece.create({'name': label[:120]})
                vals['piece_id'] = piece.id
        return super().create(vals_list)
