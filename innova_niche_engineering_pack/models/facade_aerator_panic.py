# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import math
from markupsafe import Markup
from odoo import api, fields, models, _


class InnovaFacadeSlabJoint(models.Model):
    _name = 'innova.facade.slab.joint'
    _description = 'Junta de Losa y Facetado de Muro Cortina'
    _order = 'sequence asc, elevation_mm asc, id asc'

    sequence = fields.Integer(string='Secuencia', default=10)
    scheme_design_id = fields.Many2one(
        'product.scheme.design',
        string='Diseño de Fachada / Muro Cortina',
        required=True,
        ondelete='cascade',
    )
    floor_level_name = fields.Char(
        string='Nivel / Entre-Losa',
        required=True,
        default='Planta Baja → Piso 1',
    )
    elevation_mm = fields.Float(string='Cota Elevación (mm)', default=3200.0)
    facet_angle_deg = fields.Float(
        string='Ángulo de Quiebre / Facetado (°)',
        default=0.0,
        help='Ángulo horizontal de facetado poligonal en la unión de módulos de muro cortina.',
    )
    slab_expansion_gap_mm = fields.Float(
        string='Junta Dilatación Losa (mm)',
        default=15.0,
    )
    anchor_bracket_product_id = fields.Many2one(
        'product.product',
        string='Anclaje / Ménsula de Losa',
    )
    firestop_seal_product_id = fields.Many2one(
        'product.product',
        string='Barrera Cortafuego / Sello Losa',
    )
    mullion_splice_product_id = fields.Many2one(
        'product.product',
        string='Manguito Dilatación Montante',
    )


class ProductSchemeLineSubassemblyExt(models.Model):
    _inherit = 'product.scheme.line'

    is_subassembly_bom = fields.Boolean(
        string='Es Sub-Ensamble MRP',
        default=False,
        help='Indica que este componente fue consolidado como un sub-ensamble fabricable con su propia Lista de Materiales (mrp.bom).',
    )
    subassembly_bom_id = fields.Many2one(
        'mrp.bom',
        string='LdM Sub-Ensamble',
        ondelete='set null',
    )
    niche_origin_tag = fields.Selection([
        ('none', 'Estándar'),
        ('facade_slab', 'Muro Cortina Facetado / Losa'),
        ('aerator', 'Aireador / Celosía Regulable'),
        ('panic', 'Barra Antipánico / Evacuación'),
        ('guillotine_balance', 'Compensador Helicoidal Guillotina'),
    ], string='Origen Nicho', default='none')

    def action_convert_to_subassembly(self):
        self.ensure_one()
        return self.scheme_id._open_subassembly_wizard_with_lines(self)


