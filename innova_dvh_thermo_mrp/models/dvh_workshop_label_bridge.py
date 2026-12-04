# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import models


class InnovaLabelBatchDvhBridge(models.Model):
    _inherit = 'innova.label.batch'

    def action_generate_labels(self):
        res = super().action_generate_labels()
        for batch in self:
            for lbl in batch.label_ids.filtered(lambda l: l.label_category == 'glass' and l.scheme_line_id):
                role = getattr(lbl.scheme_line_id, 'dvh_role', 'none')
                if role == 'dvh_outer' and '[CARA EXT. DVH]' not in (lbl.piece_name or ''):
                    lbl.piece_name = f"[CARA EXT. DVH] {lbl.piece_name}"
                elif role == 'dvh_inner' and '[CARA INT. DVH]' not in (lbl.piece_name or ''):
                    lbl.piece_name = f"[CARA INT. DVH] {lbl.piece_name}"
        return res
