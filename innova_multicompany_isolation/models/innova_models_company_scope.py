# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _


class ProductSchemeDesignCompanyScope(models.Model):
    _inherit = 'product.scheme.design'

    company_id = fields.Many2one(
        'res.company',
        string='Empresa',
        default=lambda self: self.env.company,
        required=True,
        index=True,
    )


class ProductSerieCompanyScope(models.Model):
    _inherit = 'product.serie'

    company_id = fields.Many2one(
        'res.company',
        string='Empresa',
        default=lambda self: self.env.company,
        index=True,
        help='Dejar vacío solo si la serie debe ser compartida globalmente en modo Catálogo Compartido.',
    )


class InnovaCompanyIsolationAudit(models.TransientModel):
    _name = 'innova.company.isolation.audit'
    _description = 'Consola de Auditoría y Saneamiento Multi-Empresa'

    target_company_id = fields.Many2one(
        'res.company',
        string='Empresa Destino para Registros Huérfanos',
        required=True,
        default=lambda self: self.env.company,
    )
    include_partners = fields.Boolean(
        string='Asignar también Contactos (Clientes/Proveedores) sin empresa',
        default=False,
    )
    audit_report = fields.Text(string='Resultado de Auditoría Multi-Empresa', readonly=True)

    def action_audit_only(self):
        self.ensure_one()
        self.audit_report = self._run_audit_or_fix(apply_fix=False)
        return {
            'type': 'ir.actions.act_window',
            'name': _('Consola Control Aislamiento Multi-Empresa'),
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'new',
        }

    def action_audit_and_assign_orphan_records(self):
        self.ensure_one()
        self.audit_report = self._run_audit_or_fix(apply_fix=True)
        return {
            'type': 'ir.actions.act_window',
            'name': _('Consola Control Aislamiento Multi-Empresa'),
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'new',
        }

    def _run_audit_or_fix(self, apply_fix=False):
        target = self.target_company_id
        models_to_check = [
            ('product.scheme.design', 'Diseños de Ingeniería'),
            ('product.serie', 'Series y Sistemas'),
            ('innova.shopfloor.station', 'Estaciones MES Planta'),
            ('innova.shopfloor.scan.log', 'Bitácora Escaneos MES'),
            ('innova.shopfloor.breakage.ticket', 'Tickets Rotura Planta'),
            ('innova.dealer.quote', 'Cotizaciones Portal B2B'),
        ]
        if self.include_partners:
            models_to_check.append(('res.partner', 'Contactos (Clientes / Proveedores)'))

        lines = [
            f"Auditoría Multi-Empresa ({'SANEAMIENTO APLICADO' if apply_fix else 'SOLO DIAGNÓSTICO'})",
            f"Empresa destino: {target.name} (ID={target.id})",
            "-" * 60,
        ]
        total_orphans = 0
        for m_name, label in models_to_check:
            if m_name not in self.env:
                continue
            Model = self.env[m_name].sudo()
            if 'company_id' not in Model._fields:
                continue
            dom = [('company_id', '=', False)]
            if m_name == 'res.partner':
                dom.append(('is_company', '=', True))
            orphans = Model.search(dom)
            cnt = len(orphans)
            total_orphans += cnt
            if apply_fix and cnt:
                orphans.write({'company_id': target.id})
                lines.append(f"• {label} ({m_name}): {cnt} registros huérfanos -> ASIGNADOS a {target.name}")
            else:
                lines.append(f"• {label} ({m_name}): {cnt} registros sin empresa asignada")

        lines.append("-" * 60)
        lines.append(f"Total registros detectados sin company_id: {total_orphans}")
        return "\n".join(lines)
