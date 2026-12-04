# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models


class InnovaPropertyCascadeRule(models.Model):
    _name = 'innova.property.cascade.rule'
    _description = 'Regla Matricial de Cascada de Propiedades (Doble Condicionamiento OP 2.1)'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Prioridad', default=10)
    name = fields.Char(string='Nombre de Regla en Cascada', required=True)
    code = fields.Char(string='Código Regla', required=True, index=True)
    active = fields.Boolean(default=True)

    # Context Conditions (Columns B in OP 2.1)
    serie_id = fields.Many2one(
        'product.serie',
        string='Serie Específica (Opcional)',
        help='Si se deja vacío, aplica a todas las series compatibles con las condiciones.',
    )
    opening_type_filter = fields.Selection([
        ('all', 'Todas las Aperturas'),
        ('corrediza', 'Corrediza'),
        ('batiente', 'Batiente / Puerta / Oscilobatiente'),
        ('proyectante', 'Proyectante / Banderola'),
        ('guillotina', 'Guillotina'),
        ('fijo', 'Paño Fijo'),
    ], string='Tipo de Apertura', default='all', required=True)

    threshold_filter = fields.Selection([
        ('all', 'Todos (Ventana y Puerta)'),
        ('with_threshold', 'Con Umbral (Tipo Ventana)'),
        ('without_threshold', 'Sin Umbral (Tipo Puerta a NPT)'),
    ], string='Condición Umbral / Puerta', default='all', required=True)

    glazing_category = fields.Selection([
        ('all', 'Cualquier Acristalamiento'),
        ('simple', 'Vidrio Simple (<= 8 mm)'),
        ('dvh', 'Termopanel DVH / Cámara (> 8 mm)'),
    ], string='Categoría Acristalamiento', default='all', required=True)

    # Trigger Property (Column A in OP 2.1)
    trigger_role = fields.Selection([
        ('glass_thickness', 'Cambio Espesor / Modo Vidrio-DVH'),
        ('meeting_stile', 'Parante Central / Encuentro Maestro'),
        ('sash_stile', 'Batiente / Parante Lateral de Hoja'),
        ('frame_profile', 'Marco Principal / Umbral'),
    ], string='Propiedad Disparadora', default='glass_thickness', required=True)

    trigger_product_id = fields.Many2one(
        'product.product',
        string='Perfil Disparador Específico (Opcional)',
        help='Si se indica, esta cascada se dispara al elegir exactamente este perfil padre.',
    )

    line_ids = fields.One2many(
        'innova.property.cascade.line',
        'rule_id',
        string='Colección de Elementos Subordinados',
        copy=True,
    )

    def _compute_specificity_score(self, scheme):
        """Double-conditioning specificity score (higher wins): exact serie, exact trigger product, threshold, opening, glazing."""
        self.ensure_one()
        if self.serie_id and scheme.serie_id != self.serie_id:
            return -1

        o_type = scheme.opening_type or 'fijo'
        if self.opening_type_filter != 'all' and self.opening_type_filter != o_type:
            return -1

        has_th = bool(scheme.has_bottom_threshold)
        if self.threshold_filter == 'with_threshold' and not has_th:
            return -1
        if self.threshold_filter == 'without_threshold' and has_th:
            return -1

        g_mode = getattr(scheme, 'glazing_spec_mode', 'simple') or (
            'dvh' if float(getattr(scheme, 'effective_glass_thickness_mm', 6.0) or 6.0) > 8.0 else 'simple'
        )
        if self.glazing_category != 'all' and self.glazing_category != g_mode:
            return -1

        if self.trigger_product_id:
            master_p = getattr(scheme, 'master_meeting_stile_id', False)
            in_lines = any(l.product_id == self.trigger_product_id for l in scheme.line_ids)
            if master_p != self.trigger_product_id and not in_lines:
                return -1

        score = 1
        if self.serie_id:
            score += 10
        if self.trigger_product_id:
            score += 20
        if self.opening_type_filter != 'all':
            score += 5
        if self.threshold_filter != 'all':
            score += 5
        if self.glazing_category != 'all':
            score += 5
        return score

    @api.model
    def _ensure_default_cascade_rules(self):
        """Idempotently seed standard OP 2.1 double-conditioning cascade rules."""
        Product = self.env['product.product'].sudo()
        uom_m = self.env['uom.uom'].sudo().search([('name', '=', 'm')], limit=1)

        def _get_prod(code, name, cost, price, uom_rec=None):
            p = Product.search([('default_code', '=', code)], limit=1)
            if not p:
                vals = {
                    'name': name,
                    'default_code': code,
                    'standard_price': cost,
                    'list_price': price,
                    **({'type': 'consu', 'is_storable': True} if 'is_storable' in Product._fields else {'detailed_type': 'product'}),
                }
                if uom_rec:
                    vals['uom_id'] = uom_rec.id
                    vals['uom_po_id'] = uom_rec.id
                p = Product.create(vals)
            return p

        p_sash_h_dvh = _get_prod('CSC-ZOC-DVH', 'Zócalo / Cabezal Hoja Canal Ancho DVH (m)', 22.0, 36.0, uom_m)
        p_sash_v_dvh = _get_prod('CSC-PAR-DVH', 'Parante Lateral / Central Canal Ancho DVH (m)', 24.5, 40.0, uom_m)
        p_bead_dvh = _get_prod('JUNQ-DVH-R', 'Perfil Contravidrio / Junquillo Angosto DVH (m)', 7.8, 13.0, uom_m)
        p_door_zoc = _get_prod('CSC-ZOC-PTA', 'Zócalo Alto Reforzado para Puerta Batiente (m)', 28.0, 45.0, uom_m)
        p_door_lock = _get_prod('CSC-CERR-PTA', 'Cerradura Embutir + Doble Picaporte Puerta', 95.0, 155.0)
        p_door_hinge = _get_prod('CSC-BIS-3P', 'Juego 3 Bisagras Reforzadas Puerta Aluminio', 54.0, 88.0)
        p_win_latch = _get_prod('CSC-ALD-VEN', 'Aldaba / Cierre Multipunto Ventana Batiente', 28.0, 48.0)
        p_win_hinge = _get_prod('CSC-BIS-2P', 'Juego 2 Bisagras Estándar Ventana Batiente', 32.0, 52.0)

        rules_seed = [
            (
                10, 'Cascada Termopanel DVH (>8mm): Perfiles Canal Ancho + Junquillo DVH', 'CSC-DVH-ALL',
                'all', 'all', 'dvh', 'glass_thickness',
                [
                    (10, 'sash_horiz', 'perfil', p_sash_h_dvh, 'Zócalo / Cabezal Hoja DVH', 1.0),
                    (20, 'sash_lateral', 'perfil', p_sash_v_dvh, 'Parante Lateral Hoja DVH', 1.0),
                    (30, 'glazing_bead', 'perfil', p_bead_dvh, 'Contravidrio / Junquillo DVH', 1.0),
                ],
            ),
            (
                20, 'Cascada Puerta Batiente (Sin Umbral): Zócalo Alto + Cerradura + 3 Bisagras', 'CSC-BAT-PUERTA',
                'batiente', 'without_threshold', 'all', 'frame_profile',
                [
                    (10, 'sash_horiz', 'perfil', p_door_zoc, 'Zócalo / Cabezal Puerta Batiente', 1.0),
                    (20, 'hardware_lock', 'herraje', p_door_lock, 'Cerradura y Manilla Puerta', 1.0),
                    (30, 'hardware_hinge', 'herraje', p_door_hinge, 'Bisagras Reforzadas Puerta', 1.0),
                ],
            ),
            (
                30, 'Cascada Ventana Batiente (Con Umbral): Aldaba + 2 Bisagras Estándar', 'CSC-BAT-VENTANA',
                'batiente', 'with_threshold', 'all', 'frame_profile',
                [
                    (10, 'hardware_lock', 'herraje', p_win_latch, 'Aldaba / Cierre Ventana Batiente', 1.0),
                    (20, 'hardware_hinge', 'herraje', p_win_hinge, 'Bisagras Estándar Ventana', 1.0),
                ],
            ),
        ]

        for seq, name, code, ofilt, thfilt, gcat, trole, sub_lines in rules_seed:
            if not self.search([('code', '=', code)], limit=1):
                self.create({
                    'sequence': seq,
                    'name': name,
                    'code': code,
                    'opening_type_filter': ofilt,
                    'threshold_filter': thfilt,
                    'glazing_category': gcat,
                    'trigger_role': trole,
                    'line_ids': [
                        (0, 0, {
                            'sequence': lseq,
                            'target_role': trole_sub,
                            'component_type': ctype,
                            'product_id': prod.id,
                            'piece_label': plbl,
                            'qty_factor': qfac,
                        })
                        for lseq, trole_sub, ctype, prod, plbl, qfac in sub_lines
                    ],
                })
        return True


