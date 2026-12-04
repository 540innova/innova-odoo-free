import base64
# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class InnovaLabelBatch(models.Model):
    _name = 'innova.label.batch'
    _description = 'Lote de Etiquetas de Taller (QR)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(
        string='Código de Lote',
        required=True,
        copy=False,
        readonly=True,
        default='Nuevo',
        index=True,
    )
    sale_order_id = fields.Many2one('sale.order', string='Pedido / Obra', tracking=True, index=True)
    production_id = fields.Many2one('mrp.production', string='Orden de Fabricación', tracking=True, index=True)
    workorder_id = fields.Many2one('mrp.workorder', string='Orden de Trabajo', tracking=True)
    scheme_design_id = fields.Many2one('product.scheme.design', string='Diseño Específico')
    partner_id = fields.Many2one(
        'res.partner',
        string='Cliente',
        compute='_compute_partner_id',
        store=True,
        readonly=False,
    )
    company_id = fields.Many2one(
        'res.company',
        string='Compañía',
        default=lambda self: self.env.company,
        required=True,
    )

    label_scope = fields.Selection([
        ('all', 'Todo (Perfiles + Vidrios + Conjuntos)'),
        ('profiles_only', 'Solo Perfiles de Corte'),
        ('glass_only', 'Solo Paños de Vidrio'),
        ('units_only', 'Solo Aberturas Armadas (Conjuntos)'),
    ], string='Alcance del Lote', default='all', required=True, tracking=True)

    paper_format_type = fields.Selection([
        ('thermal_100x50', 'Térmica Estándar (100 × 50 mm)'),
        ('thermal_70x35', 'Térmica Compacta Perfiles (70 × 35 mm)'),
        ('a4_grid_24', 'Hoja A4 Autoadhesiva (Grilla 3 × 8)'),
    ], string='Formato de Impresión', default='thermal_100x50', required=True, tracking=True)

    label_ids = fields.One2many(
        'innova.workshop.label',
        'batch_id',
        string='Etiquetas Individuales',
        copy=False,
    )
    total_labels = fields.Integer(string='Total Etiquetas', compute='_compute_label_stats', store=True)
    printed_count = fields.Integer(string='Impresas', compute='_compute_label_stats', store=True)
    profile_count = fields.Integer(string='Etiquetas Perfiles', compute='_compute_label_stats', store=True)
    glass_count = fields.Integer(string='Etiquetas Vidrios', compute='_compute_label_stats', store=True)
    unit_count = fields.Integer(string='Etiquetas Conjuntos', compute='_compute_label_stats', store=True)

    state = fields.Selection([
        ('draft', 'Borrador'),
        ('ready', 'Listo para Imprimir'),
        ('printed', 'Impreso'),
    ], string='Estado', default='draft', required=True, tracking=True)

    @api.depends('sale_order_id', 'sale_order_id.partner_id', 'production_id', 'production_id.innova_sale_order_id')
    def _compute_partner_id(self):
        for rec in self:
            if rec.sale_order_id and rec.sale_order_id.partner_id:
                rec.partner_id = rec.sale_order_id.partner_id
            elif rec.production_id and getattr(rec.production_id, 'innova_sale_order_id', False):
                rec.partner_id = rec.production_id.innova_sale_order_id.partner_id
            elif not rec.partner_id:
                rec.partner_id = False

    @api.depends('label_ids', 'label_ids.print_count', 'label_ids.label_category')
    def _compute_label_stats(self):
        for rec in self:
            lbls = rec.label_ids
            rec.total_labels = len(lbls)
            rec.printed_count = len(lbls.filtered(lambda l: l.print_count > 0))
            rec.profile_count = len(lbls.filtered(lambda l: l.label_category == 'profile'))
            rec.glass_count = len(lbls.filtered(lambda l: l.label_category == 'glass'))
            rec.unit_count = len(lbls.filtered(lambda l: l.label_category == 'unit'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nuevo') == 'Nuevo':
                vals['name'] = self.env['ir.sequence'].next_by_code('innova.label.batch') or 'ETQ-NEW'
        return super().create(vals_list)

    def _collect_design_items(self):
        """Collect tuples of (scheme_design, qty, pos_code, sale_order, production) from batch sources."""
        self.ensure_one()
        items = []
        if self.workorder_id and self.workorder_id.production_id:
            mo = self.workorder_id.production_id
            scheme = getattr(mo, 'innova_scheme_id', False)
            if scheme:
                qty = max(1, int(round(mo.product_qty or 1)))
                pos = getattr(mo, 'innova_item_ref', '') or scheme.code or 'V-01'
                so = getattr(mo, 'innova_sale_order_id', False) or self.sale_order_id
                items.append((scheme, qty, pos, so, mo))
        elif self.production_id:
            mo = self.production_id
            scheme = getattr(mo, 'innova_scheme_id', False)
            if scheme:
                qty = max(1, int(round(mo.product_qty or 1)))
                pos = getattr(mo, 'innova_item_ref', '') or scheme.code or 'V-01'
                so = getattr(mo, 'innova_sale_order_id', False) or self.sale_order_id
                items.append((scheme, qty, pos, so, mo))
        elif self.scheme_design_id:
            scheme = self.scheme_design_id
            qty = max(1, int(scheme.quotation_qty or 1))
            pos = scheme.code or 'V-01'
            so = scheme.sale_order_id or self.sale_order_id
            items.append((scheme, qty, pos, so, False))
        elif self.sale_order_id:
            idx = 1
            for sl in self.sale_order_id.order_line:
                scheme = getattr(sl, 'innova_scheme_id', False)
                comp = getattr(sl, 'innova_compound_id', False)
                if scheme:
                    qty = max(1, int(round(sl.product_uom_qty or 1)))
                    pos = scheme.code or f"V-{idx:02d}"
                    items.append((scheme, qty, pos, self.sale_order_id, False))
                    idx += 1
                elif comp and hasattr(comp, 'line_ids'):
                    for cline in comp.line_ids:
                        sub_s = getattr(cline, 'scheme_id', False)
                        if sub_s:
                            qty = max(1, int(round((sl.product_uom_qty or 1) * (getattr(cline, 'quantity', 1) or 1))))
                            pos = sub_s.code or f"V-{idx:02d}"
                            items.append((sub_s, qty, pos, self.sale_order_id, False))
                            idx += 1
            if not items:
                linked_schemes = self.env['product.scheme.design'].search([('sale_order_id', '=', self.sale_order_id.id)])
                for scheme in linked_schemes:
                    qty = max(1, int(scheme.quotation_qty or 1))
                    pos = scheme.code or f"V-{idx:02d}"
                    items.append((scheme, qty, pos, self.sale_order_id, False))
                    idx += 1
        return items

    def action_generate_labels(self):
        """Expand designs into individual physical piece labels (1 of N) with unique QR codes."""
        Label = self.env['innova.workshop.label']
        for batch in self:
            items = batch._collect_design_items()
            if not items:
                raise UserError(_('No se encontraron diseños paramétricos (product.scheme.design) vinculados para generar etiquetas.'))

            batch.label_ids.unlink()
            include_profiles = batch.label_scope in ('all', 'profiles_only')
            include_glass = batch.label_scope in ('all', 'glass_only')
            include_units = batch.label_scope in ('all', 'units_only')

            raw_entries = []
            for scheme, unit_qty, pos_code, so, mo in items:
                # 1. Profiles & Glass lines
                for sl in scheme.line_ids:
                    ctype = getattr(sl, 'component_type', '') or ''
                    pname_low = (sl.product_id.name or '').lower() if sl.product_id else ''
                    is_glass = (ctype == 'vidrio') or ('vidrio' in pname_low) or ('glass' in pname_low) or ('dvh' in pname_low)
                    is_profile = (ctype == 'perfil')

                    if is_glass and not include_glass:
                        continue
                    if is_profile and not include_profiles:
                        continue
                    if not is_glass and not is_profile:
                        continue

                    mult = max(1, int(getattr(sl, 'multiplier', 1) or 1))
                    total_pieces = unit_qty * mult
                    piece_label = (
                        (sl.piece_id.name if getattr(sl, 'piece_id', False) else '')
                        or getattr(sl, 'component_name', '')
                        or (sl.product_id.name if sl.product_id else 'Pieza')
                    )
                    if getattr(sl, 'tag', ''):
                        piece_label = f"[{sl.tag}] {piece_label}"

                    jtype = getattr(sl, 'joint_type', 'miter_45') or 'miter_45'
                    angle_txt = '45° / 45° (Inglete)' if jtype == 'miter_45' else '90° / 90° (Testa)'

                    cw = float(getattr(sl, 'cut_width', 0.0) or 0.0)
                    ch = float(getattr(sl, 'cut_height', 0.0) or 0.0)
                    cut_len = cw if cw > 0 else ch

                    piece_counter = 0
                    for u_idx in range(1, unit_qty + 1):
                        for _m in range(1, mult + 1):
                            piece_counter += 1
                            raw_entries.append({
                                'label_category': 'glass' if is_glass else 'profile',
                                'sale_order_id': so.id if so else False,
                                'production_id': mo.id if mo else False,
                                'scheme_design_id': scheme.id,
                                'scheme_line_id': sl.id,
                                'position_code': pos_code,
                                'unit_index': u_idx,
                                'unit_total': unit_qty,
                                'piece_index': piece_counter,
                                'piece_total': total_pieces,
                                'product_id': sl.product_id.id if sl.product_id else False,
                                'piece_name': piece_label,
                                'serie_id': scheme.serie_id.id if scheme.serie_id else False,
                                'color_id': scheme.innova_color_id.id if scheme.innova_color_id else False,
                                'cut_length_mm': 0.0 if is_glass else cut_len,
                                'cut_width_mm': cw if is_glass else 0.0,
                                'cut_height_mm': ch if is_glass else 0.0,
                                'cut_angle_display': '' if is_glass else angle_txt,
                                'glass_thickness_mm': float(getattr(sl, 'glass_thickness_mm', 0.0) or 0.0) if is_glass else 0.0,
                                'glass_weight_kg': round((float(getattr(sl, 'glass_weight_kg', 0.0) or 0.0) / mult), 2) if is_glass else 0.0,
                            })

                # 2. Assembled Unit Labels
                if include_units:
                    for u_idx in range(1, unit_qty + 1):
                        raw_entries.append({
                            'label_category': 'unit',
                            'sale_order_id': so.id if so else False,
                            'production_id': mo.id if mo else False,
                            'scheme_design_id': scheme.id,
                            'scheme_line_id': False,
                            'position_code': pos_code,
                            'unit_index': u_idx,
                            'unit_total': unit_qty,
                            'piece_index': u_idx,
                            'piece_total': unit_qty,
                            'product_id': False,
                            'piece_name': scheme.name or pos_code,
                            'serie_id': scheme.serie_id.id if scheme.serie_id else False,
                            'color_id': scheme.innova_color_id.id if scheme.innova_color_id else False,
                            'cut_length_mm': 0.0,
                            'cut_width_mm': float(scheme.width_std or 0.0),
                            'cut_height_mm': float(scheme.height_std or 0.0),
                            'cut_angle_display': '',
                            'glass_thickness_mm': 0.0,
                            'glass_weight_kg': float(getattr(scheme, 'total_glass_weight_kg', 0.0) or 0.0),
                        })

            if not raw_entries:
                raise UserError(_('No hay piezas que coincidan con el alcance seleccionado (%s).') % batch.label_scope)

            create_vals = []
            for seq_num, entry in enumerate(raw_entries, start=1):
                entry['batch_id'] = batch.id
                entry['sequence'] = seq_num * 10
                entry['name'] = f"{batch.name}-{seq_num:03d}"
                create_vals.append(entry)

            Label.create(create_vals)
            batch.write({'state': 'ready'})

    def _get_report_xmlid(self):
        self.ensure_one()
        mapping = {
            'thermal_100x50': 'innova_workshop_labels.action_report_label_thermal_100x50',
            'thermal_70x35': 'innova_workshop_labels.action_report_label_thermal_70x35',
            'a4_grid_24': 'innova_workshop_labels.action_report_label_a4_grid_24',
        }
        return mapping.get(self.paper_format_type, 'innova_workshop_labels.action_report_label_thermal_100x50')

    def action_print_batch_labels(self):
        self.ensure_one()
        if not self.label_ids:
            self.action_generate_labels()
        self.label_ids._mark_printed()
        self.write({'state': 'printed'})
        return self.env.ref(self._get_report_xmlid()).report_action(self.label_ids)


class InnovaWorkshopLabel(models.Model):
    _name = 'innova.workshop.label'
    _description = 'Etiqueta Individual de Taller (Pieza / Vidrio / Conjunto)'
    _order = 'batch_id desc, sequence, id'

    name = fields.Char(string='Código QR / Etiqueta', required=True, readonly=True, index=True)
    qr_image_base64 = fields.Char(string='QR Base64', compute='_compute_qr_image_base64')

    @api.depends('name')
    def _compute_qr_image_base64(self):
        Report = self.env['ir.actions.report']
        for rec in self:
            val = rec.name or 'ETQ-540'
            try:
                png = Report.barcode('QR', val, width=120, height=120, humanreadable=0)
                rec.qr_image_base64 = 'data:image/png;base64,' + base64.b64encode(png).decode('ascii')
            except Exception:
                rec.qr_image_base64 = '/report/barcode/?barcode_type=QR&value=%s&width=120&height=120' % val

    batch_id = fields.Many2one('innova.label.batch', string='Lote', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(string='Sec.', default=10)

    label_category = fields.Selection([
        ('profile', 'Perfil (Corte 1D)'),
        ('glass', 'Vidrio (Corte 2D)'),
        ('unit', 'Abertura Armada (Conjunto)'),
    ], string='Categoría', required=True, default='profile', index=True)

    sale_order_id = fields.Many2one('sale.order', string='Pedido / Obra', index=True)
    partner_id = fields.Many2one('res.partner', string='Cliente', related='sale_order_id.partner_id', store=True, readonly=True)
    production_id = fields.Many2one('mrp.production', string='Orden Fabricación', index=True)
    scheme_design_id = fields.Many2one('product.scheme.design', string='Diseño Técnico')
    scheme_line_id = fields.Many2one('product.scheme.line', string='Línea de Receta', ondelete='set null')

    position_code = fields.Char(string='Posición', default='V-01', index=True)
    unit_index = fields.Integer(string='Unidad #', default=1)
    unit_total = fields.Integer(string='Total Unidades', default=1)
    piece_index = fields.Integer(string='Pieza #', default=1)
    piece_total = fields.Integer(string='Total Piezas', default=1)
    counter_display = fields.Char(string='Contador', compute='_compute_displays', store=True)

    product_id = fields.Many2one('product.product', string='Insumo / Material')
    material_code = fields.Char(string='Cód. Material', related='product_id.default_code', readonly=True)
    piece_name = fields.Char(string='Descripción Pieza / Vidrio', required=True)
    serie_id = fields.Many2one('product.serie', string='Serie')
    color_id = fields.Many2one('innova.color', string='Color / Acabado')

    cut_length_mm = fields.Float(string='Largo Corte (mm)', default=0.0)
    cut_width_mm = fields.Float(string='Ancho Corte (mm)', default=0.0)
    cut_height_mm = fields.Float(string='Alto Corte (mm)', default=0.0)
    dimensions_text = fields.Char(string='Medida de Corte', compute='_compute_displays', store=True)

    cut_angle_display = fields.Char(string='Ángulo de Corte')
    glass_thickness_mm = fields.Float(string='Espesor Vidrio (mm)', default=0.0)
    glass_weight_kg = fields.Float(string='Peso Vidrio (kg)', default=0.0)

    workshop_state = fields.Selection([
        ('pending', 'Por Imprimir'),
        ('printed', 'Impresa'),
        ('cut', 'Cortada / Mecanizada'),
        ('assembled', 'Armada / Acristalada'),
        ('dispatched', 'Despachada'),
    ], string='Estado en Taller', default='pending', required=True, index=True)

    print_count = fields.Integer(string='Veces Impresa', default=0, readonly=True)
    last_printed_date = fields.Datetime(string='Última Impresión', readonly=True)

    @api.depends('label_category', 'cut_length_mm', 'cut_width_mm', 'cut_height_mm', 'unit_index', 'unit_total', 'piece_index', 'piece_total')
    def _compute_displays(self):
        for rec in self:
            if rec.label_category == 'profile':
                rec.dimensions_text = f"{int(round(rec.cut_length_mm or 0))} mm"
                rec.counter_display = f"Pza {rec.piece_index}/{rec.piece_total} (U.{rec.unit_index}/{rec.unit_total})"
            elif rec.label_category == 'glass':
                rec.dimensions_text = f"{int(round(rec.cut_width_mm or 0))} × {int(round(rec.cut_height_mm or 0))} mm"
                rec.counter_display = f"Vidrio {rec.piece_index}/{rec.piece_total} (U.{rec.unit_index}/{rec.unit_total})"
            else:
                rec.dimensions_text = f"{int(round(rec.cut_width_mm or 0))} × {int(round(rec.cut_height_mm or 0))} mm"
                rec.counter_display = f"Unidad {rec.unit_index}/{rec.unit_total}"

    def _mark_printed(self):
        now_dt = fields.Datetime.now()
        for rec in self:
            vals = {
                'print_count': (rec.print_count or 0) + 1,
                'last_printed_date': now_dt,
            }
            if rec.workshop_state == 'pending':
                vals['workshop_state'] = 'printed'
            rec.write(vals)

    def action_reprint_selected(self):
        if not self:
            raise UserError(_('Seleccione al menos una etiqueta para reimprimir.'))
        self._mark_printed()
        report_xmlid = self[0].batch_id._get_report_xmlid() if self[0].batch_id else 'innova_workshop_labels.action_report_label_thermal_100x50'
        return self.env.ref(report_xmlid).report_action(self)

    def action_mark_cut(self):
        self.write({'workshop_state': 'cut'})

    def action_mark_assembled(self):
        self.write({'workshop_state': 'assembled'})

    def action_mark_dispatched(self):
        self.write({'workshop_state': 'dispatched'})
