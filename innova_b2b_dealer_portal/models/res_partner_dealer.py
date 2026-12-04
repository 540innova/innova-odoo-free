# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models


class ResPartnerInnovaB2bDealer(models.Model):
    _inherit = 'res.partner'

    is_innova_b2b_dealer = fields.Boolean(
        string='Distribuidor Autorizado Portal B2B 540',
        default=False,
        help='Habilita a este contacto/empresa para diseñar y cotizar aberturas en /my/carpentry-configurator.',
    )
    dealer_discount_percent = fields.Float(
        string='Descuento Mayorista Fábrica (%)',
        default=15.0,
        digits=(10, 2),
        help='Porcentaje de descuento otorgado por fábrica sobre el precio base sugerido.',
    )
    dealer_retail_markup_percent = fields.Float(
        string='Margen Comercial Sugerido Cliente Final (%)',
        default=35.0,
        digits=(10, 2),
        help='Margen aplicado sobre el costo neto fábrica para calcular el precio al cliente final en cotizaciones marca blanca.',
    )
    dealer_brand_name = fields.Char(
        string='Nombre Comercial / Marca Blanca',
        help='Razón social o marca del distribuidor que aparecerá en el encabezado de sus cotizaciones PDF.',
    )
    dealer_brand_logo = fields.Binary(
        string='Logotipo Marca Blanca',
        attachment=True,
    )
    dealer_brand_primary_color = fields.Char(
        string='Color Corporativo HEX',
        default='#0f172a',
    )
    dealer_terms_text = fields.Text(
        string='Condiciones Comerciales Marca Blanca',
        default='Validez de oferta: 15 días calendario. Tiempo de entrega estimado: 10 días hábiles tras aprobación técnica.',
    )
