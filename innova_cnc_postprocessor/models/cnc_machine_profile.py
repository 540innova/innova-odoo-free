# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models


class InnovaCncMachineProfile(models.Model):
    _name = 'innova.cnc.machine.profile'
    _description = 'Perfil de Máquina / Post-Procesador CNC'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Secuencia', default=10)
    name = fields.Char(string='Nombre de Máquina / Post-Procesador', required=True)
    code = fields.Char(string='Código Técnico', required=True, index=True)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        'res.company',
        string='Compañía',
        default=lambda self: self.env.company,
        required=True,
    )

    manufacturer = fields.Selection([
        ('elumatec_elucad', 'Elumatec (EluCad)'),
        ('yilmaz', 'Yilmaz (DC-421 / ACK)'),
        ('emmegi', 'Emmegi (Cutting List)'),
        ('fom_industrie', 'Fom Industrie (FomBlitz / FomCali)'),
        ('haffner', 'Haffner (DGS)'),
        ('generic_csv', 'Genérico Tabular (CSV / TXT)'),
    ], string='Fabricante CNC', default='elumatec_elucad', required=True)

    file_format = fields.Selection([
        ('xml', 'XML Nativo (.xml)'),
        ('csv', 'CSV Delimitado (.csv)'),
        ('txt', 'Texto Plano Máquina (.txt)'),
    ], string='Formato de Archivo', default='xml', required=True)

    delimiter = fields.Char(string='Separador de Columnas', default=';', size=3)
    decimal_separator = fields.Selection([
        ('.', 'Punto Decimal (.)'),
        (',', 'Coma Decimal (,)'),
    ], string='Separador Decimal', default='.', required=True)
    encoding = fields.Selection([
        ('utf-8', 'UTF-8'),
        ('latin-1', 'ISO-8859-1 / Latin-1 (ANSI)'),
    ], string='Codificación', default='utf-8', required=True)

    include_header = fields.Boolean(string='Incluir Cabecera en CSV/TXT', default=True)
    auto_ensure_labels = fields.Boolean(
        string='Generar / Vincular Códigos QR de Etiquetadora',
        default=True,
        help='Si una pieza aún no tiene etiqueta QR en innova_workshop_labels, crea el lote automáticamente para incrustar el código de barras exacto.',
    )
    notes = fields.Text(string='Notas de Configuración en Máquina')

    @api.onchange('manufacturer')
    def _onchange_manufacturer(self):
        defaults = {
            'elumatec_elucad': ('xml', ';', '.'),
            'yilmaz': ('csv', ';', '.'),
            'emmegi': ('xml', ';', '.'),
            'fom_industrie': ('txt', '|', '.'),
            'haffner': ('csv', ',', '.'),
            'generic_csv': ('csv', ';', '.'),
        }
        if self.manufacturer in defaults:
            fmt, delim, dec = defaults[self.manufacturer]
            self.file_format = fmt
            self.delimiter = delim
            self.decimal_separator = dec

    @api.model
    def _ensure_default_cnc_machines(self):
        """Idempotently seed 5 standard CNC post-processor profiles."""
        machines = [
            (10, 'Elumatec EluCad (XML Nativo)', 'ELUCAD_XML', 'elumatec_elucad', 'xml', ';', '.', 'utf-8', True),
            (20, 'Yilmaz DC-421 / ACK (CSV ;)', 'YILMAZ_CSV', 'yilmaz', 'csv', ';', '.', 'utf-8', True),
            (30, 'Emmegi Cutting List (XML Nativo)', 'EMMEGI_XML', 'emmegi', 'xml', ';', '.', 'utf-8', True),
            (40, 'Fom Industrie FomBlitz / FomCali (TXT |)', 'FOM_TXT', 'fom_industrie', 'txt', '|', '.', 'utf-8', True),
            (50, 'Haffner DGS Tronzadora (CSV ,)', 'HAFFNER_CSV', 'haffner', 'csv', ',', '.', 'utf-8', True),
        ]
        for seq, name, code, mfg, fmt, delim, dec, enc, hdr in machines:
            if not self.search([('code', '=', code)], limit=1):
                self.create({
                    'sequence': seq,
                    'name': name,
                    'code': code,
                    'manufacturer': mfg,
                    'file_format': fmt,
                    'delimiter': delim,
                    'decimal_separator': dec,
                    'encoding': enc,
                    'include_header': hdr,
                    'auto_ensure_labels': True,
                })
        return True
