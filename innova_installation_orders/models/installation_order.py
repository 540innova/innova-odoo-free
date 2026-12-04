# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError, ValidationError


class InnovaInstallationOrder(models.Model):
    _name = 'innova.installation.order'
    _description = 'Orden de Instalación en Obra'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(
        string='Referencia',
        required=True,
        copy=False,
        readonly=True,
        default='Nuevo',
        index=True,
    )
    sale_order_id = fields.Many2one(
        'sale.order',
        string='Pedido / Obra',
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
    site_address = fields.Char(string='Dirección de Obra / Frente', tracking=True)

    team_id = fields.Many2one('innova.installation.team', string='Cuadrilla Asignada', tracking=True)
    leader_id = fields.Many2one('res.users', string='Responsable en Obra', tracking=True)
    picking_ids = fields.Many2many(
        'stock.picking',
        'innova_installation_picking_rel',
        'installation_id',
        'picking_id',
        string='Albaranes de Despacho',
        domain="[('sale_id', '=', sale_order_id)]",
    )

    scheduled_start = fields.Datetime(string='Inicio Programado', tracking=True)
    scheduled_end = fields.Datetime(string='Fin Programado', tracking=True)
    actual_start = fields.Datetime(string='Inicio Real', readonly=True, tracking=True)
    actual_end = fields.Datetime(string='Fin Real', readonly=True, tracking=True)

    line_ids = fields.One2many(
        'innova.installation.order.line',
        'order_id',
        string='Aberturas a Instalar',
        copy=True,
    )
    incident_ids = fields.One2many(
        'innova.installation.incident',
        'installation_id',
        string='Incidencias en Sitio',
    )

    # Métricas de avance e incidencias
    total_qty = fields.Float(string='Total Aberturas', compute='_compute_progress_metrics', store=True)
    installed_qty = fields.Float(string='Instaladas', compute='_compute_progress_metrics', store=True)
    pending_qty = fields.Float(string='Pendientes', compute='_compute_progress_metrics', store=True)
    progress_pct = fields.Float(string='Avance (%)', compute='_compute_progress_metrics', store=True, digits=(5, 1))

    incident_count = fields.Integer(string='Total Incidencias', compute='_compute_incident_metrics', store=True)
    blocking_incident_count = fields.Integer(
        string='Incidencias Críticas/Altas Abiertas',
        compute='_compute_incident_metrics',
        store=True,
    )

    # Acta y Firma Digital
    signed_by = fields.Char(string='Recibido / Firmado Por', tracking=True)
    signed_role = fields.Selection([
        ('client', 'Cliente / Propietario'),
        ('architect', 'Arquitecto / Director de Obra'),
        ('site_manager', 'Residente / Jefe de Obra'),
        ('inspector', 'Fiscal / Supervisor'),
    ], string='Cargo del Receptor', default='client', tracking=True)
    signed_on = fields.Datetime(string='Fecha y Hora de Firma', readonly=True, tracking=True)
    client_signature = fields.Binary(string='Firma Digital de Conformidad', attachment=True)
    client_rating = fields.Selection([
        ('5', '5 - Excelente'),
        ('4', '4 - Muy Bueno'),
        ('3', '3 - Aceptable'),
        ('2', '2 - Regular'),
        ('1', '1 - Deficiente'),
    ], string='Calificación del Servicio', default='5')
    closing_notes = fields.Text(string='Observaciones del Acta de Entrega')

    state = fields.Selection([
        ('draft', 'Borrador'),
        ('scheduled', 'Programada'),
        ('in_progress', 'En Instalación'),
        ('partial', 'Entrega Parcial'),
        ('completed', 'Instalada / Por Firmar'),
        ('signed', 'Acta Firmada'),
        ('cancelled', 'Cancelada'),
    ], string='Estado', default='draft', required=True, tracking=True, index=True)

    @api.onchange('team_id')
    def _onchange_team_id(self):
        if self.team_id and self.team_id.leader_id:
            self.leader_id = self.team_id.leader_id

    @api.onchange('sale_order_id')
    def _onchange_sale_order_id(self):
        if self.sale_order_id:
            self.company_id = self.sale_order_id.company_id
            shipping = self.sale_order_id.partner_shipping_id or self.sale_order_id.partner_id
            if shipping:
                parts = [p for p in [shipping.street, shipping.street2, shipping.city] if p]
                self.site_address = ', '.join(parts)

    @api.depends('line_ids.qty_ordered', 'line_ids.qty_installed', 'line_ids.qty_pending')
    def _compute_progress_metrics(self):
        for rec in self:
            tot = sum(rec.line_ids.mapped('qty_ordered'))
            inst = sum(rec.line_ids.mapped('qty_installed'))
            pend = sum(rec.line_ids.mapped('qty_pending'))
            rec.total_qty = tot
            rec.installed_qty = inst
            rec.pending_qty = pend
            rec.progress_pct = round((inst / tot) * 100.0, 1) if tot > 0 else 0.0

    @api.depends('incident_ids', 'incident_ids.state', 'incident_ids.severity')
    def _compute_incident_metrics(self):
        for rec in self:
            rec.incident_count = len(rec.incident_ids)
            blocking = rec.incident_ids.filtered(
                lambda i: i.state in ('open', 'in_progress') and i.severity in ('high', 'critical')
            )
            rec.blocking_incident_count = len(blocking)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nuevo') == 'Nuevo':
                vals['name'] = self.env['ir.sequence'].next_by_code('innova.installation.order') or 'INST-NEW'
        return super().create(vals_list)

    def action_load_from_sale_order(self):
        """Populate installation lines from sale.order lines, prioritizing approved site measurements."""
        MeasLine = self.env['innova.site.measurement.line']
        for rec in self:
            if rec.state not in ('draft', 'scheduled'):
                raise UserError(_('Solo se pueden cargar aberturas en estado Borrador o Programada.'))
            if not rec.sale_order_id:
                raise UserError(_('Debe seleccionar un Pedido / Obra primero.'))

            scheme_lines = rec.sale_order_id.order_line.filtered(lambda l: l.innova_scheme_id)
            if not scheme_lines:
                raise UserError(_('El pedido seleccionado no tiene líneas con Diseños de Ingeniería (product.scheme.design).'))

            existing_sl = rec.line_ids.mapped('sale_line_id')
            seq = len(rec.line_ids) + 1
            vals_list = []
            for sl in scheme_lines:
                if sl in existing_sl:
                    continue
                scheme = sl.innova_scheme_id
                # Check if there is an approved/applied site measurement line for this sale_line or scheme
                m_line = MeasLine.search([
                    ('sale_line_id', '=', sl.id),
                    ('measurement_id.state', 'in', ('approved', 'applied')),
                ], order='id desc', limit=1)
                if not m_line and scheme.last_measurement_line_id:
                    m_line = scheme.last_measurement_line_id

                if m_line and m_line.final_width > 0 and m_line.final_height > 0:
                    w_val = m_line.final_width
                    h_val = m_line.final_height
                    pos_code = m_line.position_code or scheme.code or f"POS-{seq:02d}"
                else:
                    w_val = sl.innova_width or scheme.width_std or 0.0
                    h_val = sl.innova_height or scheme.height_std or 0.0
                    pos_code = scheme.code or f"POS-{seq:02d}"

                vals_list.append({
                    'order_id': rec.id,
                    'sequence': seq * 10,
                    'position_code': pos_code,
                    'sale_line_id': sl.id,
                    'scheme_design_id': scheme.id,
                    'width_mm': w_val,
                    'height_mm': h_val,
                    'qty_ordered': sl.product_uom_qty or 1.0,
                    'qty_delivered': sl.qty_delivered or 0.0,
                    'qty_installed': 0.0,
                })
                seq += 1
            if vals_list:
                self.env['innova.installation.order.line'].create(vals_list)

    def action_schedule(self):
        for rec in self:
            if not rec.line_ids:
                rec.action_load_from_sale_order()
            vals = {'state': 'scheduled'}
            if not rec.scheduled_start:
                vals['scheduled_start'] = fields.Datetime.now()
            rec.write(vals)

    def action_start(self):
        for rec in self:
            if not rec.line_ids:
                rec.action_load_from_sale_order()
            rec.write({
                'state': 'in_progress',
                'actual_start': rec.actual_start or fields.Datetime.now(),
            })

    def action_mark_all_installed(self):
        """Helper for crew leader to mark all ordered units as installed and complete technical checklists."""
        for rec in self:
            if rec.state in ('signed', 'cancelled'):
                raise UserError(_('No se puede modificar una orden firmada o cancelada.'))
            for line in rec.line_ids:
                line.write({
                    'qty_installed': line.qty_ordered,
                    'plumb_level_ok': True,
                    'anchoring_ok': True,
                    'sealing_ok': True,
                    'glazing_ok': True,
                    'hardware_adjusted': True,
                    'cleaning_ok': True,
                })

    def action_register_partial_delivery(self):
        for rec in self:
            if rec.installed_qty <= 0:
                raise UserError(_('Registre al menos una abertura instalada antes de marcar Entrega Parcial.'))
            rec.write({
                'state': 'partial',
                'actual_start': rec.actual_start or fields.Datetime.now(),
            })
            rec.message_post(
                body=_('Entrega parcial registrada: %s de %s aberturas instaladas (%.1f%%).')
                % (rec.installed_qty, rec.total_qty, rec.progress_pct)
            )

    def action_complete_installation(self):
        for rec in self:
            if not rec.line_ids:
                raise UserError(_('No existen aberturas en la orden de instalación.'))
            if rec.pending_qty > 0:
                raise UserError(
                    _('Aún quedan %s abertura(s) pendientes de instalar. Use "Registrar Entrega Parcial" o complete las cantidades instaladas.')
                    % rec.pending_qty
                )
            incomplete_chk = rec.line_ids.filtered(lambda l: not l.checklist_complete)
            if incomplete_chk:
                raise UserError(
                    _('Complete el checklist técnico de calidad en todas las aberturas antes de finalizar: %s')
                    % ', '.join(incomplete_chk.mapped('position_code'))
                )
            rec.write({
                'state': 'completed',
                'actual_start': rec.actual_start or fields.Datetime.now(),
                'actual_end': fields.Datetime.now(),
            })

    def action_sign_and_close(self):
        for rec in self:
            if rec.state not in ('partial', 'completed'):
                raise UserError(_('La orden debe estar en estado "Entrega Parcial" o "Instalada / Por Firmar" para firmar el acta.'))
            if rec.blocking_incident_count > 0:
                raise UserError(
                    _('No se puede firmar y cerrar el acta mientras existan %s incidencia(s) de severidad Alta o Crítica sin resolver.')
                    % rec.blocking_incident_count
                )
            if not (rec.signed_by or '').strip():
                raise UserError(_('Debe indicar el nombre de la persona que recibe y firma el acta en obra.'))
            if not rec.client_signature:
                raise UserError(_('Debe capturar la firma digital de conformidad antes de cerrar el acta.'))

            now_dt = fields.Datetime.now()
            rec.write({
                'state': 'signed',
                'signed_on': now_dt,
                'actual_end': rec.actual_end or now_dt,
            })
            rec.message_post(
                body=_('Acta de Entrega firmada por %s (Avance: %.1f%%).') % (rec.signed_by, rec.progress_pct)
            )

    def action_open_new_incident(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Reportar Incidencia en Obra'),
            'res_model': 'innova.installation.incident',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_installation_id': self.id,
                'default_assigned_to_id': self.leader_id.id if self.leader_id else self.env.user.id,
            },
        }

    def action_view_incidents(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Incidencias de la Instalación'),
            'res_model': 'innova.installation.incident',
            'view_mode': 'tree,form',
            'domain': [('installation_id', '=', self.id)],
            'context': {'default_installation_id': self.id},
        }

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reset_draft(self):
        for rec in self:
            if rec.state == 'signed':
                raise UserError(_('No se puede reabrir a Borrador un acta ya firmada.'))
            rec.write({'state': 'draft'})


