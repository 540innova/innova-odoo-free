# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class InnovaSubassemblyWizard(models.TransientModel):
    _name = 'innova.subassembly.wizard'
    _description = 'Asistente de Sub-Ensambles Multinivel MRP desde Diseñador'

    scheme_design_id = fields.Many2one(
        'product.scheme.design',
        string='Diseño Padre',
        required=True,
    )
    subassembly_name = fields.Char(
        string='Nombre del Sub-Ensamble Fabricable',
        required=True,
    )
    subassembly_code = fields.Char(
        string='Código Interno / SKU',
        required=True,
    )
    line_ids = fields.Many2many(
        'product.scheme.line',
        string='Componentes a Agrupar en Sub-Ensamble',
        domain="[('scheme_id', '=', scheme_design_id), ('is_subassembly_bom', '=', False)]",
    )
    replace_in_parent_recipe = fields.Boolean(
        string='Consolidar en Receta Padre (Reemplazar Líneas Sueltas)',
        default=True,
    )

    def action_create_multilevel_subassembly(self):
        self.ensure_one()
        if not self.line_ids:
            raise UserError(_('Seleccione al menos una línea de componente para crear el sub-ensamble MRP.'))

        ProductTmpl = self.env['product.template'].sudo()
        MrpBom = self.env['mrp.bom'].sudo()

        total_cost = sum(float(l.subtotal_cost or 0.0) for l in self.line_ids)
        total_weight = sum(float(l.product_id.weight or 0.0) * max(1.0, float(l.multiplier or 1.0)) for l in self.line_ids)

        sub_tmpl = ProductTmpl.create({
            'name': self.subassembly_name,
            'default_code': self.subassembly_code,
            'type': 'product',
            'standard_price': round(total_cost, 2),
            'list_price': round(total_cost * 1.25, 2),
            'weight': round(total_weight, 3),
            'sale_ok': False,
            'purchase_ok': False,
        })

        # Assign Manufacture route if present
        mfg_route = self.env.ref('mrp.route_warehouse0_manufacture', raise_if_not_found=False)
        if mfg_route:
            sub_tmpl.write({'route_ids': [(4, mfg_route.id)]})

        bom_lines = []
        for sl in self.line_ids:
            qty = max(0.001, float(sl.multiplier or sl.multiplier or 1.0))
            bom_lines.append((0, 0, {
                'product_id': sl.product_id.id,
                'product_qty': qty,
                'product_uom_id': sl.product_id.uom_id.id,
            }))

        bom = MrpBom.create({
            'product_tmpl_id': sub_tmpl.id,
            'product_qty': 1.0,
            'product_uom_id': sub_tmpl.uom_id.id,
            'type': 'normal',
            'code': self.subassembly_code,
            'bom_line_ids': bom_lines,
        })

        if self.replace_in_parent_recipe:
            design = self.scheme_design_id
            self.line_ids.unlink()
            design.write({
                'line_ids': [(0, 0, {
                    'product_id': sub_tmpl.product_variant_id.id,
                    'component_type': 'accesorio',
                    'formula': '1',
                    'multiplier': 1,
                    'is_subassembly_bom': True,
                    'subassembly_bom_id': bom.id,
                })],
            })
            design.action_recalculate()

        return {
            'type': 'ir.actions.act_window',
            'name': _('Lista de Materiales Sub-Ensamble — %s') % sub_tmpl.name,
            'res_model': 'mrp.bom',
            'res_id': bom.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'current',
        }
