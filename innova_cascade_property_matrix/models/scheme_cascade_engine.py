# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from markupsafe import Markup
from odoo import api, fields, models, _


class ProductSchemeDesignCascadeEngine(models.Model):
    _inherit = 'product.scheme.design'

    auto_cascade_profiles = fields.Boolean(
        string='Cascada Automática de Perfiles, Junquillos y Herrajes',
        default=True,
        help='Reasigna automáticamente perfiles subordinados, junquillos, burletes y herrajes al cambiar propiedades maestras o espesor DVH.',
    )
    master_meeting_stile_id = fields.Many2one(
        'product.product',
        string='Parante Central / Batiente Maestro',
        help='Al cambiar este perfil padre, la matriz de cascada actualiza automáticamente cabezal, zócalo, junquillo y herrajes.',
    )
    glazing_spec_mode = fields.Selection([
        ('simple', 'Vidrio Simple (Monolítico <= 8 mm)'),
        ('dvh', 'Termopanel DVH / Cámara (> 8 mm)'),
    ], string='Sistema Acristalamiento', default='simple', required=True)

    cascade_log_html = fields.Html(
        string='Bitácora de Cascada Jerárquica Aplicada',
        readonly=True,
        sanitize=False,
    )

    @api.onchange('glazing_spec_mode')
    def _onchange_glazing_spec_mode(self):
        if self.glazing_spec_mode == 'dvh':
            if (self.effective_glass_thickness_mm or 0.0) <= 8.0:
                self.effective_glass_thickness_mm = 24.0
            self.auto_glazing_beads = True
        else:
            if (self.effective_glass_thickness_mm or 0.0) > 8.0:
                self.effective_glass_thickness_mm = 6.0
        if self.auto_cascade_profiles:
            self._apply_property_cascade_in_memory()

    @api.onchange('master_meeting_stile_id', 'effective_glass_thickness_mm', 'bead_edge_style', 'has_bottom_threshold', 'opening_type', 'serie_id')
    def _onchange_master_properties_cascade(self):
        if (self.effective_glass_thickness_mm or 0.0) > 8.0 and self.glazing_spec_mode != 'dvh':
            self.glazing_spec_mode = 'dvh'
        elif (self.effective_glass_thickness_mm or 0.0) <= 8.0 and self.glazing_spec_mode != 'simple':
            self.glazing_spec_mode = 'simple'
        if self.auto_cascade_profiles:
            self._apply_property_cascade_in_memory()

    def _find_matching_cascade_rules(self):
        self.ensure_one()
        self.env['innova.property.cascade.rule'].sudo()._ensure_default_cascade_rules()
        Rule = self.env['innova.property.cascade.rule'].sudo()
        all_rules = Rule.search([('active', '=', True)], order='sequence asc, id asc')

        # Pick best-scoring rule per target_role (double conditioning winner)
        best_by_target = {}
        for r in all_rules:
            sc = r._compute_specificity_score(self)
            if sc < 0:
                continue
            for cl in r.line_ids:
                prev = best_by_target.get(cl.target_role)
                if not prev or sc > prev[0]:
                    best_by_target[cl.target_role] = (sc, r, cl)
        return best_by_target

    def _match_line_to_target_role(self, s_line, target_role):
        pname = (
            (s_line.piece_id.name if s_line.piece_id else '')
            or getattr(s_line, 'component_name', '')
            or (s_line.product_id.name if s_line.product_id else '')
        ).lower()
        ctype = s_line.component_type or ''

        if target_role == 'sash_horiz':
            return ctype == 'perfil' and any(k in pname for k in ('zócalo', 'zocalo', 'cabezal hoja', 'cabezal / zócalo'))
        if target_role == 'sash_transom':
            return ctype == 'perfil' and 'travesaño' in pname
        if target_role == 'sash_lateral':
            return ctype == 'perfil' and any(k in pname for k in ('parante lateral', 'pierna', 'batiente'))
        if target_role == 'glazing_bead':
            return ctype == 'perfil' and any(k in pname for k in ('junquillo', 'contravidrio'))
        if target_role == 'gaskets':
            return ctype == 'otro' and any(k in pname for k in ('burlete', 'cuña', 'felpa'))
        if target_role == 'hardware_lock':
            return ctype == 'herraje' and any(k in pname for k in ('cerradura', 'aldaba', 'cierre', 'picaporte', 'falleba'))
        if target_role == 'hardware_hinge':
            return ctype == 'herraje' and any(k in pname for k in ('bisagra', 'rodamiento', 'tijera'))
        return False

    def _apply_property_cascade_in_memory(self):
        """Apply double-conditioning cascade onto `self.line_ids` (works in both `@api.onchange` and persisted records)."""
        Piece = self.env['innova.piece'].sudo()
        for rec in self:
            if not rec.auto_cascade_profiles:
                continue

            changes_log = []

            # 1. If master_meeting_stile_id is chosen, update meeting stile line(s)
            if rec.master_meeting_stile_id:
                mst_lines = rec.line_ids.filtered(
                    lambda l: l.component_type == 'perfil' and any(
                        k in ((l.piece_id.name if l.piece_id else '') or (l.product_id.name if l.product_id else '')).lower()
                        for k in ('parante central', 'traslapo', 'encuentro', 'batiente')
                    )
                )
                for ml in mst_lines:
                    if ml.product_id != rec.master_meeting_stile_id:
                        ml.product_id = rec.master_meeting_stile_id.id
                        ml.cost_price = rec.master_meeting_stile_id.standard_price or 0.0
                        changes_log.append(f"Perfil Maestro → <b>{rec.master_meeting_stile_id.display_name}</b>")

            # 2. Apply double-conditioning cascade rules per target_role
            winners = rec._find_matching_cascade_rules()
            for trole, (_score, rule_rec, c_line) in winners.items():
                matched_lines = rec.line_ids.filtered(lambda l: rec._match_line_to_target_role(l, trole))
                if matched_lines:
                    for ml in matched_lines:
                        if ml.product_id != c_line.product_id:
                            ml.product_id = c_line.product_id.id
                            ml.cost_price = c_line.product_id.standard_price or 0.0
                            changes_log.append(f"[{rule_rec.code}] {c_line.piece_label or trole} → <b>{c_line.product_id.display_name}</b>")
                else:
                    # Insert subordinate line automatically if missing in recipe
                    p_lbl = c_line.piece_label or dict(c_line._fields['target_role'].selection).get(trole, trole)
                    piece = Piece.search([('name', '=ilike', p_lbl)], limit=1) or Piece.create({'name': p_lbl})
                    default_formula = 'H' if trole in ('sash_lateral', 'glazing_bead') else ('W' if trole in ('sash_horiz', 'sash_transom') else '1')
                    rec.line_ids = [(0, 0, {
                        'product_id': c_line.product_id.id,
                        'component_type': c_line.component_type,
                        'piece_id': piece.id,
                        'formula': default_formula,
                        'multiplier': max(1, int(round(c_line.qty_factor or 1.0))),
                        'cost_price': c_line.product_id.standard_price or 0.0,
                    })]
                    changes_log.append(f"[{rule_rec.code}] + {p_lbl}: <b>{c_line.product_id.display_name}</b>")

            if changes_log:
                items_li = ''.join(f"<li>{item}</li>" for item in changes_log)
                rec.cascade_log_html = Markup(
                    f'<div class="alert alert-info mb-0" style="font-size:12px;">'
                    f'<strong><i class="fa fa-sitemap me-1"/> Cascada Jerárquica Aplicada Automáticamente:</strong>'
                    f'<ul class="mb-0 mt-1">{items_li}</ul></div>'
                )

    def action_apply_property_cascade(self):
        for rec in self:
            rec._apply_property_cascade_in_memory()
            if getattr(rec, 'auto_glazing_beads', False) and hasattr(rec, '_sync_op_complements_and_glazing_lines'):
                rec._sync_op_complements_and_glazing_lines()
            rec.action_recalculate()
        return True

    def action_recalculate(self):
        for rec in self:
            if rec.auto_cascade_profiles:
                rec._apply_property_cascade_in_memory()
        return super().action_recalculate()
