# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import re
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class InnovaShopfloorStation(models.Model):
    _name = 'innova.shopfloor.station'
    _description = 'Estación de Trabajo Kiosco MES de Planta'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Secuencia', default=10)
    name = fields.Char(string='Nombre Estación', required=True)
    code = fields.Char(string='Código Corto', required=True)
    station_stage = fields.Selection([
        ('cutting', 'Corte de Perfiles / Vidrio'),
        ('machining', 'Mecanizado CNC'),
        ('assembly', 'Armado y Ensamble'),
        ('glazing', 'Línea DVH y Acristalamiento'),
        ('packing', 'Control de Calidad y Embalaje'),
    ], string='Etapa Productiva', required=True, default='cutting')
    workcenter_id = fields.Many2one(
        'mrp.workcenter',
        string='Centro de Trabajo MRP',
        ondelete='set null',
    )
    active_operator_id = fields.Many2one(
        'hr.employee',
        string='Operario Activo en Turno',
        ondelete='set null',
    )
    color = fields.Integer(string='Color', default=4)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company', string='Empresa', default=lambda self: self.env.company, index=True)

    @api.model
    def get_kiosk_dashboard_data(self, station_id=False):
        stations = self.search([], order='sequence asc, id asc')
        if not stations:
            return {'stations': [], 'employees': [], 'workorders': [], 'breakages': [], 'kpis': {}}

        active_st = self.browse(int(station_id)) if station_id else stations[0]
        if not active_st.exists():
            active_st = stations[0]

        employees = self.env['hr.employee'].search([], limit=100, order='name asc')
        wo_domain = [('state', 'in', ('ready', 'progress', 'pending'))]
        if active_st.workcenter_id:
            wo_domain.append(('workcenter_id', '=', active_st.workcenter_id.id))
        workorders = self.env['mrp.workorder'].search(wo_domain, limit=25, order='id asc')

        today_str = fields.Date.to_string(fields.Date.context_today(self))
        done_today = self.env['innova.shopfloor.scan.log'].search_count([
            ('station_id', '=', active_st.id),
            ('action_type', '=', 'done'),
            ('create_date', '>=', f'{today_str} 00:00:00'),
        ])
        open_breakages = self.env['innova.shopfloor.breakage.ticket'].search([
            ('state', '=', 'urgent_recut'),
        ], limit=15, order='id desc')

        wo_list = []
        for wo in workorders:
            mo = wo.production_id
            scheme = getattr(mo, 'scheme_design_id', False)
            wo_list.append({
                'id': wo.id,
                'name': wo.name,
                'mo_id': mo.id,
                'mo_name': mo.name,
                'product_name': mo.product_id.display_name,
                'state': wo.state,
                'duration_expected': round(float(wo.duration_expected or 0.0), 1),
                'duration': round(float(wo.duration or 0.0), 1),
                'scheme_id': scheme.id if scheme else False,
                'scheme_name': scheme.name if scheme else mo.product_id.name,
                'width_mm': float(scheme.width_std if scheme else 0.0),
                'height_mm': float(scheme.height_std if scheme else 0.0),
                'serie_name': scheme.serie_id.name if (scheme and scheme.serie_id) else '-',
                'color_name': scheme.innova_color_id.name if (scheme and scheme.innova_color_id) else '-',
            })

        return {
            'stations': [{
                'id': s.id,
                'name': s.name,
                'code': s.code,
                'station_stage': s.station_stage,
                'active_operator_id': s.active_operator_id.id if s.active_operator_id else False,
            } for s in stations],
            'active_station': {
                'id': active_st.id,
                'name': active_st.name,
                'code': active_st.code,
                'station_stage': active_st.station_stage,
                'active_operator_id': active_st.active_operator_id.id if active_st.active_operator_id else False,
            },
            'employees': [{'id': e.id, 'name': e.name} for e in employees],
            'workorders': wo_list,
            'breakages': [{
                'id': b.id,
                'name': b.name,
                'mo_name': b.production_id.name,
                'product_name': b.product_id.display_name,
                'category': b.breakage_category,
                'dims': f"{b.width_mm:.0f}x{b.height_mm:.0f}" if b.width_mm else '-',
            } for b in open_breakages],
            'kpis': {
                'done_today': done_today,
                'pending_queue': len(wo_list),
                'urgent_breakages': len(open_breakages),
            },
        }

    @api.model
    def kiosk_scan_qr_and_resolve(self, station_id, qr_code, operator_id=False):
        """Parse QR payloads like MO:WH/MO/00012|WO:45|ITEM:V-01 or direct MO/WO/Scheme references."""
        station = self.browse(int(station_id))
        if operator_id:
            station.active_operator_id = int(operator_id)

        raw = (qr_code or '').strip()
        if not raw:
            return {'error': _('Escanee o ingrese un código QR válido.')}

        mo = self.env['mrp.production']
        wo = self.env['mrp.workorder']
        scheme = self.env['product.scheme.design']

        # Structured QR format: MO:xxx|WO:123|ITEM:V-01
        mo_match = re.search(r'MO:([^|]+)', raw, re.IGNORECASE)
        wo_match = re.search(r'WO:(\d+)', raw, re.IGNORECASE)

        if wo_match:
            wo = self.env['mrp.workorder'].browse(int(wo_match.group(1))).exists()
            if wo:
                mo = wo.production_id

        if not mo and mo_match:
            mo = self.env['mrp.production'].search([('name', '=', mo_match.group(1).strip())], limit=1)

        if not mo:
            mo = self.env['mrp.production'].search(['|', ('name', 'ilike', raw), ('origin', 'ilike', raw)], limit=1)

        if mo and not wo:
            dom = [('production_id', '=', mo.id), ('state', 'in', ('ready', 'progress', 'pending'))]
            if station.workcenter_id:
                st_wo = self.env['mrp.workorder'].search(dom + [('workcenter_id', '=', station.workcenter_id.id)], limit=1)
                wo = st_wo or self.env['mrp.workorder'].search(dom, limit=1)
            else:
                wo = self.env['mrp.workorder'].search(dom, limit=1)

        if mo:
            scheme = getattr(mo, 'scheme_design_id', False)
        if not scheme:
            scheme = self.env['product.scheme.design'].search(['|', ('code', '=', raw), ('name', 'ilike', raw)], limit=1)

        if not mo and not scheme:
            return {'error': _('No se encontró Orden de Fabricación ni Diseño Técnico para el código: %s') % raw}

        components = []
        if mo:
            for mv in mo.move_raw_ids:
                components.append({
                    'product_id': mv.product_id.id,
                    'name': mv.product_id.display_name,
                    'qty': mv.product_uom_qty,
                    'uom': mv.product_uom.name,
                })

        return {
            'ok': True,
            'scanned_qr': raw,
            'mo_id': mo.id if mo else False,
            'mo_name': mo.name if mo else '-',
            'wo_id': wo.id if wo else False,
            'wo_name': wo.name if wo else _('Operación General Estación'),
            'wo_state': wo.state if wo else 'ready',
            'scheme_id': scheme.id if scheme else False,
            'scheme_name': scheme.name if scheme else (mo.product_id.display_name if mo else '-'),
            'width_mm': float(scheme.width_std if scheme else 0.0),
            'height_mm': float(scheme.height_std if scheme else 0.0),
            'serie_name': scheme.serie_id.name if (scheme and scheme.serie_id) else '-',
            'color_name': scheme.innova_color_id.name if (scheme and scheme.innova_color_id) else '-',
            'svg': str(scheme.technical_svg) if (scheme and scheme.technical_svg) else '',
            'components': components,
        }

    @api.model
    def kiosk_register_action(self, station_id, action_type, scanned_qr, mo_id=False, wo_id=False, scheme_id=False, operator_id=False, duration_minutes=0.0):
        station = self.browse(int(station_id))
        wo = self.env['mrp.workorder'].browse(int(wo_id)).exists() if wo_id else self.env['mrp.workorder']
        mo = self.env['mrp.production'].browse(int(mo_id)).exists() if mo_id else (wo.production_id if wo else self.env['mrp.production'])

        if action_type == 'start' and wo and wo.state in ('ready', 'pending'):
            wo.button_start()
        elif action_type == 'pause' and wo and wo.state == 'progress':
            wo.button_pending()
        elif action_type == 'done' and wo:
            if wo.state in ('ready', 'pending'):
                wo.button_start()
            if wo.state == 'progress':
                wo.button_finish()

        log = self.env['innova.shopfloor.scan.log'].create({
            'station_id': station.id,
            'operator_id': int(operator_id) if operator_id else (station.active_operator_id.id if station.active_operator_id else False),
            'scanned_qr_code': scanned_qr or (mo.name if mo else 'MANUAL'),
            'production_id': mo.id if mo else False,
            'workorder_id': wo.id if wo else False,
            'scheme_design_id': int(scheme_id) if scheme_id else False,
            'action_type': action_type,
            'duration_minutes': float(duration_minutes or 0.0),
        })
        return {'ok': True, 'log_name': log.name, 'wo_state': wo.state if wo else 'done'}


