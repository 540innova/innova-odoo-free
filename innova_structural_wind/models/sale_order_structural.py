# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from markupsafe import Markup
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from .structural_physics import innova_calc_required_inertia, innova_calc_wind_pressure


class SaleOrderStructuralInherit(models.Model):
    _inherit = 'sale.order'

    default_building_height_m = fields.Float(
        string='Altura Edificio / Obra (m)',
        default=6.0,
        digits=(6, 1),
    )
    default_wind_speed_kmh = fields.Float(
        string='Velocidad Viento (km/h)',
        default=110.0,
        digits=(6, 1),
    )
    default_terrain_exposure = fields.Selection([
        ('urban', 'Urbano (Ce = 0.85)'),
        ('suburban', 'Suburbano (Ce = 1.00)'),
        ('open_coastal', 'Expuesto / Torre Alta (Ce = 1.25)'),
    ], string='Exposición Terreno', default='suburban')
    default_deflection_limit_ratio = fields.Selection([
        ('200', 'L / 200 (Vidrio Simple)'),
        ('300', 'L / 300 (DVH / Laminado / Fachada)'),
    ], string='Criterio Flecha', default='200')

    structural_fail_count = fields.Integer(
        string='Líneas con Alerta Estructural',
        compute='_compute_structural_summary',
    )
    structural_alert_banner = fields.Html(
        string='Estado Estructural de Obra',
        compute='_compute_structural_summary',
        sanitize=False,
    )

    @api.depends(
        'order_line',
        'order_line.innova_scheme_id',
        'order_line.structural_status',
        'order_line.required_ix_cm4',
        'order_line.provided_ix_cm4',
    )
    def _compute_structural_summary(self):
        for order in self:
            eng_lines = order.order_line.filtered(lambda l: l.innova_scheme_id)
            fails = eng_lines.filtered(lambda l: l.structural_status == 'fail')
            order.structural_fail_count = len(fails)
            if not eng_lines:
                order.structural_alert_banner = False
            elif fails:
                items_txt = ', '.join(
                    f"{l.innova_item_code or l.innova_scheme_id.name} (Ix={l.provided_ix_cm4:.1f} < Ireq={l.required_ix_cm4:.1f} cm⁴)"
                    for l in fails[:4]
                )
                order.structural_alert_banner = Markup(
                    f'<div class="alert alert-danger mb-0" role="alert">'
                    f'<strong><i class="fa fa-exclamation-triangle me-1"/> ALERTA ESTRUCTURAL (SEMÁFORO ROJO):</strong> '
                    f'{len(fails)} posición(es) exceden la flecha admisible bajo carga de viento: <b>{items_txt}</b>.'
                    f'</div>'
                )
            else:
                order.structural_alert_banner = Markup(
                    '<div class="alert alert-success mb-0" role="status">'
                    '<strong><i class="fa fa-check-circle me-1"/> Verificación Estructural OK (Semáforo Verde):</strong> '
                    'Todos los perfiles cumplen con la inercia Ix requerida frente a presión de viento.'
                    '</div>'
                )

    def action_apply_wind_to_all_lines(self):
        for order in self:
            for line in order.order_line.filtered(lambda l: l.innova_scheme_id):
                line.write({
                    'building_height_m': order.default_building_height_m,
                    'deflection_limit_ratio': order.default_deflection_limit_ratio,
                })
                line.innova_scheme_id.sudo().write({
                    'wind_calc_mode': 'by_height',
                    'building_height_m': order.default_building_height_m,
                    'basic_wind_speed_kmh': order.default_wind_speed_kmh,
                    'terrain_exposure': order.default_terrain_exposure,
                    'deflection_limit_ratio': order.default_deflection_limit_ratio,
                })
        return True

    def action_confirm(self):
        block_param = self.env['ir.config_parameter'].sudo().get_param(
            'innova_structural_wind.block_quotation_on_structural_fail', 'False'
        )
        if str(block_param).lower() in ('true', '1', 'yes'):
            for order in self:
                if order.structural_fail_count > 0:
                    raise UserError(
                        _('No se puede confirmar el pedido "%s": existen %s línea(s) con Alerta Estructural (Semáforo Rojo) donde la inercia Ix es menor a Ireq.')
                        % (order.name, order.structural_fail_count)
                    )
        return super().action_confirm()


