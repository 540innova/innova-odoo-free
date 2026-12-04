# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from markupsafe import Markup
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class InnovaMassPriceUpdateWizard(models.TransientModel):
    _name = 'innova.mass.price.update.wizard'
    _description = 'Wizard de Modificación Masiva de Precios por Extrusora / Proveedor / Serie'

    extruder_id = fields.Many2one('innova.extruder.brand', string='Extrusora / Marca')
    serie_id = fields.Many2one('product.serie', string='Serie de Sistema')
    supplier_id = fields.Many2one('res.partner', string='Proveedor')
    material_category = fields.Selection([
        ('all', 'Todos los Insumos 540 Innova'),
        ('profiles', 'Perfiles Extruidos (Aluminio / PVC)'),
        ('glass', 'Vidrios y Termopaneles'),
        ('hardware', 'Herrajes y Mecanismos'),
        ('accessories', 'Accesorios, Burletes y Selladores'),
    ], string='Categoría de Material', default='all', required=True)

    update_mode = fields.Selection([
        ('percent_cost', 'Ajuste Porcentual (%) sobre Costo Estándar'),
        ('percent_list_price', 'Ajuste Porcentual (%) sobre Precio de Venta'),
        ('kg_base_rate', 'Recálculo por Nuevo Precio Base por Kg (Perfiles)'),
        ('fx_multiplier', 'Multiplicador Cambiario / Inflación (Costo y Venta)'),
    ], string='Modalidad de Ajuste', default='percent_cost', required=True)

    percentage_delta = fields.Float(
        string='Variación Porcentual (%)',
        default=5.0,
        help='Ejemplo: +8.5 aumenta 8.5%; -4.0 reduce 4.0%.',
    )
    new_rate_per_kg = fields.Float(
        string='Nuevo Precio Base por Kg',
        default=38.0,
        digits=(10, 2),
    )
    fx_factor = fields.Float(
        string='Factor Multiplicador',
        default=1.05,
        digits=(10, 4),
    )

    preview_count = fields.Integer(
        string='Productos Seleccionados',
        compute='_compute_preview_data',
    )
    preview_html = fields.Html(
        string='Vista Previa de Impacto',
        compute='_compute_preview_data',
        sanitize=False,
    )

    def _get_target_products(self):
        self.ensure_one()
        ProductTmpl = self.env['product.template'].sudo()
        domain = [('active', '=', True)]

        if self.extruder_id and 'extruder_id' in ProductTmpl._fields:
            domain.append(('extruder_id', '=', self.extruder_id.id))
        if self.serie_id and 'serie_id' in ProductTmpl._fields:
            domain.append(('serie_id', '=', self.serie_id.id))
        if self.supplier_id:
            domain.append(('seller_ids.partner_id', '=', self.supplier_id.id))

        if self.material_category == 'profiles':
            domain.extend(['|', ('weight', '>', 0.0), ('default_code', '!=', False)])
        elif self.material_category == 'glass':
            domain.extend(['|', ('name', 'ilike', 'Vidrio'), ('name', 'ilike', 'DVH')])
        elif self.material_category == 'hardware':
            domain.extend(['|', '|', ('name', 'ilike', 'Cerradura'), ('name', 'ilike', 'Bisagra'), ('name', 'ilike', 'Rodamiento')])
        elif self.material_category == 'accessories':
            domain.extend(['|', '|', ('name', 'ilike', 'Burlete'), ('name', 'ilike', 'Felpa'), ('name', 'ilike', 'Escuadra')])

        # Scope to fenestration items if no specific filter was set
        if len(domain) == 1:
            domain.extend(['|', '|', ('default_code', '=like', '540-%'), ('weight', '>', 0.0), ('sale_ok', '=', True)])

        return ProductTmpl.search(domain, limit=500)

    def _compute_new_prices_for_product(self, tmpl):
        old_cost = float(tmpl.standard_price or 0.0)
        old_list = float(tmpl.list_price or 0.0)
        margin_ratio = (old_list / old_cost) if old_cost > 0.0 else 1.35

        if self.update_mode == 'percent_cost':
            factor = 1.0 + (float(self.percentage_delta or 0.0) / 100.0)
            new_cost = round(old_cost * factor, 2)
            new_list = round(old_list * factor, 2)
        elif self.update_mode == 'percent_list_price':
            factor = 1.0 + (float(self.percentage_delta or 0.0) / 100.0)
            new_cost = old_cost
            new_list = round(old_list * factor, 2)
        elif self.update_mode == 'kg_base_rate':
            kg_m = float(tmpl.weight or 0.0)
            rate = float(self.new_rate_per_kg or 0.0)
            if kg_m > 0.0:
                uom_name = (tmpl.uom_id.name or '').lower()
                bar_mult = 6.0 if ('unidad' in uom_name or 'unit' in uom_name or 'barra' in uom_name) else 1.0
                new_cost = round(kg_m * rate * bar_mult, 2)
                new_list = round(new_cost * margin_ratio, 2)
            else:
                new_cost, new_list = old_cost, old_list
        else:  # fx_multiplier
            fx = float(self.fx_factor or 1.0)
            new_cost = round(old_cost * fx, 2)
            new_list = round(old_list * fx, 2)

        return old_cost, new_cost, old_list, new_list

    @api.depends(
        'extruder_id', 'serie_id', 'supplier_id', 'material_category',
        'update_mode', 'percentage_delta', 'new_rate_per_kg', 'fx_factor',
    )
    def _compute_preview_data(self):
        for wiz in self:
            prods = wiz._get_target_products()
            wiz.preview_count = len(prods)
            rows = []
            for p in prods[:12]:
                oc, nc, ol, nl = wiz._compute_new_prices_for_product(p)
                rows.append(
                    f"<tr><td>{p.default_code or ''}</td><td>{p.name}</td>"
                    f"<td class='text-end'>{oc:.2f} → <b>{nc:.2f}</b></td>"
                    f"<td class='text-end'>{ol:.2f} → <b>{nl:.2f}</b></td></tr>"
                )
            if rows:
                html = (
                    "<table class='table table-sm table-bordered small mb-0'>"
                    "<thead><tr><th>Código</th><th>Producto</th><th class='text-end'>Costo</th><th class='text-end'>Venta</th></tr></thead>"
                    f"<tbody>{''.join(rows)}</tbody></table>"
                )
            else:
                html = "<div class='text-muted small'>Ningún producto coincide con los filtros actuales.</div>"
            wiz.preview_html = Markup(html)

    def action_apply_mass_price_update(self):
        self.ensure_one()
        prods = self._get_target_products()
        if not prods:
            raise UserError(_('No se encontraron productos para actualizar con los filtros seleccionados.'))

        updated = 0
        for p in prods:
            oc, nc, ol, nl = self._compute_new_prices_for_product(p)
            if nc != oc or nl != ol:
                p.write({
                    'standard_price': nc,
                    'list_price': nl,
                })
                updated += 1

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Actualización Masiva Completada'),
                'message': _('Se actualizaron %s producto(s) correctamente.') % updated,
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }
