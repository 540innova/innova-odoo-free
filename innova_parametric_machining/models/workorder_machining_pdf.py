# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
from markupsafe import Markup
from odoo import api, fields, models, _
from odoo.addons.innova_pro_enterprise.models.sale_mrp_workorder_bridge import _pdf_escape


def _build_dimensioned_machining_pdf_bytes(wo, ops_records):
    """Build an A4 Landscape (842 x 595 pt) technical PDF sheet for WC-MECANIZADO
    with longitudinal dimensioned bar diagrams and exact milling/notching coordinates in mm.
    """
    mo = wo.production_id
    so = getattr(wo, 'innova_sale_order_id', False) or (getattr(mo, 'innova_sale_order_id', False) if mo else False)
    scheme = getattr(mo, 'innova_scheme_id', False) if mo else False

    order_ref = _pdf_escape(so.name if so else (mo.name if mo else wo.name))
    client_name = _pdf_escape(so.partner_id.name if (so and so.partner_id) else 'Cliente / Taller')
    mo_ref = _pdf_escape(mo.name if mo else wo.name)
    wc_name = _pdf_escape(wo.workcenter_id.name if wo.workcenter_id else 'WC-MECANIZADO')
    design_name = _pdf_escape(scheme.name if scheme else (mo.product_id.display_name if mo else 'Cerramiento'))
    serie_name = _pdf_escape(scheme.serie_id.name if (scheme and scheme.serie_id) else 'STD')
    color_name = _pdf_escape(
        (mo.innova_color_id.name if (mo and getattr(mo, 'innova_color_id', False)) else '')
        or (scheme.innova_color_id.name if (scheme and scheme.innova_color_id) else 'Natural')
    )
    w_mm = int(round(scheme.width_std or 1200.0)) if scheme else 1200
    h_mm = int(round(scheme.height_std or 1200.0)) if scheme else 1200

    # Group machining ops by (piece_name, profile_code, piece_length_mm)
    grouped_bars = []
    seen_keys = {}
    for op in ops_records:
        key = (op.piece_name or 'Perfil', op.profile_code or 'STD', round(float(op.piece_length_mm or 1000.0), 1))
        if key not in seen_keys:
            entry = {'piece': key[0], 'code': key[1], 'length': key[2], 'ops': []}
            seen_keys[key] = entry
            grouped_bars.append(entry)
        seen_keys[key]['ops'].append(op)

    cmds = []
    # Outer page border (A4 Landscape: 842 x 595)
    cmds.append("0.12 0.16 0.23 RG 1.5 w 24 24 794 547 re S")
    # Header banner box
    cmds.append("0.06 0.09 0.16 rg 24 522 794 49 re f")
    cmds.append("1 1 1 rg BT /F1 13 Tf 36 551 Td (540 INNOVA PRO - HOJA DE MECANIZADO Y DESTAJES CNC [COTAS EN MM]) Tj ET")
    cmds.append(f"0.85 0.90 0.98 rg BT /F1 9.5 Tf 36 533 Td (Obra/Pedido: {order_ref}  |  Cliente: {client_name[:34]}  |  OF: {mo_ref}  |  Estacion: {wc_name}) Tj ET")

    # Technical metadata strip
    cmds.append("0.95 0.97 0.99 rg 24 494 794 28 re f")
    cmds.append("0.80 0.84 0.90 RG 0.8 w 24 494 794 28 re S")
    cmds.append(
        f"0.06 0.09 0.16 rg BT /F1 9.5 Tf 36 504 Td "
        f"(Diseno: {design_name[:38]}  |  Serie: {serie_name}  |  Color: {color_name}  |  Vano WxH: {w_mm} x {h_mm} mm) Tj ET"
    )

    # Longitudinal dimensioned bar diagrams (up to 3 distinct profile bars on upper half)
    y_cursor = 468.0
    bar_x0 = 70.0
    bar_draw_w = 700.0
    for b_info in grouped_bars[:3]:
        L_mm = max(100.0, b_info['length'])
        p_lbl = _pdf_escape(f"{b_info['code']} - {b_info['piece']}  (Largo Total L = {L_mm:.1f} mm)")
        cmds.append(f"0.05 0.25 0.55 rg BT /F1 9.5 Tf {bar_x0:.1f} {y_cursor:.1f} Td ({p_lbl}) Tj ET")

        # Profile bar rectangle
        rect_y = y_cursor - 20.0
        cmds.append("0.89 0.93 0.97 rg 0.12 0.16 0.23 RG 1.1 w")
        cmds.append(f"{bar_x0:.1f} {rect_y:.1f} {bar_draw_w:.1f} 14 re B")

        # Origin (0 mm) and End (L mm) ticks
        dim_y = rect_y - 14.0
        cmds.append(f"0.35 0.40 0.48 RG 0.7 w {bar_x0:.1f} {dim_y:.1f} m {bar_x0+bar_draw_w:.1f} {dim_y:.1f} l S")
        cmds.append(f"0.10 0.10 0.10 rg BT /F1 7.5 Tf {bar_x0-6:.1f} {dim_y-9:.1f} Td (0 mm) Tj ET")
        cmds.append(f"0.10 0.10 0.10 rg BT /F1 7.5 Tf {bar_x0+bar_draw_w-26:.1f} {dim_y-9:.1f} Td ({L_mm:.0f} mm) Tj ET")

        # Draw each machining point along the bar with red marker and exact X mm coordinate
        for op in b_info['ops']:
            x_mm = max(0.0, min(L_mm, float(op.x_position_mm or 0.0)))
            px = bar_x0 + (x_mm / L_mm) * bar_draw_w
            slot_px = max(5.0, min(40.0, (float(op.slot_length_mm or 20.0) / L_mm) * bar_draw_w))
            sx = max(bar_x0, min(bar_x0 + bar_draw_w - slot_px, px - slot_px / 2.0))
            cmds.append(f"0.86 0.15 0.15 rg {sx:.1f} {rect_y+3:.1f} {slot_px:.1f} 8 re f")
            cmds.append(f"0.86 0.15 0.15 RG 0.8 w {px:.1f} {rect_y:.1f} m {px:.1f} {dim_y:.1f} l S")
            cmds.append(f"0.75 0.08 0.08 rg BT /F1 7.5 Tf {px-14:.1f} {dim_y-9:.1f} Td (X={x_mm:.0f}) Tj ET")

        y_cursor -= 56.0

    # Coordinates Table
    tbl_top = min(y_cursor - 4.0, 290.0)
    cmds.append(f"0.12 0.16 0.23 rg 24 {tbl_top-18:.1f} 794 18 re f")
    cmds.append(
        f"1 1 1 rg BT /F1 8.5 Tf 32 {tbl_top-12:.1f} Td "
        f"(PIEZA / PERFIL                    COD.         LARGO L     OPERACION DE MECANIZADO         COORD. X      EJE Y     DIMENSION / FRESA) Tj ET"
    )

    row_y = tbl_top - 32.0
    for op in ops_records[:14]:
        if row_y < 42.0:
            break
        p_txt = _pdf_escape((op.piece_name or '')[:26]).ljust(28)
        c_txt = _pdf_escape((op.profile_code or '')[:10]).ljust(11)
        l_txt = f"{op.piece_length_mm:6.1f} mm".ljust(11)
        op_txt = _pdf_escape((op.rule_id.name if op.rule_id else op.machining_type)[:26]).ljust(28)
        x_txt = f"X={op.x_position_mm:6.1f}mm".ljust(12)
        y_txt = f"Y={op.y_offset_mm:4.1f}".ljust(9)
        dim_txt = _pdf_escape(f"{op.slot_length_mm:.0f}x{op.slot_width_mm:.0f} (D{op.tool_diameter_mm:.0f})")
        line_str = f"{p_txt} {c_txt} {l_txt} {op_txt} {x_txt} {y_txt} {dim_txt}"
        cmds.append(f"0.08 0.10 0.14 rg BT /F2 8 Tf 32 {row_y:.1f} Td ({line_str}) Tj ET")
        cmds.append(f"0.86 0.89 0.93 RG 0.5 w 24 {row_y-4:.1f} m 818 {row_y-4:.1f} l S")
        row_y -= 16.0

    cmds.append("0.40 0.45 0.52 rg BT /F1 8 Tf 32 30 Td (Generado por 540 Innova Pro - Modulo de Mecanizados Parametricos CNC | Cotas expresadas en milimetros) Tj ET")

    stream_bytes = "\n".join(cmds).encode("latin-1", errors="replace")

    objs = []
    objs.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objs.append(b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
    objs.append(
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 842 595] "
        b"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>\nendobj\n"
    )
    objs.append(b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n")
    objs.append(b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>\nendobj\n")
    objs.append(
        f"6 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
        + stream_bytes
        + b"\nendstream\nendobj\n"
    )

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    trailer = (
        f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    ).encode("ascii")
    out.extend(trailer)
    return base64.b64encode(bytes(out))


class InnovaWorkorderMachiningOp(models.Model):
    _name = 'innova.workorder.machining.op'
    _description = 'Operación de Mecanizado / Destaje en Orden de Trabajo'
    _order = 'sequence asc, id asc'

    workorder_id = fields.Many2one(
        'mrp.workorder',
        string='Orden de Trabajo',
        required=True,
        ondelete='cascade',
        index=True,
    )
    sequence = fields.Integer(string='Sec.', default=10)
    rule_id = fields.Many2one('innova.machining.rule', string='Regla Aplicada', ondelete='set null')
    piece_name = fields.Char(string='Pieza / Perfil', required=True)
    profile_code = fields.Char(string='Cód. Perfil')
    piece_length_mm = fields.Float(string='Largo Pieza L (mm)', digits=(10, 1))

    machining_type = fields.Selection([
        ('lock_mortise', 'Caja de Cerradura / Cremona'),
        ('drain_slot', 'Ranura de Desagüe'),
        ('notch_cut', 'Destaje / Escote de Encuentro'),
        ('hinge_pocket', 'Cajeado de Bisagra'),
        ('handle_drill', 'Perforación Manilla / Picaporte'),
        ('cnc_pocket', 'Cajera / Coliso Especial CNC'),
    ], string='Tipo', default='lock_mortise', required=True)

    x_position_mm = fields.Float(string='Coord. X desde Izq. (mm)', digits=(10, 1))
    y_offset_mm = fields.Float(string='Eje Y (mm)', digits=(8, 1))
    slot_length_mm = fields.Float(string='Largo Fresado (mm)', digits=(8, 1))
    slot_width_mm = fields.Float(string='Ancho Fresado (mm)', digits=(8, 1))
    depth_mm = fields.Float(string='Profundidad (mm)', digits=(8, 1))
    tool_diameter_mm = fields.Float(string='Fresa Ø (mm)', digits=(6, 1))

    coordinate_summary = fields.Char(string='Resumen Coordenadas')
    operator_instruction = fields.Char(string='Instrucción Operario')


class MrpWorkorderParametricMachining(models.Model):
    _inherit = 'mrp.workorder'

    machining_op_ids = fields.One2many(
        'innova.workorder.machining.op',
        'workorder_id',
        string='Operaciones de Mecanizado y Destajes (mm)',
    )
    machining_op_count = fields.Integer(
        string='Mecanizados',
        compute='_compute_machining_op_count',
    )

    @api.depends('machining_op_ids')
    def _compute_machining_op_count(self):
        for wo in self:
            wo.machining_op_count = len(wo.machining_op_ids)

    def _compute_parametric_machining_ops(self):
        """Evaluate all matching parametric machining rules for the linked scheme and populate machining_op_ids."""
        self.env['innova.machining.rule'].sudo()._ensure_default_machining_rules()
        Rule = self.env['innova.machining.rule'].sudo()
        Op = self.env['innova.workorder.machining.op']
        rules = Rule.search([('active', '=', True)], order='sequence asc, id asc')

        for wo in self:
            mo = wo.production_id
            scheme = getattr(mo, 'innova_scheme_id', False) if mo else False
            if not scheme:
                continue

            wo.machining_op_ids.unlink()
            op_vals = []
            seq = 10
            for s_line in scheme.line_ids.filtered(lambda l: l.component_type == 'perfil'):
                for rule in rules:
                    if rule._matches_scheme_line(scheme, s_line):
                        coords = rule._evaluate_coordinates_for_line(scheme, s_line)
                        for cdict in coords:
                            cdict['workorder_id'] = wo.id
                            cdict['sequence'] = seq
                            op_vals.append(cdict)
                            seq += 10
            if op_vals:
                Op.create(op_vals)

    def _build_machining_html_block(self):
        self.ensure_one()
        ops = self.machining_op_ids
        if not ops:
            return ''

        # Group by piece for longitudinal SVG bar diagrams
        grouped = []
        seen = {}
        for op in ops:
            key = (op.piece_name, op.profile_code or 'STD', round(float(op.piece_length_mm or 1000.0), 1))
            if key not in seen:
                item = {'piece': key[0], 'code': key[1], 'length': key[2], 'ops': []}
                seen[key] = item
                grouped.append(item)
            seen[key]['ops'].append(op)

        svg_blocks = []
        for g in grouped:
            L_mm = max(100.0, g['length'])
            svg_parts = [
                f'<div style="margin-bottom:10px; padding:8px; border:1px solid #cbd5e1; border-radius:6px; background:#f8fafc;">',
                f'<div style="font-weight:bold; color:#0f172a; font-size:12px; margin-bottom:4px;">{g["code"]} — {g["piece"]} (Largo L = {L_mm:.1f} mm)</div>',
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 62" width="100%" height="58" style="max-width:680px; background:#ffffff; border-radius:4px;">',
                f'<rect x="40" y="12" width="600" height="16" fill="#e2e8f0" stroke="#1e293b" stroke-width="1.5"/>',
                f'<line x1="40" y1="42" x2="640" y2="42" stroke="#475569" stroke-width="1"/>',
                f'<text x="40" y="55" font-family="sans-serif" font-size="9" font-weight="bold" fill="#0f172a" text-anchor="middle">0 mm</text>',
                f'<text x="640" y="55" font-family="sans-serif" font-size="9" font-weight="bold" fill="#0f172a" text-anchor="middle">{L_mm:.0f} mm</text>',
            ]
            for op in g['ops']:
                xmm = max(0.0, min(L_mm, float(op.x_position_mm or 0.0)))
                px = 40.0 + (xmm / L_mm) * 600.0
                sw = max(6.0, min(36.0, (float(op.slot_length_mm or 20.0) / L_mm) * 600.0))
                sx = max(40.0, min(640.0 - sw, px - sw / 2.0))
                svg_parts.append(f'<rect x="{sx:.1f}" y="15" width="{sw:.1f}" height="10" fill="#dc2626"/>')
                svg_parts.append(f'<line x1="{px:.1f}" y1="12" x2="{px:.1f}" y2="42" stroke="#dc2626" stroke-width="1" stroke-dasharray="3,2"/>')
                svg_parts.append(f'<text x="{px:.1f}" y="55" font-family="sans-serif" font-size="9" font-weight="bold" fill="#dc2626" text-anchor="middle">X={xmm:.0f} mm</text>')
            svg_parts.append('</svg></div>')
            svg_blocks.append(''.join(svg_parts))

        rows = []
        for op in ops:
            rows.append(
                f"<tr><td><b>{op.piece_name}</b></td><td>{op.profile_code or ''}</td>"
                f"<td>{op.piece_length_mm:.1f} mm</td><td>{op.rule_id.name if op.rule_id else op.machining_type}</td>"
                f"<td style='color:#dc2626; font-weight:bold;'>X = {op.x_position_mm:.1f} mm</td>"
                f"<td>Y = {op.y_offset_mm:.1f} mm</td><td>{op.coordinate_summary}</td></tr>"
            )

        return (
            '<div style="margin-top:12px; padding:12px; border:1px solid #93c5fd; border-left:5px solid #2563eb; border-radius:8px; background:#ffffff; font-family:sans-serif;">'
            '<h4 style="margin-top:0; color:#1e3a8a;">Coordenadas Exactas de Mecanizado y Destajes (WC-MECANIZADO)</h4>'
            + ''.join(svg_blocks)
            + '<table class="table table-sm table-bordered mt-2 mb-0" style="font-size:11.5px;">'
            '<thead class="table-light"><tr><th>Pieza</th><th>Cód.</th><th>Largo L</th><th>Operación</th><th>Coord. X</th><th>Eje Y</th><th>Detalle Fresado</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>'
        )

    def _innova_generate_workorder_instructions(self):
        res = super()._innova_generate_workorder_instructions()
        self._compute_parametric_machining_ops()
        for wo in self:
            wc_code = (wo.workcenter_id.code or '').upper() if wo.workcenter_id else ''
            if wo.machining_op_ids and ('MECANIZADO' in wc_code or not wc_code):
                pdf_b64 = _build_dimensioned_machining_pdf_bytes(wo, wo.machining_op_ids)
                mach_html = wo._build_machining_html_block()
                base_html = str(wo.innova_instruction_html or '')
                wo.write({
                    'innova_worksheet_pdf': pdf_b64,
                    'innova_instruction_html': Markup(base_html + mach_html),
                })
        return res