class SaleOrderLineStructuralInherit(models.Model):
    _inherit = 'sale.order.line'

    building_height_m = fields.Float(
        string='Altura (m)',
        default=6.0,
        digits=(6, 1),
    )
    deflection_limit_ratio = fields.Selection([
        ('200', 'L/200'),
        ('300', 'L/300'),
    ], string='Flecha Máx.', default='200')

    wind_pressure_pa = fields.Float(
        string='Viento q (Pa)',
        compute='_compute_line_structural_metrics',
        digits=(10, 1),
    )
    required_ix_cm4 = fields.Float(
        string='Ireq (cm⁴)',
        compute='_compute_line_structural_metrics',
        digits=(10, 2),
    )
    provided_ix_cm4 = fields.Float(
        string='Ix Prov. (cm⁴)',
        compute='_compute_line_structural_metrics',
        digits=(10, 2),
    )
    structural_status = fields.Selection([
        ('ok', 'Verde (OK)'),
        ('warning', 'Ámbar (Límite)'),
        ('fail', 'Rojo (Excede)'),
    ], string='Semáforo', compute='_compute_line_structural_metrics')

    @api.onchange('order_id')
    def _onchange_order_id_wind_defaults(self):
        if self.order_id:
            self.building_height_m = self.order_id.default_building_height_m or 6.0
            self.deflection_limit_ratio = self.order_id.default_deflection_limit_ratio or '200'

    @api.depends(
        'innova_scheme_id',
        'innova_scheme_id.provided_ix_cm4',
        'innova_scheme_id.material_type',
        'innova_scheme_id.leaf_count',
        'innova_width',
        'innova_height',
        'building_height_m',
        'deflection_limit_ratio',
        'order_id.default_wind_speed_kmh',
        'order_id.default_terrain_exposure',
    )
    def _compute_line_structural_metrics(self):
        for line in self:
            sc = line.innova_scheme_id
            if not sc:
                line.wind_pressure_pa = 0.0
                line.required_ix_cm4 = 0.0
                line.provided_ix_cm4 = 0.0
                line.structural_status = 'ok'
                continue

            v_kmh = line.order_id.default_wind_speed_kmh if line.order_id else (sc.basic_wind_speed_kmh or 110.0)
            exp = line.order_id.default_terrain_exposure if line.order_id else (sc.terrain_exposure or 'suburban')
            q_pa, _q_kgm2 = innova_calc_wind_pressure(line.building_height_m or 6.0, v_kmh, exp)

            w_mm = float(line.innova_width or sc.width_std or 1200.0)
            h_mm = float(line.innova_height or sc.height_std or 1200.0)
            if 0 < w_mm < 25.0:
                w_mm *= 1000.0
            if 0 < h_mm < 25.0:
                h_mm *= 1000.0

            leaves = max(1, int(sc.leaf_count or 1))
            trib_w = w_mm / leaves if leaves > 1 else w_mm * 0.5
            ix_prov = float(sc.provided_ix_cm4 or 18.5)
            ratio_int = int(line.deflection_limit_ratio or '200')

            res = innova_calc_required_inertia(
                wind_pressure_pa=q_pa,
                span_mm=h_mm,
                tributary_width_mm=trib_w,
                material_type=sc.material_type or 'aluminio',
                deflection_ratio=ratio_int,
                provided_ix_cm4=ix_prov,
            )
            line.wind_pressure_pa = q_pa
            line.required_ix_cm4 = res['required_ix_cm4']
            line.provided_ix_cm4 = ix_prov
            line.structural_status = res['status']


class ResConfigSettingsStructuralInherit(models.TransientModel):
    _inherit = 'res.config.settings'

    innova_block_quotation_on_structural_fail = fields.Boolean(
        string='Bloquear Confirmación de Venta ante Alerta Estructural (Semáforo Rojo)',
        config_parameter='innova_structural_wind.block_quotation_on_structural_fail',
        help='Impide confirmar Pedidos de Venta si alguna abertura presenta Ix < Ireq bajo carga de viento.',
    )
