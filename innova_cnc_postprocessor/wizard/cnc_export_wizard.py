# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class InnovaCncExportWizard(models.TransientModel):
    _name = 'innova.cnc.export.wizard'
    _description = 'Asistente de Exportación CNC para Tronzadora'

    machine_id = fields.Many2one(
        'innova.cnc.machine.profile',
        string='Máquina / Post-Procesador CNC',
        required=True,
    )
    manufacturer = fields.Selection(related='machine_id.manufacturer', string='Fabricante', readonly=True)
    file_format = fields.Selection(related='machine_id.file_format', string='Formato', readonly=True)

    sale_order_id = fields.Many2one('sale.order', string='Pedido / Obra')
    production_ids = fields.Many2many('mrp.production', string='Órdenes de Fabricación')

    preview_mo_count = fields.Integer(string='Órdenes de Fabricación', compute='_compute_preview_counts')
    preview_cut_count = fields.Integer(string='Piezas de Perfil a Cortar', compute='_compute_preview_counts')

    @api.model
    def default_get(self, fields_list):
        self.env['innova.cnc.machine.profile'].sudo()._ensure_default_cnc_machines()
        res = super().default_get(fields_list)
        if not res.get('machine_id'):
            m_rec = self.env['innova.cnc.machine.profile'].sudo().search([], limit=1)
            if m_rec:
                res['machine_id'] = m_rec.id
        return res

    @api.depends('sale_order_id', 'production_ids')
    def _compute_preview_counts(self):
        for rec in self:
            rec.preview_mo_count = len(rec.production_ids)
            total_cuts = 0
            if rec.production_ids:
                for mo in rec.production_ids:
                    sc = getattr(mo, 'innova_scheme_id', False)
                    if sc:
                        qty = max(1, int(round(mo.product_qty or 1)))
                        for sl in sc.line_ids:
                            if sl.component_type == 'perfil' and sl.product_id:
                                total_cuts += qty * max(1, int(sl.multiplier or 1))
            elif rec.sale_order_id:
                for line in rec.sale_order_id.order_line.filtered(lambda l: l.innova_scheme_id):
                    qty = max(1, int(round(line.product_uom_qty or 1)))
                    for sl in line.innova_scheme_id.line_ids:
                        if sl.component_type == 'perfil' and sl.product_id:
                            total_cuts += qty * max(1, int(sl.multiplier or 1))
            rec.preview_cut_count = total_cuts

    def _create_and_run_job(self):
        self.ensure_one()
        if not self.sale_order_id and not self.production_ids:
            raise UserError(_('Debe indicar un Pedido / Obra o al menos una Orden de Fabricación.'))
        job = self.env['innova.cnc.export.job'].create({
            'machine_id': self.machine_id.id,
            'sale_order_id': self.sale_order_id.id if self.sale_order_id else False,
            'production_ids': [(6, 0, self.production_ids.ids)] if self.production_ids else False,
        })
        job.action_generate_cnc_export()
        return job

    def action_generate_and_download(self):
        job = self._create_and_run_job()
        return job.action_download_cnc_file()

    def action_generate_and_open_job(self):
        job = self._create_and_run_job()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Lote de Exportación CNC'),
            'res_model': 'innova.cnc.export.job',
            'res_id': job.id,
            'view_mode': 'form',
            'target': 'current',
        }
