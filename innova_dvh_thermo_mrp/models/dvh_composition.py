# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models


class InnovaDvhComposition(models.Model):
    _name = 'innova.dvh.composition'
    _description = 'Composición Estándar Termopanel DVH (3 Capas)'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Secuencia', default=10)
    name = fields.Char(string='Nombre Composición DVH', required=True)
    code = fields.Char(string='Código Técnico', required=True, index=True)
    active = fields.Boolean(default=True)

    outer_glass_id = fields.Many2one(
        'product.product',
        string='Cristal Exterior (Capa 1)',
        required=True,
    )
    outer_thickness_mm = fields.Float(
        string='Espesor Exterior (mm)',
        default=6.0,
        required=True,
        digits=(6, 1),
    )

    spacer_product_id = fields.Many2one(
        'product.product',
        string='Separador Aluminio + Desecante + Sellado (Capa 2)',
        required=True,
    )
    air_gap_mm = fields.Float(
        string='Cámara de Aire (mm)',
        default=12.0,
        required=True,
        digits=(6, 1),
    )

    inner_glass_id = fields.Many2one(
        'product.product',
        string='Cristal Interior (Capa 3)',
        required=True,
    )
    inner_thickness_mm = fields.Float(
        string='Espesor Interior (mm)',
        default=6.0,
        required=True,
        digits=(6, 1),
    )

    total_thickness_mm = fields.Float(
        string='Espesor Total Paquete DVH (mm)',
        compute='_compute_dvh_metrics',
        store=True,
        digits=(6, 1),
    )
    weight_kg_m2 = fields.Float(
        string='Peso Total DVH (kg/m²)',
        compute='_compute_dvh_metrics',
        store=True,
        digits=(8, 2),
    )
    short_label = fields.Char(
        string='Etiqueta Corta Plano',
        compute='_compute_dvh_metrics',
        store=True,
    )

    @api.depends('outer_thickness_mm', 'air_gap_mm', 'inner_thickness_mm')
    def _compute_dvh_metrics(self):
        for rec in self:
            t_out = float(rec.outer_thickness_mm or 0.0)
            t_gap = float(rec.air_gap_mm or 0.0)
            t_in = float(rec.inner_thickness_mm or 0.0)
            rec.total_thickness_mm = round(t_out + t_gap + t_in, 1)
            rec.weight_kg_m2 = round((t_out + t_in) * 2.5, 2)
            rec.short_label = f"DVH {int(round(t_out))}+{int(round(t_gap))}+{int(round(t_in))}"

    @api.model
    def _ensure_default_dvh_compositions(self):
        """Idempotently seed 4 standard DVH compositions and base products if missing."""
        Product = self.env['product.product'].sudo()
        uom_m2 = self.env['uom.uom'].sudo().search([('name', 'in', ('m²', 'm2'))], limit=1)
        uom_m = self.env['uom.uom'].sudo().search([('name', '=', 'm')], limit=1)

        def _get_or_create_prod(code, name, cost, price, uom_rec):
            p = Product.search([('default_code', '=', code)], limit=1)
            if not p:
                vals = {
                    'name': name,
                    'default_code': code,
                    'standard_price': cost,
                    'list_price': price,
                    **({'type': 'consu', 'is_storable': True} if 'is_storable' in Product._fields else {'detailed_type': 'product'}),
                }
                if uom_rec:
                    vals['uom_id'] = uom_rec.id
                    vals['uom_po_id'] = uom_rec.id
                p = Product.create(vals)
            return p

        g_4mm = _get_or_create_prod('VID-DVH-4MM', 'Vidrio Incoloro Float 4 mm (m²)', 42.0, 65.0, uom_m2)
        g_temp6 = _get_or_create_prod('VID-DVH-TMP6', 'Vidrio Templado Incoloro 6 mm (m²)', 85.0, 125.0, uom_m2)
        g_lam33 = _get_or_create_prod('VID-DVH-LAM33', 'Vidrio Laminado Seguridad 3+3 mm (m²)', 92.0, 138.0, uom_m2)
        g_solar6 = _get_or_create_prod('VID-DVH-SOL6', 'Vidrio Control Solar Reflectivo 6 mm (m²)', 110.0, 165.0, uom_m2)
        g_lowe6 = _get_or_create_prod('VID-DVH-LOWE6', 'Vidrio Bajo Emisivo Low-E 6 mm (m²)', 115.0, 172.0, uom_m2)

        sp_9 = _get_or_create_prod('DVH-SEP-09', 'Separador Aluminio 9 mm + Desecante + Butilo/Polisulfuro (m)', 11.5, 18.0, uom_m)
        sp_12 = _get_or_create_prod('DVH-SEP-12', 'Separador Aluminio 12 mm + Desecante + Butilo/Polisulfuro (m)', 13.0, 21.0, uom_m)
        sp_16 = _get_or_create_prod('DVH-SEP-16', 'Separador Aluminio 16 mm + Desecante + Butilo/Polisulfuro (m)', 15.0, 24.0, uom_m)

        seed_rows = [
            (10, 'DVH 6+12+6 (Templado 6mm + Cámara 12mm + Laminado 3+3)', 'DVH-6-12-33', g_temp6, 6.0, sp_12, 12.0, g_lam33, 6.0),
            (20, 'DVH 4+9+4 (Estándar Residencial 4mm + Cámara 9mm + 4mm)', 'DVH-4-9-4', g_4mm, 4.0, sp_9, 9.0, g_4mm, 4.0),
            (30, 'DVH 6+12+6 (Templado 6mm + Cámara 12mm + Templado 6mm)', 'DVH-6-12-6', g_temp6, 6.0, sp_12, 12.0, g_temp6, 6.0),
            (40, 'DVH Acústico/Térmico 6+16+6 (Control Solar + Cámara 16mm + Low-E)', 'DVH-SOL6-16-LE6', g_solar6, 6.0, sp_16, 16.0, g_lowe6, 6.0),
        ]
        for seq, name, code, p_out, t_out, p_sp, t_gap, p_in, t_in in seed_rows:
            if not self.search([('code', '=', code)], limit=1):
                self.create({
                    'sequence': seq,
                    'name': name,
                    'code': code,
                    'outer_glass_id': p_out.id,
                    'outer_thickness_mm': t_out,
                    'spacer_product_id': p_sp.id,
                    'air_gap_mm': t_gap,
                    'inner_glass_id': p_in.id,
                    'inner_thickness_mm': t_in,
                })
        return True
