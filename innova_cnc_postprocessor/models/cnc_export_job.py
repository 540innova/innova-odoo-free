# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
import csv
import io
import xml.etree.ElementTree as ET
from xml.dom import minidom
from odoo import api, fields, models, _
from odoo.exceptions import UserError


def pack_profiles_1d_detailed(cuts_dicts, bar_length=6000.0, saw_kerf=5.0, bar_trim=10.0, min_scrap=1000.0):
    """First-Fit Decreasing (FFD) 1D bin packing preserving full cut metadata (angles, position, location, QR barcode)."""
    valid_cuts = [dict(c) for c in (cuts_dicts or []) if float(c.get('cut_length_mm') or 0.0) > 0.0]
    valid_cuts.sort(key=lambda c: float(c.get('cut_length_mm') or 0.0), reverse=True)

    bar_len = max(100.0, float(bar_length or 6000.0))
    kerf = max(0.0, float(saw_kerf or 5.0))
    trim = max(0.0, float(bar_trim or 10.0))
    min_usable = max(0.0, float(min_scrap or 1000.0))
    usable_len = max(10.0, bar_len - (2.0 * trim))

    bars = []
    for cut in valid_cuts:
        clen = float(cut['cut_length_mm'])
        placed = False
        for bar in bars:
            current_used = sum(item['cut_length_mm'] for item in bar['cuts']) + (len(bar['cuts']) * kerf)
            if current_used + clen <= usable_len + 1e-6:
                bar['cuts'].append(cut)
                placed = True
                break
        if not placed:
            bars.append({
                'bar_length_mm': bar_len,
                'cuts': [cut],
            })

    for b_idx, bar in enumerate(bars, start=1):
        used_mm = sum(item['cut_length_mm'] for item in bar['cuts']) + (len(bar['cuts']) * kerf) + (2.0 * trim)
        remnant_mm = max(0.0, round(bar_len - used_mm, 1))
        bar['bar_index'] = b_idx
        bar['used_mm'] = round(used_mm, 1)
        bar['remnant_mm'] = remnant_mm
        bar['is_usable_scrap'] = remnant_mm >= min_usable
        for c_idx, item in enumerate(bar['cuts'], start=1):
            item['bar_index'] = b_idx
            item['cut_index'] = c_idx
            item['bar_length_mm'] = bar_len
            item['remnant_mm'] = remnant_mm

    return bars


class InnovaCncExportJob(models.Model):
    _name = 'innova.cnc.export.job'
    _description = 'Lote de Exportación CNC para Tronzadora'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(
        string='Referencia CNC',
        required=True,
        copy=False,
        readonly=True,
        default='Nuevo',
        index=True,
    )
    machine_id = fields.Many2one(
        'innova.cnc.machine.profile',
        string='Máquina / Post-Procesador CNC',
        required=True,
        tracking=True,
    )
    manufacturer = fields.Selection(related='machine_id.manufacturer', string='Fabricante', readonly=True)
    file_format = fields.Selection(related='machine_id.file_format', string='Formato', readonly=True)

    sale_order_id = fields.Many2one('sale.order', string='Pedido / Obra', tracking=True, index=True)
    production_ids = fields.Many2many(
        'mrp.production',
        'innova_cnc_job_mrp_production_rel',
        'job_id',
        'production_id',
        string='Órdenes de Fabricación',
    )
    company_id = fields.Many2one(
        'res.company',
        string='Compañía',
        default=lambda self: self.env.company,
        required=True,
    )

    line_ids = fields.One2many(
        'innova.cnc.export.line',
        'job_id',
        string='Cortes Optimizados CNC',
        copy=False,
    )

    bar_count = fields.Integer(string='Total Barras', compute='_compute_cnc_metrics', store=True)
    cut_count = fields.Integer(string='Total Cortes', compute='_compute_cnc_metrics', store=True)
    total_cut_mm = fields.Float(string='Longitud Total Cortada (mm)', compute='_compute_cnc_metrics', store=True, digits=(12, 1))
    total_bar_mm = fields.Float(string='Longitud Total Barras (mm)', compute='_compute_cnc_metrics', store=True, digits=(12, 1))
    usable_remnant_mm = fields.Float(string='Retazos Reutilizables (mm)', compute='_compute_cnc_metrics', store=True, digits=(12, 1))
    efficiency_pct = fields.Float(string='Aprovechamiento (%)', compute='_compute_cnc_metrics', store=True, digits=(5, 1))

    output_filename = fields.Char(string='Nombre Archivo CNC', readonly=True)
    output_file = fields.Binary(string='Archivo CNC Nativo', attachment=True, readonly=True)
    raw_preview = fields.Text(string='Vista Previa del Código CNC', readonly=True)

    state = fields.Selection([
        ('draft', 'Borrador'),
        ('exported', 'Archivo CNC Generado'),
    ], string='Estado', default='draft', required=True, tracking=True)

    @api.depends('line_ids', 'line_ids.bar_index', 'line_ids.bar_length_mm', 'line_ids.cut_length_mm', 'line_ids.remnant_mm')
    def _compute_cnc_metrics(self):
        for rec in self:
            lines = rec.line_ids
            rec.cut_count = len(lines)
            rec.total_cut_mm = round(sum(lines.mapped('cut_length_mm')), 1)

            # Unique physical bars grouped by (profile_code, color_id, bar_index)
            bar_map = {}
            for ln in lines:
                bkey = (ln.profile_code or '', ln.color_id.id if ln.color_id else 0, ln.bar_index)
                if bkey not in bar_map:
                    bar_map[bkey] = (ln.bar_length_mm or 6000.0, ln.remnant_mm or 0.0)
            rec.bar_count = len(bar_map)
            tot_bar = sum(v[0] for v in bar_map.values())
            rec.total_bar_mm = round(tot_bar, 1)
            rec.usable_remnant_mm = round(sum(v[1] for v in bar_map.values() if v[1] >= 1000.0), 1)
            rec.efficiency_pct = round((rec.total_cut_mm / tot_bar) * 100.0, 1) if tot_bar > 0 else 0.0

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nuevo') == 'Nuevo':
                vals['name'] = self.env['ir.sequence'].next_by_code('innova.cnc.export.job') or 'CNC-NEW'
        return super().create(vals_list)

    def _ensure_and_fetch_workshop_labels(self, scheme, mo=None, so=None):
        """Return list of profile innova.workshop.label records for the given scheme/MO/SO, creating batch if missing."""
        Label = self.env['innova.workshop.label'].sudo()
        domain = [('label_category', '=', 'profile')]
        if mo:
            domain.append(('production_id', '=', mo.id))
        elif so:
            domain.extend([('sale_order_id', '=', so.id), ('scheme_design_id', '=', scheme.id)])
        else:
            domain.append(('scheme_design_id', '=', scheme.id))

        existing = Label.search(domain, order='sequence asc, id asc')
        if existing or not self.machine_id.auto_ensure_labels:
            return existing

        Batch = self.env['innova.label.batch'].sudo()
        batch_vals = {
            'label_scope': 'profiles_only',
            'paper_format_type': 'thermal_70x35',
            'company_id': self.company_id.id,
        }
        if mo:
            batch_vals['production_id'] = mo.id
            if so:
                batch_vals['sale_order_id'] = so.id
        elif so:
            batch_vals['sale_order_id'] = so.id
        else:
            batch_vals['scheme_design_id'] = scheme.id

        batch = Batch.create(batch_vals)
        batch.action_generate_labels()
        return Label.search(domain, order='sequence asc, id asc')

    def _collect_source_items(self):
        """Resolve list of tuples: (scheme, qty, color_rec, pos_code, location_str, mo_rec, so_rec)."""
        self.ensure_one()
        items = []
        if self.production_ids:
            for idx, mo in enumerate(self.production_ids, start=1):
                scheme = getattr(mo, 'innova_scheme_id', False)
                if not scheme:
                    continue
                qty = max(1, int(round(mo.product_qty or 1)))
                color = getattr(mo, 'innova_color_id', False) or scheme.innova_color_id
                pos = getattr(mo, 'innova_item_ref', '') or scheme.code or f"V-{idx:02d}"
                loc = getattr(mo, 'innova_location', '') or 'Taller'
                so = getattr(mo, 'innova_sale_order_id', False) or self.sale_order_id
                items.append((scheme, qty, color, pos, loc, mo, so))
        elif self.sale_order_id:
            for idx, sl in enumerate(self.sale_order_id.order_line.filtered(lambda l: l.innova_scheme_id), start=1):
                scheme = sl.innova_scheme_id
                qty = max(1, int(round(sl.product_uom_qty or 1)))
                color = sl._get_innova_effective_color() if hasattr(sl, '_get_innova_effective_color') else (sl.innova_color_id or scheme.innova_color_id)
                pos = sl._get_innova_item_ref(idx) if hasattr(sl, '_get_innova_item_ref') else (scheme.code or f"V-{idx:02d}")
                loc = sl.innova_location or 'Obra'
                items.append((scheme, qty, color, pos, loc, False, self.sale_order_id))
        return items

    def _collect_cuts_grouped_by_profile_color(self):
        """Build grouped dictionary {(product_id, color_id): {'prod', 'color', 'serie', 'cuts': [...]}}."""
        self.ensure_one()
        items = self._collect_source_items()
        if not items:
            raise UserError(_('No se encontraron Órdenes de Fabricación ni Líneas de Venta con Diseños Paramétricos (product.scheme.design) para exportar a CNC.'))

        grouped = {}
        for scheme, unit_qty, color_rec, pos_code, loc_str, mo_rec, so_rec in items:
            serie = scheme.serie_id
            labels_qs = self._ensure_and_fetch_workshop_labels(scheme, mo=mo_rec, so=so_rec)
            # Map labels by (scheme_line_id, product_id) for sequential QR consumption
            label_buckets = {}
            for lbl in labels_qs:
                bkey = (lbl.scheme_line_id.id if lbl.scheme_line_id else 0, lbl.product_id.id if lbl.product_id else 0)
                label_buckets.setdefault(bkey, []).append(lbl)

            for s_line in scheme.line_ids:
                if s_line.component_type != 'perfil' or not s_line.product_id:
                    continue
                prod = s_line.product_id
                cut_len = round(max(float(s_line.cut_width or 0.0), float(s_line.cut_height or 0.0)), 1)
                if cut_len <= 0.0:
                    continue

                jtype = getattr(s_line, 'joint_type', 'miter_45') or 'miter_45'
                ang_l = 45.0 if jtype == 'miter_45' else 90.0
                ang_r = 45.0 if jtype == 'miter_45' else 90.0
                piece_name = (
                    (s_line.piece_id.name if getattr(s_line, 'piece_id', False) else '')
                    or getattr(s_line, 'component_name', '')
                    or prod.name
                )
                profile_code = (prod.default_code or f"MAT-{prod.id}").strip()
                mult = max(1, int(s_line.multiplier or 1))
                total_cuts = unit_qty * mult

                g_key = (prod.id, color_rec.id if color_rec else 0)
                if g_key not in grouped:
                    grouped[g_key] = {
                        'prod': prod,
                        'color': color_rec,
                        'serie': serie,
                        'cuts': [],
                    }

                bucket_exact = label_buckets.get((s_line.id, prod.id), [])
                bucket_prod = label_buckets.get((0, prod.id), [])

                for _c in range(total_cuts):
                    lbl_rec = bucket_exact.pop(0) if bucket_exact else (bucket_prod.pop(0) if bucket_prod else False)
                    qr_code = lbl_rec.name if lbl_rec else f"{self.name}-{profile_code}-{len(grouped[g_key]['cuts']) + 1:03d}"
                    grouped[g_key]['cuts'].append({
                        'product_id': prod.id,
                        'profile_code': profile_code,
                        'color_id': color_rec.id if color_rec else False,
                        'color_name': color_rec.name if color_rec else 'STD',
                        'piece_name': piece_name,
                        'cut_length_mm': cut_len,
                        'angle_left': ang_l,
                        'angle_right': ang_r,
                        'position_code': pos_code,
                        'location_name': loc_str,
                        'workshop_label_id': lbl_rec.id if lbl_rec else False,
                        'barcode_qr': qr_code,
                    })

        if not grouped:
            raise UserError(_('Los diseños seleccionados no contienen líneas de perfiles (component_type = perfil) con medidas mayores a 0 mm.'))
        return grouped

    def _fmt_num(self, val, decimals=1):
        fmt_str = f"{{:.{decimals}f}}".format(float(val or 0.0))
        if self.machine_id.decimal_separator == ',':
            return fmt_str.replace('.', ',')
        return fmt_str

    def _render_cnc_payload(self, optimized_groups):
        """Render native machine file string according to manufacturer and file_format."""
        self.ensure_one()
        mfg = self.machine_id.manufacturer
        fmt = self.machine_id.file_format
        delim = self.machine_id.delimiter or ';'
        inc_hdr = bool(self.machine_id.include_header)
        order_ref = self.sale_order_id.name if self.sale_order_id else (
            ','.join(self.production_ids.mapped('name')) if self.production_ids else self.name
        )

        # 1. XML Formats (Elumatec EluCad XML & Emmegi CuttingList XML)
        if fmt == 'xml':
            if mfg == 'emmegi':
                root = ET.Element('CuttingList', {
                    'Job': self.name,
                    'Order': order_ref,
                    'Generator': '540InnovaPro',
                })
                for grp in optimized_groups:
                    prof_el = ET.SubElement(root, 'Profile', {
                        'Code': grp['profile_code'],
                        'Name': grp['prod_name'],
                        'Color': grp['color_name'],
                    })
                    for bar in grp['bars']:
                        bar_el = ET.SubElement(prof_el, 'Bar', {
                            'Index': str(bar['bar_index']),
                            'Length': self._fmt_num(bar['bar_length_mm'], 1),
                            'Remnant': self._fmt_num(bar['remnant_mm'], 1),
                        })
                        for c in bar['cuts']:
                            ET.SubElement(bar_el, 'Piece', {
                                'Seq': str(c['cut_index']),
                                'CutLength': self._fmt_num(c['cut_length_mm'], 1),
                                'LeftAngle': self._fmt_num(c['angle_left'], 1),
                                'RightAngle': self._fmt_num(c['angle_right'], 1),
                                'WindowRef': str(c['position_code']),
                                'Location': str(c['location_name']),
                                'Description': str(c['piece_name']),
                                'Barcode': str(c['barcode_qr']),
                            })
            else:
                # Default XML: Elumatec EluCad Job Schema
                root = ET.Element('Job', {
                    'Name': self.name,
                    'Machine': self.machine_id.code,
                    'Generator': '540InnovaPro',
                })
                order_el = ET.SubElement(root, 'Order', {'Name': order_ref})
                for grp in optimized_groups:
                    for bar in grp['bars']:
                        bar_el = ET.SubElement(order_el, 'Bar', {
                            'No': str(bar['bar_index']),
                            'Profile': grp['profile_code'],
                            'Color': grp['color_name'],
                            'Length': self._fmt_num(bar['bar_length_mm'], 1),
                            'Remnant': self._fmt_num(bar['remnant_mm'], 1),
                        })
                        for c in bar['cuts']:
                            ET.SubElement(bar_el, 'Cut', {
                                'No': str(c['cut_index']),
                                'Length': self._fmt_num(c['cut_length_mm'], 1),
                                'LeftAngle': self._fmt_num(c['angle_left'], 1),
                                'RightAngle': self._fmt_num(c['angle_right'], 1),
                                'Position': str(c['position_code']),
                                'Location': str(c['location_name']),
                                'Piece': str(c['piece_name']),
                                'Barcode': str(c['barcode_qr']),
                            })

            rough = ET.tostring(root, encoding='utf-8')
            pretty = minidom.parseString(rough).toprettyxml(indent='  ', encoding='utf-8').decode('utf-8')
            return pretty

        # 2. Tabular CSV / TXT Formats (Yilmaz, Fom Industrie, Haffner, EluCad CSV, Emmegi CSV)
        buf = io.StringIO()
        writer = csv.writer(buf, delimiter=delim, lineterminator='\r\n')

        headers_map = {
            'yilmaz': ['BAR_NO', 'PROFILE_CODE', 'COLOR', 'BAR_LEN', 'CUT_LEN', 'ANGLE_L', 'ANGLE_R', 'ITEM_POS', 'LOCATION', 'PIECE', 'BARCODE'],
            'fom_industrie': ['PROFILE', 'COLOR', 'BAR_L', 'CUT_L', 'ANG_SX', 'ANG_DX', 'POS', 'LOC', 'PIECE', 'QR_CODE'],
            'haffner': ['ProfileCode', 'Color', 'BarLength', 'CutLength', 'LeftAngle', 'RightAngle', 'WindowRef', 'Location', 'PieceName', 'LabelBarcode'],
            'elumatec_elucad': ['Order', 'BarNo', 'Profile', 'Color', 'BarLength', 'CutNo', 'CutLength', 'LeftAngle', 'RightAngle', 'Position', 'Location', 'Piece', 'Barcode'],
            'emmegi': ['ProfileCode', 'Color', 'BarIndex', 'BarLength', 'PieceSeq', 'CutLength', 'LeftAngle', 'RightAngle', 'WindowRef', 'Location', 'Barcode'],
            'generic_csv': ['BAR_NO', 'PROFILE_CODE', 'COLOR', 'BAR_LEN', 'CUT_LEN', 'ANGLE_L', 'ANGLE_R', 'POSITION', 'LOCATION', 'PIECE', 'BARCODE'],
        }
        if inc_hdr:
            writer.writerow(headers_map.get(mfg, headers_map['generic_csv']))

        for grp in optimized_groups:
            for bar in grp['bars']:
                for c in bar['cuts']:
                    b_no = str(bar['bar_index'])
                    c_no = str(c['cut_index'])
                    p_code = grp['profile_code']
                    col_n = grp['color_name']
                    b_len = self._fmt_num(bar['bar_length_mm'], 1)
                    c_len = self._fmt_num(c['cut_length_mm'], 1)
                    ang_l = self._fmt_num(c['angle_left'], 1)
                    ang_r = self._fmt_num(c['angle_right'], 1)
                    pos = str(c['position_code'])
                    loc = str(c['location_name'])
                    piece = str(c['piece_name'])
                    qr = str(c['barcode_qr'])

                    if mfg in ('fom_industrie', 'haffner'):
                        writer.writerow([p_code, col_n, b_len, c_len, ang_l, ang_r, pos, loc, piece, qr])
                    elif mfg == 'elumatec_elucad':
                        writer.writerow([order_ref, b_no, p_code, col_n, b_len, c_no, c_len, ang_l, ang_r, pos, loc, piece, qr])
                    elif mfg == 'emmegi':
                        writer.writerow([p_code, col_n, b_no, b_len, c_no, c_len, ang_l, ang_r, pos, loc, qr])
                    else:
                        writer.writerow([b_no, p_code, col_n, b_len, c_len, ang_l, ang_r, pos, loc, piece, qr])

        return buf.getvalue()

    def action_generate_cnc_export(self):
        Line = self.env['innova.cnc.export.line']
        for job in self:
            grouped = job._collect_cuts_grouped_by_profile_color()
            job.line_ids.unlink()

            optimized_groups = []
            line_vals_list = []
            seq = 10

            for (_pid, _cid), data in grouped.items():
                serie = data['serie']
                bar_len = float(serie.bar_length_mm if serie and serie.bar_length_mm else 6000.0)
                saw_kerf = float(serie.saw_kerf_mm if serie and serie.saw_kerf_mm is not None else 5.0)
                bar_trim = float(serie.bar_end_trim_mm if serie and serie.bar_end_trim_mm is not None else 10.0)
                min_scrap = float(serie.min_usable_scrap_mm if serie and serie.min_usable_scrap_mm is not None else 1000.0)

                bars = pack_profiles_1d_detailed(
                    data['cuts'],
                    bar_length=bar_len,
                    saw_kerf=saw_kerf,
                    bar_trim=bar_trim,
                    min_scrap=min_scrap,
                )
                prod = data['prod']
                color = data['color']
                p_code = (prod.default_code or f"MAT-{prod.id}").strip()
                c_name = color.name if color else 'STD'

                optimized_groups.append({
                    'profile_code': p_code,
                    'prod_name': prod.name,
                    'color_name': c_name,
                    'bars': bars,
                })

                for bar in bars:
                    for c in bar['cuts']:
                        line_vals_list.append({
                            'job_id': job.id,
                            'sequence': seq,
                            'bar_index': bar['bar_index'],
                            'cut_index': c['cut_index'],
                            'bar_length_mm': bar['bar_length_mm'],
                            'remnant_mm': bar['remnant_mm'],
                            'product_id': prod.id,
                            'profile_code': p_code,
                            'color_id': color.id if color else False,
                            'piece_name': c['piece_name'],
                            'cut_length_mm': c['cut_length_mm'],
                            'angle_left': c['angle_left'],
                            'angle_right': c['angle_right'],
                            'position_code': c['position_code'],
                            'location_name': c['location_name'],
                            'workshop_label_id': c['workshop_label_id'],
                            'barcode_qr': c['barcode_qr'],
                        })
                        seq += 10

            Line.create(line_vals_list)
            raw_text = job._render_cnc_payload(optimized_groups)
            enc = job.machine_id.encoding or 'utf-8'
            raw_bytes = raw_text.encode(enc, errors='replace')
            ext = job.machine_id.file_format or 'csv'
            fname = f"{job.name}_{job.machine_id.code}.{ext}"

            preview_lines = raw_text.splitlines()[:45]
            job.write({
                'output_filename': fname,
                'output_file': base64.b64encode(raw_bytes),
                'raw_preview': '\n'.join(preview_lines),
                'state': 'exported',
            })
        return True

    def action_download_cnc_file(self):
        self.ensure_one()
        if not self.output_file:
            self.action_generate_cnc_export()
        return {
            'type': 'ir.actions.act_url',
            'url': f"/web/content/?model=innova.cnc.export.job&id={self.id}&field=output_file&filename_field=output_filename&download=true",
            'target': 'self',
        }


