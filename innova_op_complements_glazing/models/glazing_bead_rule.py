# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models


class InnovaGlazingBeadRule(models.Model):
    _name = 'innova.glazing.bead.rule'
    _description = 'Regla Automática de Contravidrio (Junquillo) y Burlete U/Cuña'
    _order = 'sequence asc, min_glass_mm asc, id asc'

    sequence = fields.Integer(string='Secuencia', default=10)
    name = fields.Char(string='Descripción Regla Acristalamiento', required=True)
    code = fields.Char(string='Código', required=True, index=True)
    active = fields.Boolean(default=True)

    serie_id = fields.Many2one(
        'product.serie',
        string='Serie Específica (Opcional)',
        help='Si se deja vacío, aplica como regla general para cualquier serie compatible.',
    )
    bead_edge_style = fields.Selection([
        ('recto', 'Borde Recto'),
        ('curvo', 'Borde Curvo'),
    ], string='Estilo Borde Junquillo', default='recto', required=True)

    min_glass_mm = fields.Float(string='Espesor Vidrio Mín. (mm)', default=4.0, required=True, digits=(6, 1))
    max_glass_mm = fields.Float(string='Espesor Vidrio Máx. (mm)', default=6.0, required=True, digits=(6, 1))

    gasket_type = fields.Selection([
        ('u_gasket', 'Burlete Tipo U (Sin Junquillo / Envolvente)'),
        ('wedge_gasket', 'Burlete Cuña (1–7 mm) + Contravidrio'),
    ], string='Tipo de Burlete', default='wedge_gasket', required=True)

    glazing_bead_product_id = fields.Many2one(
        'product.product',
        string='Perfil Contravidrio / Junquillo (m)',
    )
    outer_gasket_product_id = fields.Many2one(
        'product.product',
        string='Burlete Exterior (m)',
        required=True,
    )
    inner_gasket_product_id = fields.Many2one(
        'product.product',
        string='Burlete Interior U / Cuña (m)',
        required=True,
    )
    wedge_thickness_mm = fields.Float(string='Espesor Cuña Interior (mm)', default=4.0, digits=(5, 1))

    @api.model
    def _ensure_default_glazing_bead_rules(self):
        """Idempotently seed standard glazing bead & U/wedge gasket rules for 4mm to 32mm glass/DVH."""
        Product = self.env['product.product'].sudo()
        uom_m = self.env['uom.uom'].sudo().search([('name', '=', 'm')], limit=1)

        def _get_prod(code, name, cost, price):
            p = Product.search([('default_code', '=', code)], limit=1)
            if not p:
                vals = {
                    'name': name,
                    'default_code': code,
                    'standard_price': cost,
                    'list_price': price,
                    **({'type': 'consu', 'is_storable': True} if 'is_storable' in Product._fields else {'detailed_type': 'product'}),
                }
                if uom_m:
                    vals['uom_id'] = uom_m.id
                    vals['uom_po_id'] = uom_m.id
                p = Product.create(vals)
            return p

        bead_std = _get_prod('JUNQ-STD-R', 'Perfil Contravidrio / Junquillo Recto Estándar (m)', 8.5, 14.0)
        bead_dvh = _get_prod('JUNQ-DVH-R', 'Perfil Contravidrio / Junquillo Angosto DVH (m)', 7.8, 13.0)
        bead_curv = _get_prod('JUNQ-STD-C', 'Perfil Contravidrio / Junquillo Curvo (m)', 9.2, 15.5)

        gask_ext = _get_prod('BURL-EXT-03', 'Burlete Cuña Exterior EPDM 3 mm (m)', 2.2, 3.8)
        gask_u4 = _get_prod('BURL-U-04', 'Burlete Envolvente Tipo U 4–6 mm (m)', 3.1, 5.2)
        gask_w6 = _get_prod('BURL-CUN-06', 'Burlete Cuña Interior EPDM 6 mm (m)', 2.8, 4.8)
        gask_w4 = _get_prod('BURL-CUN-04', 'Burlete Cuña Interior EPDM 4 mm (m)', 2.5, 4.2)
        gask_w2 = _get_prod('BURL-CUN-02', 'Burlete Cuña Interior EPDM 2 mm (m)', 2.2, 3.8)

        rules = [
            (10, 'Vidrio Simple 4–6 mm (Borde Recto + Cuña 6 mm)', 'GLZ-4-6-R', 'recto', 4.0, 6.5, 'wedge_gasket', bead_std, gask_ext, gask_w6, 6.0),
            (20, 'Vidrio Simple 4–6 mm (Borde Curvo + Cuña 6 mm)', 'GLZ-4-6-C', 'curvo', 4.0, 6.5, 'wedge_gasket', bead_curv, gask_ext, gask_w6, 6.0),
            (30, 'Vidrio Simple 4–6 mm (Burlete Tipo U Sin Junquillo)', 'GLZ-4-6-U', 'recto', 4.0, 6.5, 'u_gasket', False, gask_ext, gask_u4, 4.0),
            (40, 'Vidrio Laminado / Templado 8–12 mm (Cuña 4 mm)', 'GLZ-8-12-R', 'recto', 6.6, 12.5, 'wedge_gasket', bead_std, gask_ext, gask_w4, 4.0),
            (50, 'Termopanel DVH 14–22 mm (Junquillo DVH + Cuña 4 mm)', 'GLZ-14-22-DVH', 'recto', 12.6, 22.5, 'wedge_gasket', bead_dvh, gask_ext, gask_w4, 4.0),
            (60, 'Termopanel DVH Pesado 23–34 mm (Junquillo DVH + Cuña 2 mm)', 'GLZ-23-34-DVH', 'recto', 22.6, 34.0, 'wedge_gasket', bead_dvh, gask_ext, gask_w2, 2.0),
        ]
        for seq, name, code, edge, gmin, gmax, gtype, p_bead, p_ext, p_in, w_th in rules:
            if not self.search([('code', '=', code)], limit=1):
                self.create({
                    'sequence': seq,
                    'name': name,
                    'code': code,
                    'bead_edge_style': edge,
                    'min_glass_mm': gmin,
                    'max_glass_mm': gmax,
                    'gasket_type': gtype,
                    'glazing_bead_product_id': p_bead.id if p_bead else False,
                    'outer_gasket_product_id': p_ext.id,
                    'inner_gasket_product_id': p_in.id,
                    'wedge_thickness_mm': w_th,
                })
        return True
