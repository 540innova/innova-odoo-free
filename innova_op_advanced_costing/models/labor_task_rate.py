# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models


class InnovaLaborTaskRate(models.Model):
    _name = 'innova.labor.task.rate'
    _description = 'Tarifa y Tiempo Estándar de Mano de Obra por Tarea (OP 2.1 P1–P10)'
    _order = 'sequence asc, code asc, id asc'

    sequence = fields.Integer(string='Secuencia', default=10)
    code = fields.Char(string='Código Tarea', required=True, index=True)
    name = fields.Char(string='Descripción de Operación', required=True)
    active = fields.Boolean(default=True)

    task_category = fields.Selection([
        ('p1_cut_profile', 'P1 — Corte de Perfiles (por Corte)'),
        ('p2_machine_only', 'P2 — Mecanizado / Destaje (por Operación)'),
        ('p3_hardware_install', 'P3 — Colocación de Herrajes / Accesorios (por Unidad)'),
        ('p4_glass_glaze', 'P4 — Corte y Acristalado de Vidrios / Paneles (por m²)'),
        ('p5_gasket_felpa', 'P5 — Colocación de Burletes y Felpas (por Metro)'),
        ('p6_glazing_bead', 'P6 — Corte y Colocación de Contravidrios (por Metro)'),
        ('p9_qc_dispatch', 'P9 — Armado, Control de Calidad y Despacho (por Abertura)'),
        ('p10_site_install', 'P10 — Colocación e Instalación en Obra (por m²)'),
    ], string='Rubro OP 2.1', default='p1_cut_profile', required=True)

    weight_band = fields.Selection([
        ('all', 'Todos los Pesos'),
        ('light', 'Liviano (< 0.35 kg/m)'),
        ('medium', 'Mediano (0.35 – 0.75 kg/m)'),
        ('heavy', 'Pesado (> 0.75 kg/m)'),
    ], string='Rango Peso Perfil', default='all', required=True)

    joint_filter = fields.Selection([
        ('all', 'Todos los Cortes'),
        ('straight_90', 'Corte Recto (90°)'),
        ('miter_45', 'Corte Inglete (45°)'),
    ], string='Tipo de Corte', default='all', required=True)

    standard_minutes = fields.Float(string='Tiempo Estándar (min)', default=2.5, required=True, digits=(8, 2))
    cost_per_minute = fields.Float(string='Costo Mano Obra / Minuto', default=0.60, required=True, digits=(8, 3))
    unit_task_cost = fields.Float(
        string='Costo por Unidad de Tarea',
        compute='_compute_unit_task_cost',
        store=True,
        digits=(10, 3),
    )

    @api.depends('standard_minutes', 'cost_per_minute')
    def _compute_unit_task_cost(self):
        for rec in self:
            rec.unit_task_cost = round(float(rec.standard_minutes or 0.0) * float(rec.cost_per_minute or 0.0), 3)

    @api.model
    def _ensure_default_labor_tasks(self):
        """Idempotently seed standard OP 2.1 P1-P10 labor tasks and minute rates."""
        tasks = [
            (10, 'P1-R-LIV', 'P1 Corte Recto 90° Perfil Liviano (< 0.35 kg/m)', 'p1_cut_profile', 'light', 'straight_90', 2.0, 0.60),
            (15, 'P1-R-MED', 'P1 Corte Recto 90° Perfil Mediano (0.35–0.75 kg/m)', 'p1_cut_profile', 'medium', 'straight_90', 2.5, 0.60),
            (20, 'P1-R-PES', 'P1 Corte Recto 90° Perfil Pesado (> 0.75 kg/m)', 'p1_cut_profile', 'heavy', 'straight_90', 3.0, 0.60),
            (25, 'P1-I-ALL', 'P1 Corte Inglete 45° Perfiles (Todos los Pesos)', 'p1_cut_profile', 'all', 'miter_45', 3.5, 0.60),
            (30, 'P2-MEC', 'P2 Mecanizado / Troquelado / Destaje por Pieza', 'p2_machine_only', 'all', 'all', 3.0, 0.65),
            (40, 'P3-HERR', 'P3 Mecanizado y Colocación de Herraje / Accesorio', 'p3_hardware_install', 'all', 'all', 4.5, 0.60),
            (50, 'P4-VID', 'P4 Corte, Limpieza y Acristalado de Vidrio (m²)', 'p4_glass_glaze', 'all', 'all', 12.0, 0.60),
            (60, 'P5-BURL', 'P5 Colocación de Burletes y Felpas (m)', 'p5_gasket_felpa', 'all', 'all', 0.8, 0.55),
            (70, 'P6-JUNQ', 'P6 Corte y Colocación de Contravidrios (m)', 'p6_glazing_bead', 'all', 'all', 1.2, 0.55),
            (80, 'P9-ARM', 'P9 Ensamble Final, Control de Calidad y Despacho (Ud)', 'p9_qc_dispatch', 'all', 'all', 25.0, 0.65),
            (90, 'P10-INST', 'P10 Colocación y Sellado en Obra (m²)', 'p10_site_install', 'all', 'all', 18.0, 0.70),
        ]
        for seq, code, name, cat, wband, jfilt, mins, cmin in tasks:
            if not self.search([('code', '=', code)], limit=1):
                self.create({
                    'sequence': seq,
                    'code': code,
                    'name': name,
                    'task_category': cat,
                    'weight_band': wband,
                    'joint_filter': jfilt,
                    'standard_minutes': mins,
                    'cost_per_minute': cmin,
                })
        return True