class InnovaShopfloorScanLog(models.Model):
    _name = 'innova.shopfloor.scan.log'
    _description = 'Bitácora de Escaneo QR y Tiempos Reales MES'
    _order = 'id desc'

    name = fields.Char(
        string='Código Registro MES',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('Nuevo'),
    )
    station_id = fields.Many2one('innova.shopfloor.station', string='Estación', required=True)
    operator_id = fields.Many2one('hr.employee', string='Operario')
    scanned_qr_code = fields.Char(string='Código QR Escaneado', required=True)
    production_id = fields.Many2one('mrp.production', string='Orden de Fabricación')
    workorder_id = fields.Many2one('mrp.workorder', string='Orden de Trabajo')
    scheme_design_id = fields.Many2one('product.scheme.design', string='Diseño Técnico')
    action_type = fields.Selection([
        ('start', 'Inicio Operación'),
        ('pause', 'Pausa'),
        ('done', 'Etapa Completada'),
        ('breakage', 'Rotura Urgente'),
    ], string='Evento MES', required=True, default='start')
    duration_minutes = fields.Float(string='Duración Real (min)', digits=(10, 2))
    notes = fields.Text(string='Observaciones')
    company_id = fields.Many2one('res.company', string='Empresa', default=lambda self: self.env.company, index=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('Nuevo')) == _('Nuevo'):
                vals['name'] = self.env['ir.sequence'].next_by_code('innova.shopfloor.scan.log') or _('MES-00001')
        return super().create(vals_list)


