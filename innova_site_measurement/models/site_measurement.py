# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError, ValidationError


class InnovaSiteMeasurement(models.Model):
    _name = 'innova.site.measurement'
    _description = 'Orden de Medición Previa en Obra'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(
        string='Referencia',
        required=True,
        copy=False,
        readonly=True,
        default='Nuevo',
    )
    sale_order_id = fields.Many2one(
        'sale.order',
        string='Pedido / Cotización',
        required=True,
        ondelete='cascade',
        tracking=True,
        index=True,
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Cliente',
        related='sale_order_id.partner_id',
        store=True,
        readonly=True,
    )
    company_id = fields.Many2one(
        'res.company',
        string='Compañía',
        default=lambda self: self.env.company,
        required=True,
        index=True,
    )
    site_address = fields.Char(
        string='Dirección de Obra',
        tracking=True,
    )
    technician_id = fields.Many2one(
        'res.users',
        string='Técnico Medidor',
        default=lambda self: self.env.user,
        tracking=True,
    )
    scheduled_date = fields.Datetime(
        string='Fecha Programada',
        tracking=True,
    )
    measurement_date = fields.Datetime(
        string='Fecha de Medición Real',
        readonly=True,
        tracking=True,
    )
    state = fields.Selection([
        ('draft', 'Borrador'),
        ('scheduled', 'Programada'),
        ('in_progress', 'En Obra'),
        ('to_approve', 'Por Aprobar'),
        ('approved', 'Aprobada'),
        ('applied', 'Aplicada a Ingeniería'),
        ('cancelled', 'Cancelada'),
    ], string='Estado', default='draft', required=True, tracking=True)

    tolerance_pct = fields.Float(
        string='Tolerancia Máx. Variación (%)',
        default=5.0,
        required=True,
        help='Porcentaje máximo de diferencia en área/medida respecto a lo cotizado antes de disparar alerta comercial.',
    )
    default_clearance_w = fields.Float(
        string='Holgura Ancho por Defecto (mm)',
        default=10.0,
        help='Descuento total por defecto en ancho para instalación (ej. 5 mm por lado = 10 mm).',
    )
    default_clearance_h = fields.Float(
        string='Holgura Alto por Defecto (mm)',
        default=10.0,
        help='Descuento total por defecto en alto para instalación (ej. 5 mm por lado = 10 mm).',
    )
    has_tolerance_alert = fields.Boolean(
        string='Alerta de Recotización',
        compute='_compute_alerts',
        store=True,
    )
    tolerance_alert_count = fields.Integer(
        string='Líneas Fuera de Tolerancia',
        compute='_compute_alerts',
        store=True,
    )
    line_ids = fields.One2many(
        'innova.site.measurement.line',
        'measurement_id',
        string='Aberturas / Posiciones a Medir',
        copy=True,
    )

    signed_by = fields.Char(string='Firmado Por (Cliente / Residente de Obra)', tracking=True)
    signed_on = fields.Datetime(string='Fecha de Firma', readonly=True)
    client_signature = fields.Binary(string='Firma de Conformidad en Obra', attachment=True)
    notes = fields.Text(string='Observaciones Generales de Obra')

    @api.constrains('tolerance_pct', 'default_clearance_w', 'default_clearance_h')
    def _check_positive_params(self):
        for rec in self:
            if rec.tolerance_pct < 0:
                raise ValidationError(_('La tolerancia porcentual no puede ser negativa.'))
            if rec.default_clearance_w < 0 or rec.default_clearance_h < 0:
                raise ValidationError(_('Las holguras de instalación no pueden ser negativas.'))

    @api.depends('line_ids.exceeds_tolerance')
    def _compute_alerts(self):
        for rec in self:
            exceeded = rec.line_ids.filtered(lambda l: l.exceeds_tolerance)
            rec.tolerance_alert_count = len(exceeded)
            rec.has_tolerance_alert = bool(exceeded)

    @api.onchange('sale_order_id')
    def _onchange_sale_order_id(self):
        if self.sale_order_id:
            self.company_id = self.sale_order_id.company_id
            shipping = self.sale_order_id.partner_shipping_id or self.sale_order_id.partner_id
            if shipping:
                parts = [p for p in [shipping.street, shipping.street2, shipping.city] if p]
                self.site_address = ', '.join(parts)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nuevo') == 'Nuevo':
                vals['name'] = self.env['ir.sequence'].next_by_code('innova.site.measurement') or 'MED-NEW'
        return super().create(vals_list)

    def action_load_from_sale_order(self):
        """Populate measurement lines from all sale.order.line records linked to product.scheme.design."""
        for rec in self:
            if rec.state not in ('draft', 'scheduled'):
                raise UserError(_('Solo se pueden cargar líneas desde el pedido en estado Borrador o Programada.'))
            if not rec.sale_order_id:
                raise UserError(_('Debe seleccionar un Pedido / Cotización primero.'))

            scheme_lines = rec.sale_order_id.order_line.filtered(lambda l: l.innova_scheme_id)
            if not scheme_lines:
                raise UserError(_('El pedido seleccionado no contiene líneas con Diseños de Ingeniería (product.scheme.design).'))

            existing_sale_lines = rec.line_ids.mapped('sale_line_id')
            seq = len(rec.line_ids) + 1
            new_vals = []
            for sl in scheme_lines:
                if sl in existing_sale_lines:
                    continue
                scheme = sl.innova_scheme_id
                q_w = sl.innova_width or scheme.width_std or 0.0
                q_h = sl.innova_height or scheme.height_std or 0.0
                pos_code = scheme.code or f"POS-{seq:02d}"
                new_vals.append({
                    'measurement_id': rec.id,
                    'sequence': seq * 10,
                    'position_code': pos_code,
                    'sale_line_id': sl.id,
                    'scheme_design_id': scheme.id,
                    'quoted_width': q_w,
                    'quoted_height': q_h,
                    'clearance_w': rec.default_clearance_w,
                    'clearance_h': rec.default_clearance_h,
                })
                seq += 1
            if new_vals:
                self.env['innova.site.measurement.line'].create(new_vals)

    def action_schedule(self):
        for rec in self:
            if not rec.line_ids:
                rec.action_load_from_sale_order()
            vals = {'state': 'scheduled'}
            if not rec.scheduled_date:
                vals['scheduled_date'] = fields.Datetime.now()
            rec.write(vals)

    def action_start(self):
        for rec in self:
            if not rec.line_ids:
                rec.action_load_from_sale_order()
            rec.write({
                'state': 'in_progress',
                'measurement_date': rec.measurement_date or fields.Datetime.now(),
            })

    def action_submit_for_approval(self):
        for rec in self:
            if not rec.line_ids:
                raise UserError(_('Debe existir al menos una abertura medida antes de enviar a aprobación.'))
            incomplete = rec.line_ids.filtered(lambda l: l.final_width <= 0 or l.final_height <= 0)
            if incomplete:
                raise UserError(
                    _('Complete las medidas reales (ancho y alto > 0) en todas las posiciones antes de enviar a aprobación: %s')
                    % ', '.join(incomplete.mapped('position_code'))
                )
            vals = {
                'state': 'to_approve',
                'measurement_date': rec.measurement_date or fields.Datetime.now(),
            }
            if rec.client_signature and not rec.signed_on:
                vals['signed_on'] = fields.Datetime.now()
            rec.write(vals)

    def _check_supervisor_access(self):
        if not self.env.user.has_group('innova_site_measurement.group_measurement_supervisor') and not self.env.is_superuser():
            raise AccessError(_('Solo un Supervisor de Ingeniería puede aprobar o aplicar mediciones a ingeniería.'))

    def action_approve(self):
        self._check_supervisor_access()
        for rec in self:
            if not rec.line_ids:
                raise UserError(_('No hay líneas para aprobar.'))
            vals = {'state': 'approved'}
            if rec.client_signature and not rec.signed_on:
                vals['signed_on'] = fields.Datetime.now()
            rec.write(vals)

    def action_apply_to_engineering(self):
        """Inject final manufacturing dimensions into product.scheme.design & sale.order.line and trigger recalculation."""
        self._check_supervisor_access()
        for rec in self:
            if rec.state not in ('approved', 'applied'):
                raise UserError(_('La orden de medición debe estar Aprobada antes de aplicar medidas a ingeniería.'))
            if not rec.line_ids:
                raise UserError(_('No existen líneas para aplicar.'))

            applied_count = 0
            for line in rec.line_ids:
                if line.final_width <= 0 or line.final_height <= 0:
                    raise UserError(_('La posición %s tiene medidas definitivas inválidas.') % (line.position_code or line.id))

                if line.scheme_design_id:
                    line.scheme_design_id.write({
                        'width_std': line.final_width,
                        'height_std': line.final_height,
                        'last_measurement_line_id': line.id,
                        'is_site_measured': True,
                    })
                    if hasattr(line.scheme_design_id, 'action_recalculate'):
                        line.scheme_design_id.action_recalculate()
                    applied_count += 1

                if line.sale_line_id:
                    sl_vals = {}
                    if 'innova_width' in line.sale_line_id._fields:
                        sl_vals['innova_width'] = line.final_width
                    if 'innova_height' in line.sale_line_id._fields:
                        sl_vals['innova_height'] = line.final_height
                    if sl_vals:
                        line.sale_line_id.write(sl_vals)

            if rec.sale_order_id and hasattr(rec.sale_order_id, 'action_compute_engineering'):
                rec.sale_order_id.action_compute_engineering()

            rec.write({'state': 'applied'})
            rec.message_post(
                body=_('Medidas definitivas aplicadas a %s diseño(s) de ingeniería y recalculadas automáticamente.') % applied_count
            )

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reset_draft(self):
        for rec in self:
            if rec.state == 'applied':
                raise UserError(_('No se puede devolver a Borrador una medición ya aplicada a ingeniería.'))
            rec.write({'state': 'draft'})