class InnovaInstallationOrderLine(models.Model):
    _name = 'innova.installation.order.line'
    _description = 'Línea de Abertura en Orden de Instalación'
    _order = 'sequence, id'

    order_id = fields.Many2one(
        'innova.installation.order',
        string='Orden de Instalación',
        required=True,
        ondelete='cascade',
        index=True,
    )
    sequence = fields.Integer(string='Sec.', default=10)
    position_code = fields.Char(string='Posición', required=True, default='V-01')

    sale_line_id = fields.Many2one('sale.order.line', string='Línea de Pedido', ondelete='set null')
    scheme_design_id = fields.Many2one('product.scheme.design', string='Diseño de Ingeniería', ondelete='set null')
    serie_id = fields.Many2one('product.serie', string='Serie', related='scheme_design_id.serie_id', readonly=True)
    color_id = fields.Many2one('innova.color', string='Color', related='scheme_design_id.innova_color_id', readonly=True)

    width_mm = fields.Float(string='Ancho (mm)')
    height_mm = fields.Float(string='Alto (mm)')

    qty_ordered = fields.Float(string='Contratada', default=1.0, required=True)
    qty_delivered = fields.Float(string='Despachada', default=0.0)
    qty_installed = fields.Float(string='Instalada', default=0.0)
    qty_pending = fields.Float(string='Pendiente', compute='_compute_line_status', store=True)

    # Checklist técnico de calidad en obra
    plumb_level_ok = fields.Boolean(string='Nivel / Plomo', default=False)
    anchoring_ok = fields.Boolean(string='Fijación / Anclaje', default=False)
    sealing_ok = fields.Boolean(string='Sellado Perimetral', default=False)
    glazing_ok = fields.Boolean(string='Acristalado / Burletes', default=False)
    hardware_adjusted = fields.Boolean(string='Herrajes Regulados', default=False)
    cleaning_ok = fields.Boolean(string='Limpieza / Film', default=False)
    checklist_complete = fields.Boolean(string='Checklist OK', compute='_compute_line_status', store=True)

    line_state = fields.Selection([
        ('pending', 'Pendiente'),
        ('partial', 'Parcial'),
        ('installed', 'Instalada'),
        ('incident', 'Con Incidencia'),
    ], string='Estado Posición', compute='_compute_line_status', store=True, readonly=False)

    photo_installed = fields.Binary(string='Foto Abertura Instalada', attachment=True)
    photo_installed_filename = fields.Char(string='Nombre Foto')
    notes = fields.Char(string='Observaciones')

    @api.constrains('qty_ordered', 'qty_installed')
    def _check_quantities(self):
        for rec in self:
            if rec.qty_ordered < 0 or rec.qty_installed < 0:
                raise ValidationError(_('Las cantidades no pueden ser negativas.'))
            if rec.qty_installed > rec.qty_ordered:
                raise ValidationError(
                    _('La cantidad instalada (%.2f) no puede superar la cantidad contratada (%.2f) en %s.')
                    % (rec.qty_installed, rec.qty_ordered, rec.position_code)
                )

    @api.depends(
        'qty_ordered', 'qty_installed',
        'plumb_level_ok', 'anchoring_ok', 'sealing_ok',
        'glazing_ok', 'hardware_adjusted', 'cleaning_ok',
    )
    def _compute_line_status(self):
        for rec in self:
            pend = max(0.0, (rec.qty_ordered or 0.0) - (rec.qty_installed or 0.0))
            rec.qty_pending = pend
            chk = all([
                rec.plumb_level_ok,
                rec.anchoring_ok,
                rec.sealing_ok,
                rec.glazing_ok,
                rec.hardware_adjusted,
                rec.cleaning_ok,
            ])
            rec.checklist_complete = chk
            if rec.qty_ordered > 0 and rec.qty_installed >= rec.qty_ordered:
                rec.line_state = 'installed'
            elif rec.qty_installed > 0:
                rec.line_state = 'partial'
            else:
                rec.line_state = 'pending'

    def action_check_all_items(self):
        for rec in self:
            rec.write({
                'plumb_level_ok': True,
                'anchoring_ok': True,
                'sealing_ok': True,
                'glazing_ok': True,
                'hardware_adjusted': True,
                'cleaning_ok': True,
            })

    def name_get(self):
        res = []
        for rec in self:
            dname = rec.scheme_design_id.name if rec.scheme_design_id else ''
            label = f"[{rec.position_code}] {dname}".strip()
            res.append((rec.id, label))
        return res
