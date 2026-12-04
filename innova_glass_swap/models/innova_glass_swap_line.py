# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)

from odoo import models, fields, api


class InnovaGlassSwapLine(models.TransientModel):
    _name = 'innova.glass.swap.line'
    _description = 'Línea de Sustitución de Vidrios'

    wizard_id = fields.Many2one(
        'innova.glass.swap.wizard',
        string='Asistente',
        required=True,
        ondelete='cascade',
    )
    selected = fields.Boolean(
        string='Aplicar',
        default=True,
    )
    scheme_id = fields.Many2one(
        'product.scheme.design',
        string='Esquema',
        help='Diseño al que pertenece este vidrio. Permite agrupar y filtrar.',
    )
    scheme_name = fields.Char(
        related='scheme_id.name',
        string='Esquema (nombre)',
        store=False,
    )
    is_compound_scheme = fields.Boolean(
        string='Compuesto',
        compute='_compute_scheme_context',
        help='Indica si el diseño corresponde a una ventana compuesta modular.',
    )
    scheme_color_name = fields.Char(
        string='Color Perfil',
        compute='_compute_scheme_context',
        help='Acabado o color del perfil configurado en el diseño.',
    )
    current_glass_id = fields.Many2one(
        'product.product',
        string='Vidrio actual',
        required=True,
    )
    new_glass_id = fields.Many2one(
        'product.product',
        string='Vidrio nuevo',
        domain="[('id', 'in', available_glass_ids)]",
    )
    available_glass_ids = fields.Many2many(
        'product.product',
        related='wizard_id.available_glass_ids',
        readonly=True,
    )
    new_thickness_mm = fields.Float(
        string='Espesor (mm)',
        default=4.0,
    )
    affected_count = fields.Integer(
        string='Elementos afectados',
        compute='_compute_affected_count',
    )

    @api.depends('scheme_id')
    def _compute_scheme_context(self):
        wizard_helper = self.env['innova.glass.swap.wizard']
        for line in self:
            sc = line.scheme_id
            line.is_compound_scheme = wizard_helper._is_compound_scheme(sc) if sc else False
            color_name = ''
            if sc and 'innova_color_id' in sc._fields and getattr(sc, 'innova_color_id', False):
                color_name = sc.innova_color_id.name or ''
            line.scheme_color_name = color_name

    @api.depends('scheme_id', 'current_glass_id', 'selected')
    def _compute_affected_count(self):
        wizard_helper = self.env['innova.glass.swap.wizard']
        for line in self:
            count = 0
            if line.scheme_id and line.current_glass_id:
                glass_lines = wizard_helper._get_glass_lines(line.scheme_id).filtered(
                    lambda l: l.product_id == line.current_glass_id
                )
                count = len(glass_lines)
                if count == 0 and wizard_helper._is_compound_scheme(line.scheme_id):
                    cells = wizard_helper._get_compound_glass_cells(line.scheme_id, line.current_glass_id)
                    count = len(cells)
            line.affected_count = count

    @api.onchange('new_glass_id')
    def _onchange_new_glass_id(self):
        if self.new_glass_id:
            self.new_thickness_mm = self.env['innova.glass.swap.wizard']._extract_thickness_from_product(
                self.new_glass_id
            )
