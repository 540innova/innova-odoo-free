# -*- coding: utf-8 -*-
from odoo import api, fields, models


class InnovaExpressMetric(models.Model):
    _name = 'innova.express.metric'
    _description = 'Métrica de Adopción y Curva de Aprendizaje INNOVA'
    _order = 'create_date desc, id desc'

    user_id = fields.Many2one('res.users', string='Usuario', default=lambda self: self.env.user, required=True)
    ux_mode = fields.Selection(
        selection=[
            ('express', 'Express'),
            ('standard', 'Estándar'),
            ('expert', 'Experto'),
        ],
        string='Modo UX',
        default='express',
        required=True,
    )
    event_type = fields.Selection(
        selection=[
            ('tour_completed', 'Tour 60s Completado'),
            ('quote_timed', 'Cotización Cronometrada'),
            ('mode_switch', 'Cambio de Modo UX'),
        ],
        string='Evento',
        required=True,
    )
    duration_seconds = fields.Float(string='Duración (seg)', default=0.0)
    notes = fields.Char(string='Detalle')

    @api.model
    def log_ux_event(self, event_type, duration_seconds=0.0, notes=''):
        user = self.env.user
        rec = self.create({
            'user_id': user.id,
            'ux_mode': user.ux_experience_mode or 'express',
            'event_type': event_type,
            'duration_seconds': float(duration_seconds or 0.0),
            'notes': notes or '',
        })
        return {'ok': True, 'id': rec.id}

    @api.model
    def get_adoption_summary(self):
        tours_done = self.search_count([('event_type', '=', 'tour_completed')])
        timed = self.search([('event_type', '=', 'quote_timed'), ('duration_seconds', '>', 0)], limit=50)
        avg_sec = round(sum(timed.mapped('duration_seconds')) / len(timed), 1) if timed else 0.0
        return {
            'tours_completed': tours_done,
            'avg_quote_seconds': avg_sec,
        }
