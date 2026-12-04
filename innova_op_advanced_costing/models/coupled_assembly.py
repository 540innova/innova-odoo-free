# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from markupsafe import Markup
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class InnovaCoupledAssembly(models.Model):
    _name = 'innova.coupled.assembly'
    _description = 'Conjunto de Aberturas Acopladas (Grupo de Productos OP 2.1)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='Descripción del Conjunto Acoplado', required=True, tracking=True)
    code = fields.Char(string='Código Grupo (Título OP)', required=True, default='GRP-01', tracking=True)
    partner_id = fields.Many2one('res.partner', string='Cliente', tracking=True)
    serie_id = fields.Many2one('product.serie', string='Serie Principal', tracking=True)
    innova_color_id = fields.Many2one('innova.color', string='Color / Acabado Unificado', tracking=True)

    line_ids = fields.One2many(
        'innova.coupled.assembly.line',
        'assembly_id',
        string='Aberturas y Acoples del Conjunto (Subtítulos a, b, c...)',
        copy=True,
    )

    perimeter_trim_mode = fields.Selection([
        ('none', 'Sin Tapajuntas / Premarco Perimetral'),
        ('grp_ent', 'GrpEnt — Tapajuntas / Premarco Perimetral Entero (4 Lados)'),
        ('grp_arc', 'GrpArc — Tapajuntas / Premarco en Arco (Sin Umbral al Piso)'),
    ], string='Cierre Perimetral del Grupo', default='grp_ent', required=True)
    perimeter_trim_product_id = fields.Many2one('product.product', string='Perfil Tapajuntas / Premarco Grupo')

    total_width_mm = fields.Float(string='Ancho Envolvente (mm)', compute='_compute_assembly_totals', store=True, digits=(10, 1))
    total_height_mm = fields.Float(string='Alto Envolvente (mm)', compute='_compute_assembly_totals', store=True, digits=(10, 1))
    total_cost = fields.Float(string='Costo Total Conjunto', compute='_compute_assembly_totals', store=True, digits=(12, 2))
    suggested_price = fields.Float(string='Precio Venta Conjunto', compute='_compute_assembly_totals', store=True, digits=(12, 2))

    consolidated_scheme_id = fields.Many2one(
        'product.scheme.design',
        string='Diseño Maestro Consolidado',
        readonly=True,
        copy=False,
    )
    assembly_svg_preview = fields.Html(
        string='Vista Esquemática del Conjunto (MI, PD)',
        compute='_compute_assembly_svg_preview',
        sanitize=False,
    )

    @api.depends(
        'line_ids', 'line_ids.margin_left_mm', 'line_ids.floor_lintel_mm',
        'line_ids.width_mm', 'line_ids.height_mm', 'line_ids.line_cost', 'line_ids.line_price',
    )
    def _compute_assembly_totals(self):
        for rec in self:
            if not rec.line_ids:
                rec.total_width_mm = 0.0
                rec.total_height_mm = 0.0
                rec.total_cost = 0.0
                rec.suggested_price = 0.0
                continue
            max_x = max(float(l.margin_left_mm or 0.0) + float(l.width_mm or 0.0) for l in rec.line_ids)
            max_y = max(max(float(l.floor_lintel_mm or 0.0), float(l.height_mm or 0.0)) for l in rec.line_ids)
            rec.total_width_mm = round(max_x, 1)
            rec.total_height_mm = round(max_y, 1)
            rec.total_cost = round(sum(rec.line_ids.mapped('line_cost')), 2)
            rec.suggested_price = round(sum(rec.line_ids.mapped('line_price')), 2)

    @api.depends('line_ids', 'line_ids.subtitle_code', 'line_ids.margin_left_mm', 'line_ids.floor_lintel_mm', 'line_ids.width_mm', 'line_ids.height_mm', 'line_ids.item_role')
    def _compute_assembly_svg_preview(self):
        for rec in self:
            if not rec.line_ids:
                rec.assembly_svg_preview = False
                continue
            W = max(500.0, float(rec.total_width_mm or 2000.0))
            H = max(500.0, float(rec.total_height_mm or 2100.0))
            scale = 520.0 / max(W, H)
            svg_w = W * scale + 60.0
            svg_h = H * scale + 60.0
            rects = []
            for ln in rec.line_ids:
                x = 30.0 + float(ln.margin_left_mm or 0.0) * scale
                # PD is top edge height from floor (0 = floor, H = top)
                pd = float(ln.floor_lintel_mm or ln.height_mm or H)
                y = 30.0 + max(0.0, (H - pd)) * scale
                rw = max(6.0, float(ln.width_mm or 100.0) * scale)
                rh = max(12.0, float(ln.height_mm or 1000.0) * scale)
                fill = '#94a3b8' if ln.item_role == 'coupler' else '#bae6fd'
                stroke = '#0f172a'
                lbl = f"{rec.code}-{ln.subtitle_code}"
                rects.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{rw:.1f}" height="{rh:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
                if rw >= 24.0:
                    rects.append(f'<text x="{x + rw/2:.1f}" y="{y + rh/2:.1f}" font-family="sans-serif" font-size="11" font-weight="bold" fill="#0f172a" text-anchor="middle">{lbl}</text>')
            html = (
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w:.0f} {svg_h:.0f}" width="100%" style="max-width:580px; border:1px solid #cbd5e1; border-radius:6px; background:#f8fafc;">'
                + ''.join(rects)
                + f'<text x="{svg_w/2:.0f}" y="{svg_h - 8:.0f}" font-family="sans-serif" font-size="11" fill="#334155" text-anchor="middle">Envolvente Conjunto: {W:.0f} × {H:.0f} mm</text>'
                + '</svg>'
            )
            rec.assembly_svg_preview = Markup(html)

    def action_generate_consolidated_scheme(self):
        """Merge all coupled openings, coupler profiles, and unified perimeter trim into one ready-to-sell `product.scheme.design`."""
        self.ensure_one()
        if not self.line_ids:
            raise UserError(_('Agregue al menos una abertura al Conjunto Acoplado antes de consolidar.'))

        Scheme = self.env['product.scheme.design']
        Piece = self.env['innova.piece'].sudo()
        p_coupler_piece = Piece.search([('name', '=ilike', 'Perfil de Acople Conjunto')], limit=1) or Piece.create({'name': 'Perfil de Acople Conjunto'})
        p_trim_piece = Piece.search([('name', '=ilike', 'Tapajuntas / Premarco Perimetral Conjunto')], limit=1) or Piece.create({'name': 'Tapajuntas / Premarco Perimetral Conjunto'})

        merged_lines = []
        for ln in self.line_ids:
            tag_prefix = f"{self.code}{ln.subtitle_code}"
            if ln.item_role == 'opening' and ln.scheme_id:
                ln.scheme_id.action_recalculate()
                for sl in ln.scheme_id.line_ids:
                    merged_lines.append((0, 0, {
                        'product_id': sl.product_id.id,
                        'component_type': sl.component_type,
                        'piece_id': sl.piece_id.id,
                        'tag': tag_prefix,
                        'formula': sl.formula or f"{sl.cut_width:.1f}",
                        'multiplier': sl.multiplier,
                        'discount': sl.discount,
                        'joint_type': sl.joint_type,
                        'cut_width': sl.cut_width,
                        'cut_height': sl.cut_height,
                        'cost_price': sl.cost_price,
                    }))
            elif ln.item_role == 'coupler' and ln.coupler_product_id:
                c_len = float(ln.height_mm or self.total_height_mm or 2000.0)
                merged_lines.append((0, 0, {
                    'product_id': ln.coupler_product_id.id,
                    'component_type': 'perfil',
                    'piece_id': p_coupler_piece.id,
                    'tag': tag_prefix,
                    'formula': f"{c_len:.1f}",
                    'multiplier': 1,
                    'joint_type': 'straight_90',
                    'cut_width': c_len,
                    'cost_price': ln.coupler_product_id.standard_price or 0.0,
                }))

        if self.perimeter_trim_mode != 'none' and self.perimeter_trim_product_id:
            W = float(self.total_width_mm or 2000.0)
            H = float(self.total_height_mm or 2000.0)
            perim_expr = f"W + 2*H" if self.perimeter_trim_mode == 'grp_arc' else "2*(W + H)"
            merged_lines.append((0, 0, {
                'product_id': self.perimeter_trim_product_id.id,
                'component_type': 'perfil',
                'piece_id': p_trim_piece.id,
                'tag': self.code,
                'formula': perim_expr,
                'multiplier': 1,
                'joint_type': 'miter_45',
                'cut_width': (W + 2.0 * H) if self.perimeter_trim_mode == 'grp_arc' else (2.0 * (W + H)),
                'cost_price': self.perimeter_trim_product_id.standard_price or 0.0,
            }))

        vals = {
            'name': f"[{self.code}] {self.name}",
            'code': self.code,
            'design_type': 'master',
            'is_sale_variant': False,
            'is_available_in_sales': True,
            'partner_id': self.partner_id.id if self.partner_id else False,
            'serie_id': self.serie_id.id if self.serie_id else False,
            'innova_color_id': self.innova_color_id.id if self.innova_color_id else False,
            'width_std': max(250.0, float(self.total_width_mm or 2000.0)),
            'height_std': max(250.0, float(self.total_height_mm or 2000.0)),
            'leaf_count': len(self.line_ids.filtered(lambda l: l.item_role == 'opening')),
            'line_ids': ([(5, 0, 0)] + merged_lines) if self.consolidated_scheme_id else merged_lines,
        }
        if self.consolidated_scheme_id:
            self.consolidated_scheme_id.write(vals)
            target = self.consolidated_scheme_id
        else:
            target = Scheme.create(vals)
            self.consolidated_scheme_id = target.id

        target.with_context(innova_preserve_multipliers=True).action_recalculate()
        if hasattr(target, 'action_enable_for_sales'):
            target.action_enable_for_sales()

        return {
            'type': 'ir.actions.act_window',
            'name': _('Diseño Consolidado de Conjunto Acoplado'),
            'res_model': 'product.scheme.design',
            'res_id': target.id,
            'view_mode': 'form',
            'target': 'current',
        }


