# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import math
from odoo import api, fields, models, _
from odoo.addons.innova_pro_enterprise.models.product_scheme import _innova_eval_math


class InnovaMachiningRule(models.Model):
    _name = 'innova.machining.rule'
    _description = 'Regla Paramétrica de Mecanizado / Destaje (540 Innova)'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Secuencia', default=10)
    name = fields.Char(string='Operación de Mecanizado', required=True)
    code = fields.Char(string='Código Operación', required=True, index=True)
    active = fields.Boolean(default=True)

    machining_type = fields.Selection([
        ('lock_mortise', 'Caja de Cerradura / Cremona'),
        ('drain_slot', 'Ranura de Desagüe'),
        ('notch_cut', 'Destaje / Escote de Encuentro'),
        ('hinge_pocket', 'Cajeado de Bisagra'),
        ('handle_drill', 'Perforación Manilla / Picaporte'),
        ('cnc_pocket', 'Cajera / Coliso Especial CNC'),
    ], string='Tipo de Mecanizado', default='lock_mortise', required=True)

    opening_type_filter = fields.Selection([
        ('all', 'Todas las Aperturas'),
        ('corrediza', 'Corrediza'),
        ('batiente', 'Batiente / Puerta / Oscilobatiente'),
        ('proyectante', 'Proyectante / Banderola'),
        ('guillotina', 'Guillotina'),
        ('fijo', 'Paño Fijo'),
    ], string='Aplica a Apertura', default='all', required=True)

    target_profile_role = fields.Selection([
        ('frame_bottom', 'Marco Inferior (Riel / Umbral)'),
        ('frame_jamb', 'Jamba Lateral de Marco'),
        ('sash_vert', 'Parante Lateral / Central de Hoja'),
        ('sash_horiz', 'Zócalo / Cabezal de Hoja'),
    ], string='Perfil Destino', default='sash_vert', required=True)

    serie_id = fields.Many2one(
        'product.serie',
        string='Serie Específica (Opcional)',
        help='Si se deja vacío, aplica a todas las series compatibles con el tipo de apertura.',
    )
    piece_id = fields.Many2one(
        'innova.piece',
        string='Pieza Específica (Opcional)',
    )

    x_coord_formulas = fields.Char(
        string='Fórmulas Coordenada X desde Izquierda (mm)',
        required=True,
        default='1050',
        help='Una o varias fórmulas AST separadas por coma (,). Variables: L (largo pieza), W (ancho vano), H (alto vano), O (traslape), FC (luz NPT). Ej: 100, L - 100',
    )
    y_offset_mm = fields.Float(string='Eje Y desde Cara Ref. (mm)', default=18.5, digits=(8, 1))
    machining_length_mm = fields.Float(string='Largo Ranura / Destaje (mm)', default=25.0, digits=(8, 1))
    machining_width_mm = fields.Float(string='Ancho / Diámetro (mm)', default=8.0, digits=(8, 1))
    machining_depth_mm = fields.Float(string='Profundidad (mm, 0=Pasante)', default=0.0, digits=(8, 1))
    tool_diameter_mm = fields.Float(string='Fresa / Broca (mm)', default=8.0, digits=(6, 1))

    instruction_template = fields.Char(
        string='Plantilla Instrucción Operario',
        default='{name}: X = {x} mm desde extremo izq. (Y = {y} mm · {h}×{w}×{d} mm · Fresa Ø{tool} mm)',
    )

    def _matches_scheme_line(self, scheme, s_line):
        self.ensure_one()
        if self.serie_id and scheme.serie_id != self.serie_id:
            return False
        o_type = scheme.opening_type or 'fijo'
        if self.opening_type_filter != 'all' and self.opening_type_filter != o_type:
            return False
        if self.piece_id and s_line.piece_id != self.piece_id:
            return False

        pname = (
            (s_line.piece_id.name if s_line.piece_id else '')
            or getattr(s_line, 'component_name', '')
            or (s_line.product_id.name if s_line.product_id else '')
        ).lower()

        role = self.target_profile_role
        if role == 'frame_bottom':
            return any(k in pname for k in ('inferior', 'riel', 'umbral', 'marco perimetral horizontal'))
        if role == 'frame_jamb':
            return 'jamba' in pname or ('marco' in pname and 'vertical' in pname)
        if role == 'sash_vert':
            return any(k in pname for k in ('parante', 'pierna', 'traslapo', 'encuentro', 'vertical hoja'))
        if role == 'sash_horiz':
            return any(k in pname for k in ('zócalo', 'zocalo', 'cabezal hoja', 'horizontal hoja'))
        return False

    def _evaluate_coordinates_for_line(self, scheme, s_line):
        """Evaluate AST formulas in x_coord_formulas and return list of resolved coordinate dicts."""
        self.ensure_one()
        L = round(max(float(s_line.cut_width or 0.0), float(s_line.cut_height or 0.0)), 1)
        if L <= 0.0:
            return []
        W = float(scheme.width_std or 1200.0)
        H = float(scheme.height_std or 1200.0)
        serie = scheme.serie_id
        O_val = float(serie.overlap_mm if serie else 25.0)
        FC_val = float(serie.floor_clearance_mm if serie else 8.0)

        ctx = {
            'L': L, 'l': L,
            'W': W, 'w': W, 'A': W,
            'H': H, 'h': H,
            'O': O_val, 'FC': FC_val,
            'math': math,
        }

        piece_label = (
            (s_line.piece_id.name if s_line.piece_id else '')
            or getattr(s_line, 'component_name', '')
            or (s_line.product_id.name if s_line.product_id else 'Perfil')
        )
        prof_code = (s_line.product_id.default_code or f"MAT-{s_line.product_id.id}") if s_line.product_id else 'STD'

        results = []
        raw_exprs = [e.strip() for e in (self.x_coord_formulas or '').split(',') if e.strip()]
        for expr in raw_exprs:
            try:
                x_val = round(float(_innova_eval_math(expr, ctx)), 1)
            except Exception:
                continue
            if x_val < 0.0 or x_val > L:
                continue

            depth_txt = f"{self.machining_depth_mm:.1f}" if self.machining_depth_mm > 0 else "Pasante"
            summary = f"X = {x_val:.1f} mm · Y = {self.y_offset_mm:.1f} mm · {self.machining_length_mm:.0f}×{self.machining_width_mm:.0f} mm (Prof: {depth_txt})"
            tpl = self.instruction_template or '{name}: X = {x} mm (Y = {y} mm)'
            note_txt = tpl.format(
                name=self.name,
                x=f"{x_val:.1f}",
                y=f"{self.y_offset_mm:.1f}",
                L=f"{L:.1f}",
                w=f"{self.machining_width_mm:.1f}",
                h=f"{self.machining_length_mm:.1f}",
                d=depth_txt,
                tool=f"{self.tool_diameter_mm:.1f}",
            )
            results.append({
                'rule_id': self.id,
                'piece_name': piece_label,
                'profile_code': prof_code,
                'piece_length_mm': L,
                'machining_type': self.machining_type,
                'x_position_mm': x_val,
                'y_offset_mm': self.y_offset_mm,
                'slot_length_mm': self.machining_length_mm,
                'slot_width_mm': self.machining_width_mm,
                'depth_mm': self.machining_depth_mm,
                'tool_diameter_mm': self.tool_diameter_mm,
                'coordinate_summary': summary,
                'operator_instruction': note_txt,
            })
        return results

    @api.model
    def _ensure_default_machining_rules(self):
        """Idempotently seed 6 standard fenestration workshop machining rules."""
        rules = [
            (
                10, 'Caja de Cerradura / Cremona Central (1050 mm NPT)', 'LOCK_BOX',
                'lock_mortise', 'batiente', 'sash_vert',
                '1050', 18.5, 165.0, 16.0, 22.0, 8.0,
                '{name}: Fresar caja a X = {x} mm desde base (Eje Y = {y} mm · {h}×{w}×{d} mm · Fresa Ø{tool} mm)',
            ),
            (
                20, 'Ranuras de Desagüe Inferior (100 mm de cada extremo)', 'DRAIN_SLOTS',
                'drain_slot', 'all', 'frame_bottom',
                '100, L - 100', 12.0, 25.0, 5.0, 0.0, 5.0,
                '{name}: Coliso de drenaje a X = {x} mm de extremo izq. (Y = {y} mm · Ranura {h}×{w} mm · Fresa Ø{tool} mm)',
            ),
            (
                30, 'Destaje de Traslape Superior e Inferior (25 mm)', 'MEETING_NOTCH',
                'notch_cut', 'corrediza', 'sash_vert',
                '0, L - 25', 14.0, 25.0, 12.0, 15.0, 10.0,
                '{name}: Destaje de encuentro en extremo X = {x} mm (Largo {h} mm × Ancho {w} mm × Prof {d} mm)',
            ),
            (
                40, 'Cajeado de Bisagras (150 mm de extremos)', 'HINGE_POCKETS',
                'hinge_pocket', 'batiente', 'frame_jamb',
                '150, L - 150', 16.0, 85.0, 14.0, 4.0, 8.0,
                '{name}: Cajeado de bisagra a X = {x} mm desde base (Eje Y = {y} mm · {h}×{w}×{d} mm)',
            ),
            (
                50, 'Perforación de Cierre / Picaporte Corrediza (H / 2)', 'SLIDE_LATCH',
                'handle_drill', 'corrediza', 'sash_vert',
                'L / 2', 17.5, 110.0, 14.0, 0.0, 8.0,
                '{name}: Troquel / fresado de cierre al centro X = {x} mm (Y = {y} mm · {h}×{w} mm)',
            ),
            (
                60, 'Coliso de Brazo Proyectante (220 mm de extremos)', 'PROJ_ARM_SLOT',
                'cnc_pocket', 'proyectante', 'frame_jamb',
                '220, L - 220', 15.0, 45.0, 10.0, 12.0, 8.0,
                '{name}: Fijación brazo proyectante a X = {x} mm (Y = {y} mm · {h}×{w}×{d} mm)',
            ),
        ]
        for (
            seq, name, code, mtype, ofilt, role, xform, yoff, mlen, mwid, mdep, tdia, tpl
        ) in rules:
            if not self.search([('code', '=', code)], limit=1):
                self.create({
                    'sequence': seq,
                    'name': name,
                    'code': code,
                    'machining_type': mtype,
                    'opening_type_filter': ofilt,
                    'target_profile_role': role,
                    'x_coord_formulas': xform,
                    'y_offset_mm': yoff,
                    'machining_length_mm': mlen,
                    'machining_width_mm': mwid,
                    'machining_depth_mm': mdep,
                    'tool_diameter_mm': tdia,
                    'instruction_template': tpl,
                })
        return True