class InnovaShopfloorBreakageTicket(models.Model):
    _name = 'innova.shopfloor.breakage.ticket'
    _description = 'Ticket de Rotura Urgente y Re-Corte en Planta'
    _inherit = ['mail.thread']
    _order = 'id desc'

    name = fields.Char(
        string='Ticket Rotura',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('Nuevo'),
    )
    station_id = fields.Many2one('innova.shopfloor.station', string='Estación Origen')
    operator_id = fields.Many2one('hr.employee', string='Operario que Reporta')
    production_id = fields.Many2one('mrp.production', string='Orden de Fabricación Afectada', required=True)
    scheme_design_id = fields.Many2one('product.scheme.design', string='Diseño / Abertura')
    breakage_category = fields.Selection([
        ('glass', 'Rotura de Vidrio / Termopanel DVH'),
        ('profile', 'Perfil Dañado / Error de Corte'),
        ('hardware', 'Herraje / Accesorio Defectuoso'),
    ], string='Tipo de Incidencia', required=True, default='glass')
    product_id = fields.Many2one('product.product', string='Componente a Reponer', required=True)
    width_mm = fields.Float(string='Ancho Corte (mm)', default=0.0)
    height_mm = fields.Float(string='Alto Corte (mm)', default=0.0)
    quantity = fields.Float(string='Cantidad a Reponer', default=1.0)
    cause = fields.Selection([
        ('handling', 'Manipulación en Planta'),
        ('cutting_error', 'Error de Corte / Mecanizado'),
        ('tempering_defect', 'Defecto Templado / Material'),
        ('other', 'Otro Motivo'),
    ], string='Causa Raíz', default='handling')
    state = fields.Selection([
        ('urgent_recut', 'En Re-Corte / Reposición Urgente'),
        ('replenished', 'Repuesto en Estación'),
    ], string='Estado', default='urgent_recut', tracking=True)
    replenishment_picking_id = fields.Many2one('stock.picking', string='Movimiento Reposición Urgente', readonly=True)
    notes = fields.Text(string='Detalle de Rotura')
    company_id = fields.Many2one('res.company', string='Empresa', default=lambda self: self.env.company, index=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('Nuevo')) == _('Nuevo'):
                vals['name'] = self.env['ir.sequence'].next_by_code('innova.shopfloor.breakage.ticket') or _('ROT-0001')
        return super().create(vals_list)

    def action_trigger_urgent_recut(self):
        """Trigger immediate urgent replenishment move, MO alert, and 2D glass nesting job if glass."""
        for rec in self:
            mo = rec.production_id
            # 1. Create urgent internal stock picking for component replenishment
            picking_type = self.env['stock.picking.type'].search([('code', '=', 'internal')], limit=1)
            if not picking_type:
                picking_type = self.env['stock.picking.type'].search([], limit=1)

            if picking_type and not rec.replenishment_picking_id:
                src_loc = picking_type.default_location_src_id or self.env.ref('stock.stock_location_stock')
                dst_loc = mo.location_src_id or picking_type.default_location_dest_id or src_loc
                picking = self.env['stock.picking'].create({
                    'picking_type_id': picking_type.id,
                    'location_id': src_loc.id,
                    'location_dest_id': dst_loc.id,
                    'origin': f"URGENTE-{rec.name} ({mo.name})",
                    'priority': '1',
                    'move_ids': [(0, 0, {
                        'name': f"[RE-CORTE URGENTE] {rec.product_id.display_name}",
                        'product_id': rec.product_id.id,
                        'product_uom_qty': max(1.0, float(rec.quantity or 1.0)),
                        'product_uom': rec.product_id.uom_id.id,
                        'location_id': src_loc.id,
                        'location_dest_id': dst_loc.id,
                    })],
                })
                rec.replenishment_picking_id = picking.id

            # 2. If glass breakage and innova.glass.nesting.job exists, queue urgent glass cut
            if rec.breakage_category == 'glass' and 'innova.glass.nesting.job' in self.env:
                NestingJob = self.env['innova.glass.nesting.job']
                job_vals = {
                    'name': f"RE-CORTE URGENTE {rec.name} - {mo.name}",
                }
                valid_vals = {k: v for k, v in job_vals.items() if k in NestingJob._fields}
                if valid_vals:
                    NestingJob.create(valid_vals)

            # 3. Log MES breakage event and alert Manufacturing Order chatter
            self.env['innova.shopfloor.scan.log'].create({
                'station_id': rec.station_id.id if rec.station_id else self.env['innova.shopfloor.station'].search([], limit=1).id,
                'operator_id': rec.operator_id.id if rec.operator_id else False,
                'scanned_qr_code': f"ROT:{rec.name}|MO:{mo.name}",
                'production_id': mo.id,
                'scheme_design_id': rec.scheme_design_id.id if rec.scheme_design_id else False,
                'action_type': 'breakage',
                'notes': f"Rotura urgente reportada: {rec.product_id.display_name} ({rec.width_mm:.0f}x{rec.height_mm:.0f} mm)",
            })
            mo.message_post(
                body=_(
                    "<b>[ALERTA MES PLANTA — ROTURA URGENTE %s]</b><br/>"
                    "Estación: %s | Componente: <b>%s</b> (%s × %s mm, Cant: %s) | Causa: %s"
                ) % (
                    rec.name,
                    rec.station_id.name if rec.station_id else '-',
                    rec.product_id.display_name,
                    rec.width_mm,
                    rec.height_mm,
                    rec.quantity,
                    rec.cause,
                )
            )

    def action_mark_replenished(self):
        self.write({'state': 'replenished'})

    @api.model
    def kiosk_create_urgent_breakage(self, payload):
        ticket = self.create({
            'station_id': int(payload['station_id']) if payload.get('station_id') else False,
            'operator_id': int(payload['operator_id']) if payload.get('operator_id') else False,
            'production_id': int(payload['production_id']),
            'scheme_design_id': int(payload['scheme_design_id']) if payload.get('scheme_design_id') else False,
            'breakage_category': payload.get('breakage_category') or 'glass',
            'product_id': int(payload['product_id']),
            'width_mm': float(payload.get('width_mm') or 0.0),
            'height_mm': float(payload.get('height_mm') or 0.0),
            'quantity': float(payload.get('quantity') or 1.0),
            'cause': payload.get('cause') or 'handling',
            'notes': payload.get('notes') or '',
        })
        ticket.action_trigger_urgent_recut()
        return {'ok': True, 'ticket_name': ticket.name}
