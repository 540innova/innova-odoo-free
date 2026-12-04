# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models


class ProductSerieThermalAcoustic(models.Model):
    _inherit = 'product.serie'

    uf_frame_w_m2k = fields.Float(
        string='Transmitancia Térmica Marco Uf (W/m²K)',
        default=2.40,
        digits=(10, 2),
        help='Transmitancia térmica del perfil de marco/hoja según ISO 10077-2 (Ej: Aluminio sin RPT=5.7, Aluminio RPT=2.2, PVC=1.3, Madera=1.4).',
    )
    frame_projected_width_mm = fields.Float(
        string='Ancho Visto Proyectado Marco+Hoja (mm)',
        default=75.0,
        digits=(10, 1),
        help='Ancho perimetral proyectado del marco y hoja utilizado para calcular el área Af (m²).',
    )
    frame_rw_db = fields.Float(
        string='Atenuación Acústica Marco Rw (dB)',
        default=34.0,
        digits=(10, 1),
        help='Índice ponderado de reducción acústica del sistema de perfilería y juntas (ISO 717-1).',
    )


class InnovaDvhCompositionThermalAcoustic(models.Model):
    _inherit = 'innova.dvh.composition'

    ug_glass_w_m2k = fields.Float(
        string='Transmitancia Central Vidrio Ug (W/m²K)',
        default=2.70,
        digits=(10, 2),
        help='Transmitancia térmica central del termopanel según EN 673 (Ej: DVH Aire=2.70, DVH Argón Low-E=1.10).',
    )
    solar_factor_g = fields.Float(
        string='Factor Solar g / SHGC',
        default=0.62,
        digits=(10, 2),
        help='Fracción de radiación solar incidente transmitida a través del acristalamiento (0.00 a 1.00).',
    )
    visible_transmittance_tv = fields.Float(
        string='Transmisión Luminosa Tv',
        default=0.78,
        digits=(10, 2),
    )
    spacer_psi_w_mk = fields.Float(
        string='Transmitancia Lineal Intercalario Ψ (W/mK)',
        default=0.060,
        digits=(10, 3),
        help='Puente térmico lineal del perfil separador DVH (Aluminio=0.080, Warm-Edge=0.040, Super Spacer=0.032).',
    )
    glass_rw_db = fields.Float(
        string='Atenuación Acústica Vidrio Rw (dB)',
        default=32.0,
        digits=(10, 1),
    )
    rw_c_db = fields.Float(
        string='Término Adaptación Espectral C (dB)',
        default=-1.0,
        digits=(10, 1),
    )
    rw_ctr_db = fields.Float(
        string='Término Adaptación Tráfico Ctr (dB)',
        default=-4.0,
        digits=(10, 1),
    )


class ProductTemplateThermalAcoustic(models.Model):
    _inherit = 'product.template'

    ug_glass_w_m2k = fields.Float(
        string='Transmitancia Térmica Vidrio Ug (W/m²K)',
        default=5.70,
        digits=(10, 2),
    )
    solar_factor_g = fields.Float(
        string='Factor Solar g / SHGC',
        default=0.82,
        digits=(10, 2),
    )
    visible_transmittance_tv = fields.Float(
        string='Transmisión Luminosa Tv',
        default=0.88,
        digits=(10, 2),
    )
    glass_rw_db = fields.Float(
        string='Índice Acústico Vidrio Rw (dB)',
        default=29.0,
        digits=(10, 1),
    )