class InnovaSiteMeasurementLine(models.Model):
    _name = 'innova.site.measurement.line'
    _description = 'Línea de Medición de Abertura en Obra'
    _order = 'sequence, id'

    measurement_id = fields.Many2one(
        'innova.site.measurement',
        string='Orden de Medición',
        required=True,
        ondelete='cascade',
        index=True,
    )
    sequence = fields.Integer(string='Sec.', default=10)
    position_code = fields.Char(string='Posición', required=True, default='V-01')

    sale_line_id = fields.Many2one('sale.order.line', string='Línea de Pedido', ondelete='set null')
    scheme_design_id = fields.Many2one('product.scheme.design', string='Diseño de Ingeniería', ondelete='set null')
    serie_id = fields.Many2one('product.serie', string='Serie', related='scheme_design_id.serie_id', readonly=True)
    color_id = fields.Many2one('innova.color', string='Color Perfil', related='scheme_design_id.innova_color_id', readonly=True)
    glass_summary = fields.Char(string='Vidrio', compute='_compute_glass_summary')

    # Medidas Cotizadas (Referencia)
    quoted_width = fields.Float(string='Ancho Cotizado (mm)', readonly=True)
    quoted_height = fields.Float(string='Alto Cotizado (mm)', readonly=True)

    # Medición en 3 puntos (mm)
    width_top = fields.Float(string='Ancho Sup. (mm)')
    width_mid = fields.Float(string='Ancho Med. (mm)')
    width_bot = fields.Float(string='Ancho Inf. (mm)')

    height_left = fields.Float(string='Alto Izq. (mm)')
    height_mid = fields.Float(string='Alto Cen. (mm)')
    height_right = fields.Float(string='Alto Der. (mm)')

    # Cálculos automáticos de vano útil y desplome
    min_width = fields.Float(string='Ancho Mín. Vano (mm)', compute='_compute_dimensions', store=True)
    min_height = fields.Float(string='Alto Mín. Vano (mm)', compute='_compute_dimensions', store=True)
    plumb_diff_w = fields.Float(string='Desplome Ancho (mm)', compute='_compute_dimensions', store=True)
    plumb_diff_h = fields.Float(string='Desplome Alto (mm)', compute='_compute_dimensions', store=True)

    clearance_w = fields.Float(string='Holgura Ancho (mm)', default=10.0)
    clearance_h = fields.Float(string='Holgura Alto (mm)', default=10.0)

    final_width = fields.Float(string='Ancho Fabricación (mm)', compute='_compute_dimensions', store=True)
    final_height = fields.Float(string='Alto Fabricación (mm)', compute='_compute_dimensions', store=True)

    area_diff_pct = fields.Float(string='Variación Área (%)', compute='_compute_dimensions', store=True, digits=(6, 2))
    exceeds_tolerance = fields.Boolean(string='Excede Tolerancia', compute='_compute_dimensions', store=True)

    # Condiciones de obra
    wall_status = fields.Selection([
        ('plastered', 'Con Revoque Terminado'),
        ('raw_brick', 'Obra Gruesa / Sin Revoque'),
        ('preframe', 'Premarco Instalado'),
        ('pending', 'Vano Pendiente'),
    ], string='Estado de Vano', default='plastered', required=True)
    floor_level_confirmed = fields.Boolean(string='NPT Confirmado', default=False)
    opening_confirmed = fields.Boolean(string='Apertura Confirmada', default=True)
    photo_1 = fields.Binary(string='Foto de Vano', attachment=True)
    photo_1_filename = fields.Char(string='Nombre Archivo Foto')
    notes = fields.Char(string='Observaciones Técnicas')

    @api.depends('scheme_design_id', 'scheme_design_id.line_ids')
    def _compute_glass_summary(self):
        for rec in self:
            if not rec.scheme_design_id:
                rec.glass_summary = ''
                continue
            glass_names = []
            for sl in rec.scheme_design_id.line_ids:
                ctype = getattr(sl, 'component_type', '') or ''
                pname = sl.product_id.name if sl.product_id else ''
                if ctype == 'glass' or 'vidrio' in pname.lower() or 'glass' in pname.lower() or 'dvh' in pname.lower():
                    if pname and pname not in glass_names:
                        glass_names.append(pname)
            rec.glass_summary = ', '.join(glass_names[:2]) if glass_names else '-'

    @api.depends(
        'width_top', 'width_mid', 'width_bot',
        'height_left', 'height_mid', 'height_right',
        'clearance_w', 'clearance_h',
        'quoted_width', 'quoted_height',
        'measurement_id.tolerance_pct',
    )
    def _compute_dimensions(self):
        for rec in self:
            w_vals = [v for v in (rec.width_top, rec.width_mid, rec.width_bot) if v and v > 0]
            h_vals = [v for v in (rec.height_left, rec.height_mid, rec.height_right) if v and v > 0]

            if w_vals:
                min_w = min(w_vals)
                diff_w = max(w_vals) - min_w
                fin_w = max(0.0, min_w - (rec.clearance_w or 0.0))
            else:
                min_w = diff_w = fin_w = 0.0

            if h_vals:
                min_h = min(h_vals)
                diff_h = max(h_vals) - min_h
                fin_h = max(0.0, min_h - (rec.clearance_h or 0.0))
            else:
                min_h = diff_h = fin_h = 0.0

            rec.min_width = min_w
            rec.min_height = min_h
            rec.plumb_diff_w = diff_w
            rec.plumb_diff_h = diff_h
            rec.final_width = fin_w
            rec.final_height = fin_h

            quoted_area = (rec.quoted_width or 0.0) * (rec.quoted_height or 0.0)
            final_area = fin_w * fin_h
            if quoted_area > 0 and final_area > 0:
                pct = ((final_area - quoted_area) / quoted_area) * 100.0
            else:
                pct = 0.0
            rec.area_diff_pct = round(pct, 2)

            tol = rec.measurement_id.tolerance_pct if rec.measurement_id else 5.0
            rec.exceeds_tolerance = bool(final_area > 0 and quoted_area > 0 and abs(pct) > tol)