class ProductSchemeDesignNicheExt(models.Model):
    _inherit = 'product.scheme.design'

    # 1. Curtain Wall Faceted Slab Joints
    facade_slab_joint_ids = fields.One2many(
        'innova.facade.slab.joint',
        'scheme_design_id',
        string='Juntas de Losa y Facetado (Muro Cortina)',
    )
    facade_slab_count = fields.Integer(
        string='Niveles de Losa',
        compute='_compute_niche_metrics',
    )

    # 2. Adjustable Louver Aerators
    aerator_mode = fields.Selection([
        ('none', 'Sin Aireador / Celosía'),
        ('top_transom_louver', 'Aireador Superior con Celosías Regulables'),
        ('sash_integrated', 'Aireador Integrado en Hoja'),
        ('full_louver', 'Paño Completo de Celosías Regulables'),
    ], string='Modo Aireador / Celosías', default='none')
    aerator_height_mm = fields.Float(
        string='Alto Zona Aireador (mm)',
        default=350.0,
    )
    louver_blade_pitch_mm = fields.Float(
        string='Paso entre Lamas (mm)',
        default=85.0,
    )
    louver_blade_qty = fields.Integer(
        string='Cantidad de Lamas Calculada',
        compute='_compute_niche_metrics',
    )
    louver_blade_product_id = fields.Many2one(
        'product.product',
        string='Perfil Lama Orientable',
    )
    louver_operator_product_id = fields.Many2one(
        'product.product',
        string='Mecanismo Accionamiento Celosía',
    )

    # 3. Panic Exit Hardware
    panic_hardware_mode = fields.Selection([
        ('none', 'Sin Barra Antipánico'),
        ('single_rim', 'Barra Antipánico 1 Punto Sobreponer (Hoja Simple)'),
        ('double_vertical_rod', 'Barra Antipánico 2 Puntos Falleba Vertical (Puerta Doble)'),
    ], string='Herraje Antipánico / Evacuación', default='none')
    panic_bar_product_id = fields.Many2one(
        'product.product',
        string='Barra Antipánico',
    )
    panic_exterior_trim_product_id = fields.Many2one(
        'product.product',
        string='Manija Exterior con Llave Antipánico',
    )
    niche_engineering_notes_html = fields.Html(
        string='Validación Técnica de Especialidades',
        compute='_compute_niche_metrics',
        sanitize=False,
    )

    @api.depends(
        'facade_slab_joint_ids', 'aerator_mode', 'aerator_height_mm',
        'louver_blade_pitch_mm', 'height_std', 'panic_hardware_mode',
        'has_bottom_threshold',
    )
    def _compute_niche_metrics(self):
        for rec in self:
            rec.facade_slab_count = len(rec.facade_slab_joint_ids)
            pitch = max(20.0, float(rec.louver_blade_pitch_mm or 85.0))
            if rec.aerator_mode == 'full_louver':
                h_eff = float(rec.height_std or 1200.0)
            elif rec.aerator_mode in ('top_transom_louver', 'sash_integrated'):
                h_eff = float(rec.aerator_height_mm or 350.0)
            else:
                h_eff = 0.0
            rec.louver_blade_qty = int(math.ceil(h_eff / pitch)) if h_eff > 0.0 else 0

            notes = []
            if rec.facade_slab_count:
                angles = ', '.join(
                    f"{j.floor_level_name} ({j.facet_angle_deg:.1f}°)"
                    for j in rec.facade_slab_joint_ids
                )
                notes.append(f"<li><b>Muro Cortina Facetado:</b> {rec.facade_slab_count} nivel(es) de losa activos [{angles}].</li>")
            if rec.aerator_mode != 'none':
                notes.append(f"<li><b>Aireador / Celosía:</b> {rec.louver_blade_qty} lama(s) calculadas con paso {pitch:.0f} mm.</li>")
            if rec.panic_hardware_mode != 'none':
                if rec.has_bottom_threshold:
                    notes.append("<li class='text-danger'><b>ALERTA EVACUACIÓN:</b> La puerta tiene barra antipánico activa pero <i>Tiene Umbral</i> está marcado. Desmarque el umbral para cumplir normativa de evacuación sin tropiezo.</li>")
                else:
                    notes.append("<li class='text-success'><b>Evacuación Antipánico OK:</b> Paso libre sin umbral inferior verificado.</li>")

            rec.niche_engineering_notes_html = Markup(
                f"<div class='alert alert-info mb-0 py-2 small'><ul>{''.join(notes)}</ul></div>"
            ) if notes else False

    def _get_or_create_niche_product(self, code, name, ctype='consu', list_price=25.0, standard_price=15.0, weight=0.5):
        Product = self.env['product.product'].sudo()
        prod = Product.search([('default_code', '=', code)], limit=1)
        if not prod:
            prod = Product.create({
                'name': name,
                'default_code': code,
                'type': ctype,
                'list_price': list_price,
                'standard_price': standard_price,
                'weight': weight,
                'sale_ok': True,
                'purchase_ok': True,
            })
        return prod

    def _apply_niche_engineering_lines(self):
        """Inject curtain wall slab joints, adjustable louver blades/operators, and panic exit hardware into `line_ids`."""
        for rec in self:
            stale = rec.line_ids.filtered(
                lambda l: l.niche_origin_tag in ('facade_slab', 'aerator', 'panic')
            )
            if stale:
                stale.unlink()

            new_lines = []
            # 1. Curtain Wall Faceted Slab Joints
            if rec.facade_slab_joint_ids:
                mullion_cols = max(2, len([x for x in (rec.div_v_config or '').split(',') if x.strip()]) + 2)
                for joint in rec.facade_slab_joint_ids:
                    anchor_p = joint.anchor_bracket_product_id or rec._get_or_create_niche_product(
                        '540-CW-ANCHOR', 'Ménsula Anclaje Losa Muro Cortina Galvanizada', list_price=48.0, standard_price=28.0, weight=1.8
                    )
                    splice_p = joint.mullion_splice_product_id or rec._get_or_create_niche_product(
                        '540-CW-SPLICE', 'Manguito Dilatación Montante Inter-Losa', list_price=35.0, standard_price=20.0, weight=0.9
                    )
                    fire_p = joint.firestop_seal_product_id or rec._get_or_create_niche_product(
                        '540-CW-FIRESTOP', 'Barrera Cortafuego Perimetral Entre-Losa (m)', list_price=42.0, standard_price=24.0, weight=0.6
                    )
                    new_lines.extend([
                        (0, 0, {
                            'product_id': anchor_p.id,
                            'component_type': 'herraje',
                            'formula': '1',
                            'multiplier': mullion_cols,
                            'niche_origin_tag': 'facade_slab',
                        }),
                        (0, 0, {
                            'product_id': splice_p.id,
                            'component_type': 'accesorio',
                            'formula': '1',
                            'multiplier': mullion_cols,
                            'niche_origin_tag': 'facade_slab',
                        }),
                        (0, 0, {
                            'product_id': fire_p.id,
                            'component_type': 'accesorio',
                            'formula': 'W',
                            'multiplier': 1,
                            'niche_origin_tag': 'facade_slab',
                        }),
                    ])

            # 2. Adjustable Louver Aerators
            if rec.aerator_mode != 'none' and rec.louver_blade_qty > 0:
                blade_p = rec.louver_blade_product_id or rec._get_or_create_niche_product(
                    '540-LOUVER-BLADE', 'Perfil Lama Orientable Celosía Aluminio (m)', list_price=22.0, standard_price=12.5, weight=0.55
                )
                op_p = rec.louver_operator_product_id or rec._get_or_create_niche_product(
                    '540-LOUVER-OP', 'Mecanismo Accionamiento Celosía Regulable', list_price=65.0, standard_price=38.0, weight=0.7
                )
                new_lines.extend([
                    (0, 0, {
                        'product_id': blade_p.id,
                        'component_type': 'perfil',
                        'formula': 'W - 60',
                        'multiplier': rec.louver_blade_qty,
                        'niche_origin_tag': 'aerator',
                    }),
                    (0, 0, {
                        'product_id': op_p.id,
                        'component_type': 'herraje',
                        'formula': '1',
                        'multiplier': max(1, int(rec.leaf_count or 1)),
                        'niche_origin_tag': 'aerator',
                    }),
                ])

            # 3. Panic Exit Hardware
            if rec.panic_hardware_mode != 'none':
                if rec.panic_hardware_mode == 'double_vertical_rod':
                    bar_p = rec.panic_bar_product_id or rec._get_or_create_niche_product(
                        '540-PANIC-2PT', 'Barra Antipánico 2 Puntos Falleba Vertical (Puerta Doble)', list_price=480.0, standard_price=310.0, weight=4.2
                    )
                else:
                    bar_p = rec.panic_bar_product_id or rec._get_or_create_niche_product(
                        '540-PANIC-1PT', 'Barra Antipánico 1 Punto Sobreponer Certificada EN1125', list_price=290.0, standard_price=185.0, weight=2.8
                    )
                new_lines.append((0, 0, {
                    'product_id': bar_p.id,
                    'component_type': 'herraje',
                    'formula': '1',
                    'multiplier': 1,
                    'niche_origin_tag': 'panic',
                }))
                if rec.panic_exterior_trim_product_id:
                    new_lines.append((0, 0, {
                        'product_id': rec.panic_exterior_trim_product_id.id,
                        'component_type': 'herraje',
                        'formula': '1',
                        'multiplier': 1,
                        'niche_origin_tag': 'panic',
                    }))

            if new_lines:
                rec.write({'line_ids': new_lines})

    def _open_subassembly_wizard_with_lines(self, lines=None):
        self.ensure_one()
        target_lines = lines or self.line_ids.filtered(lambda l: not l.is_subassembly_bom)
        wiz = self.env['innova.subassembly.wizard'].create({
            'scheme_design_id': self.id,
            'subassembly_name': _('Sub-Ensamble Interno — %s') % (self.name or ''),
            'subassembly_code': f"SUB-{self.code or self.id}",
            'line_ids': [(6, 0, target_lines.ids)],
        })
        wiz_view = self.env.ref('innova_niche_engineering_pack.view_innova_subassembly_wizard_form')
        return {
            'type': 'ir.actions.act_window',
            'name': _('Convertir Componentes en Sub-Ensamble Fabricable (MRP)'),
            'res_model': 'innova.subassembly.wizard',
            'res_id': wiz.id,
            'view_mode': 'form',
            'view_id': wiz_view.id,
            'views': [(wiz_view.id, 'form')],
            'target': 'new',
        }

    def action_convert_to_subassembly(self):
        self.ensure_one()
        return self._open_subassembly_wizard_with_lines()

    def action_recalculate(self):
        self._apply_niche_engineering_lines()
        if hasattr(self, '_apply_guillotine_spiral_balances'):
            self._apply_guillotine_spiral_balances()
        return super().action_recalculate()