class InnovaCncExportLine(models.Model):
    _name = 'innova.cnc.export.line'
    _description = 'Línea de Corte Optimizado CNC'
    _order = 'profile_code asc, bar_index asc, cut_index asc, sequence asc'

    job_id = fields.Many2one('innova.cnc.export.job', string='Lote CNC', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(string='Sec.', default=10)
    bar_index = fields.Integer(string='Barra #', required=True)
    cut_index = fields.Integer(string='Corte #', required=True)
    bar_length_mm = fields.Float(string='Barra Madre (mm)', digits=(10, 1))
    remnant_mm = fields.Float(string='Sobrante Barra (mm)', digits=(10, 1))

    product_id = fields.Many2one('product.product', string='Perfil')
    profile_code = fields.Char(string='Cód. Perfil', index=True)
    color_id = fields.Many2one('innova.color', string='Color')
    piece_name = fields.Char(string='Pieza / Elemento')

    cut_length_mm = fields.Float(string='Medida Corte (mm)', digits=(10, 1))
    angle_left = fields.Float(string='Ángulo Izq. (°)', digits=(5, 1))
    angle_right = fields.Float(string='Ángulo Der. (°)', digits=(5, 1))

    position_code = fields.Char(string='Posición / Vano')
    location_name = fields.Char(string='Ubicación Obra')
    workshop_label_id = fields.Many2one('innova.workshop.label', string='Etiqueta QR', ondelete='set null')
    barcode_qr = fields.Char(string='Código Barras / QR')
