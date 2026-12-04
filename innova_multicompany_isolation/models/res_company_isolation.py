# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _


class ResCompanyInnovaIsolation(models.Model):
    _inherit = 'res.company'

    innova_isolation_mode = fields.Selection([
        ('strict', 'Aislamiento Total (Solo ve sus propios datos)'),
        ('shared_catalog', 'Catálogo Técnico Compartido (Series globales + Operaciones aisladas)'),
    ], string='Modo Aislamiento 540 Innova', default='strict', required=True)
    innova_auto_provision_done = fields.Boolean(
        string='Entorno Inicializado',
        readonly=True,
        default=False,
    )
    innova_scrap_location_id = fields.Many2one(
        'stock.location',
        string='Ubicación Retazos Aprovechables',
        readonly=True,
    )
    innova_template_company_id = fields.Many2one(
        'res.company',
        string='Empresa Plantilla para Clonar Catálogo',
        help='Si se indica, al inicializar esta empresa se clonarán las series técnicas desde la empresa plantilla.',
    )
    innova_provision_log = fields.Text(
        string='Bitácora de Aprovisionamiento Multi-Empresa',
        readonly=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        companies = super().create(vals_list)
        for company in companies:
            company.sudo().action_provision_new_company_environment()
        return companies

    def action_provision_new_company_environment(self):
        """Provision warehouse offcut location, sequences, MES stations, and optional catalog clone."""
        for company in self:
            logs = [f"[{fields.Datetime.now()}] Inicializando entorno aislado para: {company.name}"]

            # 1. Warehouse & dedicated Scrap / Offcuts internal location
            warehouse = self.env['stock.warehouse'].sudo().search([('company_id', '=', company.id)], limit=1)
            if warehouse and warehouse.lot_stock_id:
                scrap_loc = self.env['stock.location'].sudo().search([
                    ('company_id', '=', company.id),
                    ('location_id', '=', warehouse.lot_stock_id.id),
                    ('name', 'ilike', 'Retazos'),
                ], limit=1)
                if not scrap_loc:
                    scrap_loc = self.env['stock.location'].sudo().create({
                        'name': 'Retazos Aprovechables',
                        'usage': 'internal',
                        'location_id': warehouse.lot_stock_id.id,
                        'company_id': company.id,
                    })
                company.innova_scrap_location_id = scrap_loc.id
                logs.append(f"• Ubicación física de retazos creada/vinculada: {scrap_loc.complete_name}")

            # 2. Dedicated company sequences
            seq_specs = [
                ('innova.scheme.design.seq', f'Diseños Ingeniería ({company.name})', 'DIS-%(year)s-', 5),
                ('innova.offcut.lot.seq', f'Lotes Retazos QR ({company.name})', 'RET-%(year)s-', 5),
            ]
            for code, s_name, prefix, pad in seq_specs:
                existing_seq = self.env['ir.sequence'].sudo().search([
                    ('code', '=', code),
                    ('company_id', '=', company.id),
                ], limit=1)
                if not existing_seq:
                    self.env['ir.sequence'].sudo().create({
                        'name': s_name,
                        'code': code,
                        'prefix': prefix,
                        'padding': pad,
                        'company_id': company.id,
                    })
            logs.append("• Secuencias operativas dedicadas configuradas.")

            # 3. Optional MES Workstations if innova_shopfloor_mes_kiosk is installed
            if 'innova.shopfloor.station' in self.env:
                Station = self.env['innova.shopfloor.station'].sudo()
                if 'company_id' in Station._fields:
                    existing_st = Station.search_count([('company_id', '=', company.id)])
                    if not existing_st:
                        defaults = [
                            (10, '01 - Tronzadora Doble Cabezal (Corte)', 'CORTE', 'cutting', 4),
                            (20, '02 - Centro Mecanizado CNC', 'CNC', 'machining', 2),
                            (30, '03 - Banco de Armado y Escuadras', 'ARMADO', 'assembly', 3),
                            (40, '04 - Línea DVH y Acristalamiento', 'ACRISTAL', 'glazing', 10),
                            (50, '05 - Control de Calidad y Embalaje', 'EMBALAJE', 'packing', 7),
                        ]
                        for seq, st_name, st_code, st_stage, col in defaults:
                            Station.create({
                                'sequence': seq,
                                'name': st_name,
                                'code': st_code,
                                'station_stage': st_stage,
                                'color': col,
                                'company_id': company.id,
                            })
                        logs.append("• 5 Estaciones MES de planta creadas exclusivamente para esta empresa.")

            # 4. Clone series from template company if requested
            if company.innova_template_company_id and 'product.serie' in self.env:
                Serie = self.env['product.serie'].sudo()
                if 'company_id' in Serie._fields:
                    tpl_series = Serie.search([('company_id', '=', company.innova_template_company_id.id)])
                    cloned = 0
                    for s in tpl_series:
                        already = Serie.search([('name', '=', s.name), ('company_id', '=', company.id)], limit=1)
                        if not already:
                            s.copy({'company_id': company.id})
                            cloned += 1
                    logs.append(f"• Series técnicas clonadas desde {company.innova_template_company_id.name}: {cloned}")

            company.write({
                'innova_auto_provision_done': True,
                'innova_provision_log': "\n".join(logs),
            })