class InnovaCoupledAssemblyLine(models.Model):
    _name = 'innova.coupled.assembly.line'
    _description = 'Elemento de Conjunto Acoplado (a, b, c...)'
    _order = 'sequence asc, id asc'

    assembly_id = fields.Many2one('innova.coupled.assembly', string='Conjunto', required=True, ondelete='cascade')
    sequence = fields.Integer(string='Sec.', default=10)
    subtitle_code = fields.Char(string='Subtítulo (a, b, c)', default='a', required=True)
    item_role = fields.Selection([
        ('opening', 'Abertura (Diseño de Ingeniería)'),
        ('coupler', 'Perfil de Acople (90° / 45° / 135° / Tubular)'),
    ], string='Tipo Elemento', default='opening', required=True)

    scheme_id = fields.Many2one('product.scheme.design', string='Diseño Abertura')
    coupler_product_id = fields.Many2one('product.product', string='Perfil de Acople')
    coupler_angle = fields.Selection([
        ('180', '180° Lineal (Recto)'),
        ('90', '90° Esquina'),
        ('45', '45° Bay Window'),
        ('135', '135° Poligonal'),
    ], string='Ángulo Acople', default='180')

    margin_left_mm = fields.Float(string='Margen Izq. MI (mm)', default=0.0, digits=(10, 1))
    floor_lintel_mm = fields.Float(string='Piso / Dintel PD (mm)', default=2100.0, digits=(10, 1))
    width_mm = fields.Float(string='Ancho (mm)', default=1000.0, digits=(10, 1))
    height_mm = fields.Float(string='Alto / Largo (mm)', default=2100.0, digits=(10, 1))

    line_cost = fields.Float(string='Costo Elemento', compute='_compute_line_amounts', digits=(12, 2))
    line_price = fields.Float(string='Precio Elemento', compute='_compute_line_amounts', digits=(12, 2))

    @api.onchange('scheme_id')
    def _onchange_scheme_id(self):
        if self.scheme_id:
            self.width_mm = self.scheme_id.width_std or 1000.0
            self.height_mm = self.scheme_id.height_std or 2100.0
            self.floor_lintel_mm = self.height_mm

    @api.depends('item_role', 'scheme_id', 'scheme_id.total_cost', 'scheme_id.suggested_price', 'coupler_product_id', 'height_mm')
    def _compute_line_amounts(self):
        for rec in self:
            if rec.item_role == 'opening' and rec.scheme_id:
                rec.line_cost = round(float(rec.scheme_id.total_cost or 0.0), 2)
                rec.line_price = round(float(rec.scheme_id.suggested_price or 0.0), 2)
            elif rec.item_role == 'coupler' and rec.coupler_product_id:
                meters = max(0.1, float(rec.height_mm or 2000.0) / 1000.0)
                rec.line_cost = round((rec.coupler_product_id.standard_price or 0.0) * meters, 2)
                rec.line_price = round((rec.coupler_product_id.list_price or rec.coupler_product_id.standard_price or 0.0) * meters, 2)
            else:
                rec.line_cost = 0.0
                rec.line_price = 0.0
