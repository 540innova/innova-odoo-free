# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ResUsers(models.Model):
    _inherit = 'res.users'

    ux_experience_mode = fields.Selection(
        selection=[
            ('express', 'Modo Express (Simplificado)'),
            ('standard', 'Modo Estándar (Comercial)'),
            ('expert', 'Modo Experto (Ingeniería Total)'),
        ],
        string='Nivel de Interfaz INNOVA',
        default='express',
        required=True,
    )

    ux_role = fields.Selection(
        selection=[
            ('sales', 'Vendedor / Medidor en Obra'),
            ('engineering', 'Ingeniero / Calculista'),
            ('shopfloor', 'Jefe de Planta / Taller'),
            ('management', 'Gerencia / Dirección'),
        ],
        string='Rol de Espacio de Trabajo INNOVA',
        default='sales',
        required=True,
    )

    @property
    def SELF_READABLE_FIELDS(self):
        return super().SELF_READABLE_FIELDS + ['ux_experience_mode', 'ux_role']

    @property
    def SELF_WRITEABLE_FIELDS(self):
        return super().SELF_WRITEABLE_FIELDS + ['ux_experience_mode', 'ux_role']

    @api.model
    def get_my_ux_mode(self):
        user = self.env.user
        tier_cfg = user.company_id.sudo().get_innova_tier_config()
        allowed_modes = tier_cfg['allowed_modes']
        current_mode = user.ux_experience_mode or 'express'
        # Si el plan bajó de nivel, degradar visualmente al máximo permitido sin perder datos
        effective_mode = current_mode if current_mode in allowed_modes else allowed_modes[-1]
        return {
            'mode': effective_mode,
            'role': user.ux_role or 'sales',
            'user_id': user.id,
            'tier': tier_cfg['tier'],
            'tier_label': tier_cfg['label'],
            'tier_badge': tier_cfg['badge'],
            'allowed_modes': allowed_modes,
            'allowed_roles': tier_cfg['allowed_roles'],
            'features': tier_cfg['features'],
            'upgrade_hint': tier_cfg['upgrade_hint'],
        }

    @api.model
    def set_my_ux_mode(self, mode):
        valid_modes = ('express', 'standard', 'expert')
        if mode not in valid_modes:
            raise ValidationError(f"Modo UX no válido: {mode}. Use: {', '.join(valid_modes)}")
        tier_cfg = self.env.user.company_id.sudo().get_innova_tier_config()
        if mode not in tier_cfg['allowed_modes']:
            raise ValidationError(
                f"El modo '{mode}' requiere un plan superior a {tier_cfg['label']}. {tier_cfg['upgrade_hint']}"
            )
        self.env.user.sudo().write({'ux_experience_mode': mode})
        return {'ok': True, 'mode': mode, 'tier': tier_cfg['tier']}

    @api.model
    def set_my_ux_role(self, role):
        valid_roles = ('sales', 'engineering', 'shopfloor', 'management')
        if role not in valid_roles:
            raise ValidationError(f"Rol UX no válido: {role}. Use: {', '.join(valid_roles)}")
        tier_cfg = self.env.user.company_id.sudo().get_innova_tier_config()
        if role not in tier_cfg['allowed_roles']:
            raise ValidationError(
                f"El rol '{role}' no está incluido en {tier_cfg['label']}. {tier_cfg['upgrade_hint']}"
            )
        self.env.user.sudo().write({'ux_role': role})
        return {'ok': True, 'role': role}

    @api.model
    def _resolve_mobile_action_tag(self):
        act = self.env['ir.actions.client'].sudo().search(
            [('tag', 'ilike', 'mobile_quotation')], limit=1
        )
        return act.tag if act else 'innova_mobile_quotation.studio'

    @api.model
    def get_launchpad_payload(self, role_override=None):
        user = self.env.user
        tier_cfg = user.company_id.sudo().get_innova_tier_config()
        allowed_roles = tier_cfg['allowed_roles']
        req_role = role_override or user.ux_role or 'sales'
        role = req_role if req_role in allowed_roles else allowed_roles[0]
        mode = self.get_my_ux_mode()['mode']
        mobile_tag = self._resolve_mobile_action_tag()

        SaleOrder = self.env['sale.order'].sudo()
        draft_count = SaleOrder.search_count([('state', 'in', ('draft', 'sent'))])
        confirmed_count = SaleOrder.search_count([('state', '=', 'sale')])
        preset_count = self.env['innova.express.preset'].sudo().search_count([('active', '=', True)])

        has_scheme = 'product.scheme.design' in self.env
        has_mrp = 'mrp.production' in self.env

        cards_by_role = {
            'sales': [
                {
                    'key': 'new_quote',
                    'title': 'Nueva Cotización Express',
                    'subtitle': 'Cotiza en obra en 3 pasos con planos y WhatsApp',
                    'icon': 'fa-bolt',
                    'color': 'primary',
                    'action_type': 'client',
                    'tag': mobile_tag,
                },
                {
                    'key': 'my_quotes',
                    'title': 'Mis Cotizaciones',
                    'subtitle': f'{draft_count} borradores / enviadas pendientes',
                    'icon': 'fa-file-text-o',
                    'color': 'success',
                    'action_type': 'window',
                    'res_model': 'sale.order',
                    'domain': [('state', 'in', ('draft', 'sent'))],
                },
                {
                    'key': 'presets',
                    'title': 'Presets de Obra (1 Clic)',
                    'subtitle': f'{preset_count} plantillas rápidas listas para usar',
                    'icon': 'fa-sliders',
                    'color': 'info',
                    'action_type': 'window',
                    'res_model': 'innova.express.preset',
                    'domain': [],
                },
            ],
            'engineering': [
                {
                    'key': 'eng_quote',
                    'title': 'Cotizador Modo Ingeniería',
                    'subtitle': 'Acceso directo a multicelda, CAD 3D y hoja de corte',
                    'icon': 'fa-cube',
                    'color': 'dark',
                    'action_type': 'client',
                    'tag': mobile_tag,
                },
                {
                    'key': 'schemes',
                    'title': 'Diseños de Ingeniería',
                    'subtitle': 'Catálogo maestro de tipologías y cálculos Ix / Ee',
                    'icon': 'fa-cogs',
                    'color': 'primary',
                    'action_type': 'window',
                    'res_model': 'product.scheme.design' if has_scheme else 'sale.order',
                    'domain': [],
                },
                {
                    'key': 'presets_eng',
                    'title': 'Presets Express',
                    'subtitle': 'Configura estándares técnicos para vendedores',
                    'icon': 'fa-sliders',
                    'color': 'info',
                    'action_type': 'window',
                    'res_model': 'innova.express.preset',
                    'domain': [],
                },
            ],
            'shopfloor': [
                {
                    'key': 'mrp_orders',
                    'title': 'Órdenes de Producción',
                    'subtitle': 'Fabricación, cortes y seguimiento en taller',
                    'icon': 'fa-industry',
                    'color': 'warning',
                    'action_type': 'window',
                    'res_model': 'mrp.production' if has_mrp else 'sale.order',
                    'domain': [] if has_mrp else [('state', '=', 'sale')],
                },
                {
                    'key': 'confirmed_sales',
                    'title': 'Pedidos Confirmados',
                    'subtitle': f'{confirmed_count} pedidos aprobados para planta',
                    'icon': 'fa-check-square-o',
                    'color': 'success',
                    'action_type': 'window',
                    'res_model': 'sale.order',
                    'domain': [('state', '=', 'sale')],
                },
                {
                    'key': 'quick_measure',
                    'title': 'Verificación en Obra',
                    'subtitle': 'Consulta rápida de medidas y planos 2D',
                    'icon': 'fa-mobile',
                    'color': 'primary',
                    'action_type': 'client',
                    'tag': mobile_tag,
                },
            ],
            'management': [
                {
                    'key': 'kpi_quotes',
                    'title': 'Cotizaciones Activas',
                    'subtitle': f'{draft_count} propuestas en seguimiento comercial',
                    'icon': 'fa-line-chart',
                    'color': 'primary',
                    'action_type': 'window',
                    'res_model': 'sale.order',
                    'domain': [('state', 'in', ('draft', 'sent'))],
                },
                {
                    'key': 'kpi_confirmed',
                    'title': 'Ventas Confirmadas',
                    'subtitle': f'{confirmed_count} pedidos cerrados en sistema',
                    'icon': 'fa-trophy',
                    'color': 'success',
                    'action_type': 'window',
                    'res_model': 'sale.order',
                    'domain': [('state', '=', 'sale')],
                },
                {
                    'key': 'mgr_quote',
                    'title': 'Cotizador Móvil',
                    'subtitle': 'Simulación rápida de precios y márgenes',
                    'icon': 'fa-bolt',
                    'color': 'dark',
                    'action_type': 'client',
                    'tag': mobile_tag,
                },
            ],
        }

        return {
            'user_name': user.name,
            'role': role,
            'mode': mode,
            'tier': tier_cfg['tier'],
            'tier_label': tier_cfg['label'],
            'allowed_roles': allowed_roles,
            'upgrade_hint': tier_cfg['upgrade_hint'],
            'kpis': {
                'draft_count': draft_count,
                'confirmed_count': confirmed_count,
                'preset_count': preset_count,
            },
            'cards': cards_by_role.get(role, cards_by_role['sales']),
        }
