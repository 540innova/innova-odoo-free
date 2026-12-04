# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import ast
import hashlib
import json
import os
import subprocess
from odoo import api, fields, models
from odoo.tools.translate import _ as _t


class InnovaDevLog(models.Model):
    _name = 'innova.dev.log'
    _description = 'Bitácora de Desarrollo, Prompts y Evidencias 540 Innova'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'log_date desc, id desc'

    name = fields.Char(string='Referencia', required=True, copy=False, readonly=True, default='Nuevo')
    title = fields.Char(string='Título del Cambio / Hito', required=True, tracking=True)
    log_date = fields.Datetime(string='Fecha y Hora', required=True, default=fields.Datetime.now, index=True, tracking=True)

    module_name = fields.Char(string='Módulo Afectado', default='innova_pro_enterprise', index=True, tracking=True)
    module_version = fields.Char(string='Versión Módulo', readonly=True)
    change_type = fields.Selection([
        ('feature', 'Nueva Funcionalidad / Módulo'),
        ('integration', 'Integración entre Módulos / IA'),
        ('bugfix', 'Corrección de Error (Bugfix)'),
        ('ui_ux', 'Interfaz OWL / Vistas XML'),
        ('refactor', 'Optimización / Refactorización'),
        ('audit', 'Auditoría / Escaneo Automático'),
    ], string='Tipo de Cambio', default='feature', required=True, index=True, tracking=True)

    source_mode = fields.Selection([
        ('manual', 'Registro Manual / Prompt IA'),
        ('auto_scan', 'Detección Automática de Archivos / Git'),
    ], string='Origen', default='manual', required=True, index=True)

    state = fields.Selection([
        ('draft', 'En Desarrollo'),
        ('verified', 'Verificado en Pruebas'),
        ('deployed', 'Desplegado en Producción'),
    ], string='Estado', default='deployed', required=True, tracking=True)

    author_id = fields.Many2one('res.users', string='Responsable', default=lambda self: self.env.user, tracking=True)
    prompt_text = fields.Text(string='Prompt / Requerimiento Solicitado')
    solution_summary = fields.Text(string='Análisis, Diseño y Solución Aplicada')
    changed_files_text = fields.Text(string='Archivos Creados / Modificados / Eliminados')
    technical_notes = fields.Html(string='Documentación Técnica Detallada')

    screenshot_ids = fields.One2many('innova.dev.screenshot', 'log_id', string='Capturas de Pantalla y Evidencias')
    screenshot_count = fields.Integer(string='Capturas', compute='_compute_screenshot_count', store=True)
    has_screenshots = fields.Boolean(string='Tiene Capturas', compute='_compute_screenshot_count', store=True)

    @api.depends('screenshot_ids')
    def _compute_screenshot_count(self):
        for rec in self:
            cnt = len(rec.screenshot_ids)
            rec.screenshot_count = cnt
            rec.has_screenshots = cnt > 0

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nuevo') == 'Nuevo':
                vals['name'] = self.env['ir.sequence'].next_by_code('innova.dev.log') or 'DEV-NEW'
        return super().create(vals_list)

    @api.model
    def action_scan_system_changes(self, *args, **kwargs):
        """Escanea /opt/odoo/modulos/innova_*, compara hashes SHA-256 contra la última instantánea y documenta los cambios."""
        mods_root = '/opt/odoo/modulos'
        if not os.path.isdir(mods_root):
            return False

        Snapshot = self.env['innova.dev.snapshot'].sudo()
        last_snap = Snapshot.search([], order='id desc', limit=1)
        prev_map = json.loads(last_snap.file_hashes_json or '{}') if last_snap else {}

        curr_map = {}
        mod_versions = {}
        exts = ('.py', '.xml', '.js', '.scss', '.csv')

        for entry in sorted(os.listdir(mods_root)):
            mod_path = os.path.join(mods_root, entry)
            if not entry.startswith('innova_') or not os.path.isdir(mod_path):
                continue
            man_fp = os.path.join(mod_path, '__manifest__.py')
            if os.path.isfile(man_fp):
                try:
                    mdata = ast.literal_eval(open(man_fp, encoding='utf-8').read())
                    mod_versions[entry] = mdata.get('version', '17.0.1.0.0')
                except Exception:
                    mod_versions[entry] = '17.0'

            for r, _, files in os.walk(mod_path):
                if '__pycache__' in r:
                    continue
                for fn in sorted(files):
                    if not fn.endswith(exts):
                        continue
                    fp = os.path.join(r, fn)
                    rel = os.path.relpath(fp, mods_root)
                    try:
                        h = hashlib.sha256(open(fp, 'rb').read()).hexdigest()
                        curr_map[rel] = h
                    except Exception:
                        pass

        # Detectar diferencias agrupadas por módulo
        changes_by_mod = {}
        for rel, h in curr_map.items():
            mod = rel.split('/', 1)[0]
            if rel not in prev_map:
                changes_by_mod.setdefault(mod, {'added': [], 'modified': [], 'deleted': []})['added'].append(rel)
            elif prev_map[rel] != h:
                changes_by_mod.setdefault(mod, {'added': [], 'modified': [], 'deleted': []})['modified'].append(rel)

        for rel in prev_map:
            if rel not in curr_map:
                mod = rel.split('/', 1)[0]
                changes_by_mod.setdefault(mod, {'added': [], 'modified': [], 'deleted': []})['deleted'].append(rel)

        git_log_txt = ''
        if os.path.isdir(os.path.join(mods_root, '.git')):
            try:
                git_log_txt = subprocess.check_output(
                    ['git', '-C', mods_root, 'log', '-n', '5', '--oneline'],
                    stderr=subprocess.DEVNULL,
                ).decode('utf-8', errors='ignore')
            except Exception:
                git_log_txt = ''

        if not last_snap:
            self.create({
                'title': _t('Línea Base Inicial del Ecosistema (%s módulos, %s archivos)') % (len(mod_versions), len(curr_map)),
                'module_name': 'innova_pro_enterprise',
                'module_version': mod_versions.get('innova_pro_enterprise', '17.0'),
                'change_type': 'audit',
                'source_mode': 'auto_scan',
                'state': 'deployed',
                'solution_summary': _t('Instantánea inicial registrada automáticamente con %s módulos innova_* en disco.') % len(mod_versions),
                'changed_files_text': '\n'.join(f"• {m} (v{v})" for m, v in sorted(mod_versions.items())),
            })
        else:
            for mod, diff in sorted(changes_by_mod.items()):
                lines = []
                for f in diff['added']:
                    lines.append(f"[NUEVO] {f}")
                for f in diff['modified']:
                    lines.append(f"[MODIFICADO] {f}")
                for f in diff['deleted']:
                    lines.append(f"[ELIMINADO] {f}")
                if git_log_txt:
                    lines.append("\nÚltimos commits Git:\n" + git_log_txt.strip())

                tot = len(diff['added']) + len(diff['modified']) + len(diff['deleted'])
                self.create({
                    'title': _t('Actualización Automática en %s (%s archivos cambiados)') % (mod, tot),
                    'module_name': mod,
                    'module_version': mod_versions.get(mod, ''),
                    'change_type': 'audit',
                    'source_mode': 'auto_scan',
                    'state': 'deployed',
                    'solution_summary': _t('Detección automática: %s nuevos, %s modificados, %s eliminados.') % (
                        len(diff['added']), len(diff['modified']), len(diff['deleted'])
                    ),
                    'changed_files_text': '\n'.join(lines),
                })

        Snapshot.create({
            'scan_date': fields.Datetime.now(),
            'modules_count': len(mod_versions),
            'files_count': len(curr_map),
            'file_hashes_json': json.dumps(curr_map),
        })

        return {
            'type': 'ir.actions.act_window',
            'name': _t('Bitácora Automatizada de Desarrollo 540'),
            'res_model': 'innova.dev.log',
            'view_mode': 'tree,kanban,form,pivot',
            'target': 'current',
        }


class InnovaDevScreenshot(models.Model):
    _name = 'innova.dev.screenshot'
    _description = 'Captura de Pantalla / Evidencia de Desarrollo'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Orden', default=10)
    log_id = fields.Many2one('innova.dev.log', string='Registro Desarrollo', required=True, ondelete='cascade')
    name = fields.Char(string='Título de la Captura', required=True, default='Captura de Pantalla')
    image = fields.Image(string='Captura de Pantalla', max_width=1920, max_height=1080, required=True)
    caption = fields.Text(string='Descripción / Observación Visual')


class InnovaDevSnapshot(models.Model):
    _name = 'innova.dev.snapshot'
    _description = 'Instantánea SHA-256 de Módulos del Sistema'
    _order = 'id desc'

    scan_date = fields.Datetime(string='Fecha Escaneo', default=fields.Datetime.now, required=True)
    modules_count = fields.Integer(string='Módulos Escaneados')
    files_count = fields.Integer(string='Archivos Indexados')
    file_hashes_json = fields.Text(string='Mapa SHA-256 (JSON)')