class InnovaPropertyCascadeLine(models.Model):
    _name = 'innova.property.cascade.line'
    _description = 'Elemento Subordinado de Cascada Matricial'
    _order = 'sequence asc, id asc'

    rule_id = fields.Many2one('innova.property.cascade.rule', string='Regla Matriz', required=True, ondelete='cascade')
    sequence = fields.Integer(string='Sec.', default=10)
    target_role = fields.Selection([
        ('sash_horiz', 'Cabezal y Zócalo de Hoja'),
        ('sash_transom', 'Travesaño de Hoja'),
        ('sash_lateral', 'Parante Lateral / Central de Hoja'),
        ('glazing_bead', 'Contravidrio / Junquillo'),
        ('gaskets', 'Burletes / Felpas'),
        ('hardware_lock', 'Cerradura / Aldaba / Cierre'),
        ('hardware_hinge', 'Bisagras / Rodamientos'),
    ], string='Rol Subordinado Destino', default='sash_horiz', required=True)

    component_type = fields.Selection([
        ('perfil', 'Perfil'),
        ('vidrio', 'Vidrio / Panel'),
        ('herraje', 'Herraje / Accesorio'),
        ('otro', 'Burlete / Insumo'),
    ], string='Tipo Componente', default='perfil', required=True)

    product_id = fields.Many2one('product.product', string='Insumo / Perfil Asignado', required=True)
    piece_label = fields.Char(string='Nombre Pieza en Receta')
    qty_factor = fields.Float(string='Factor Multiplicador', default=1.0, digits=(6, 2))
