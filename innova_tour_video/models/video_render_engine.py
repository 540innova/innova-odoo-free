# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import asyncio
import base64
import json
import os
import shutil
import subprocess
import tempfile
import textwrap
from markupsafe import Markup
from odoo import api, fields, models, _


def _format_srt_timestamp(seconds_val):
    total_ms = max(0, int(round(float(seconds_val) * 1000.0)))
    hrs = total_ms // 3600000
    rem = total_ms % 3600000
    mins = rem // 60000
    rem = rem % 60000
    secs = rem // 1000
    ms = rem % 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _hex_to_ass_color(hex_color, opacity=1.0):
    h = (hex_color or '#FFFFFF').strip().lstrip('#')
    if len(h) != 6:
        h = 'FFFFFF'
    r, g, b = h[0:2], h[2:4], h[4:6]
    alpha = int(round((1.0 - max(0.0, min(1.0, float(opacity)))) * 255.0))
    return f"&H{alpha:02X}{b}{g}{r}".upper()


class InnovaTourVideoRenderEngine(models.Model):
    _inherit = 'innova.tour.video.project'

    @api.model
    def _ass_color_helper(self, hex_color, opacity=1.0):
        return _hex_to_ass_color(hex_color, opacity)

    def _interpolate_script_tokens(self, raw_text, record_name=''):
        """Reemplaza variables {{...}} en títulos y guiones usando los parámetros del proyecto."""
        if not raw_text:
            return ''
        partner = self.param_partner_id or self.env.company.partner_id
        serie_name = self.param_serie_id.display_name if self.param_serie_id else 'Línea 25 / Serie Europea'
        replacements = {
            '{{company_name}}': self.env.company.name or '540 Innova',
            '{{partner_name}}': partner.display_name or 'Cliente Corporativo',
            '{{serie_name}}': serie_name,
            '{{width_mm}}': f"{int(round(self.param_width_mm or 1500))}",
            '{{height_mm}}': f"{int(round(self.param_height_mm or 1200))}",
            '{{record_name}}': record_name or self.sequence_code or '',
        }
        out = str(raw_text)
        for token, val in replacements.items():
            out = out.replace(token, val)
        return out

    def _resolve_scheme_product_variant(self, scheme):
        for fname in ('product_id', 'product_variant_id', 'product_tmpl_id', 'product_template_id'):
            if fname in scheme._fields and scheme[fname]:
                val = scheme[fname]
                return val.product_variant_id if val._name == 'product.template' else val
        if hasattr(scheme, 'action_generate_quotation'):
            try:
                scheme.action_generate_quotation()
                for fname in ('product_id', 'product_variant_id', 'product_tmpl_id', 'product_template_id'):
                    if fname in scheme._fields and scheme[fname]:
                        val = scheme[fname]
                        return val.product_variant_id if val._name == 'product.template' else val
            except Exception:
                pass
        return self.env['product.product'].create({
            'name': scheme.name or 'Abertura Paramétrica 540 Innova',
            'type': 'product',
            'sale_ok': True,
            'purchase_ok': False,
            'list_price': max(100.0, float(getattr(scheme, 'suggested_price', 1250.0) or 1250.0)),
        })

    def _smart_find_record_url(self, model_name, view_type='form', fallback_action_xmlid=False):
        cid = self.env.company.id
        if model_name in self.env:
            rec = self.env[model_name].search([], order='id desc', limit=1)
            if rec:
                return f"/web#id={rec.id}&cids={cid}&model={model_name}&view_type={view_type}", rec.id
            return f"/web#cids={cid}&model={model_name}&view_type=list", 0
        if fallback_action_xmlid:
            act = self.env.ref(fallback_action_xmlid, raise_if_not_found=False)
            if act:
                return f"/web#action={act.id}&cids={cid}", 0
        return f"/web#cids={cid}", 0

    def _build_smart_scenes_vals(self):
        self.ensure_one()
        cid = self.env.company.id

        # 1. Si el usuario eligió una Plantilla de Guion Personalizada, construir desde ella interpolando variables
        tpl = self.script_template_id
        if not tpl and self.tour_scope:
            domain = [('tour_scope', '=', self.tour_scope), ('active', '=', True)]
            if self.target_ir_module_id:
                tpl = self.env['innova.tour.script.template'].search(
                    domain + [('ir_module_id', '=', self.target_ir_module_id.id)], limit=1
                )
            if not tpl:
                tpl = self.env['innova.tour.script.template'].search(domain, limit=1)

        if tpl and tpl.line_ids:
            scenes = []
            for ln in tpl.line_ids:
                url_m, rid_m = self._smart_find_record_url(ln.target_model_name, view_type=ln.view_mode or 'form')
                rec_label = ''
                if rid_m and ln.target_model_name in self.env:
                    rec_label = self.env[ln.target_model_name].browse(rid_m).display_name or ''
                scenes.append({
                    'sequence': ln.sequence,
                    'stage_code': ln.stage_code,
                    'name': self._interpolate_script_tokens(ln.name, rec_label),
                    'narration_text': self._interpolate_script_tokens(ln.narration_text, rec_label),
                    'target_menu_or_url': url_m,
                    'target_model_name': ln.target_model_name,
                    'target_res_id': rid_m if ln.view_mode == 'form' else 0,
                    'view_mode': ln.view_mode or 'form',
                    'auto_create_tx': ln.auto_create_tx,
                    'default_vals_json': ln.default_vals_json or '{}',
                    'min_duration_sec': ln.min_duration_sec or 7.0,
                    'highlight_selector': ln.highlight_selector or '.o_form_sheet, .o_list_view',
                    'click_action_selector': ln.click_action_selector or '',
                })
            return scenes

        # 2. Generación inteligente por Scope cuando no hay plantilla guardada
        scope = self.tour_scope or 'innova_e2e'
        w_str = int(round(self.param_width_mm or 1500))
        h_str = int(round(self.param_height_mm or 1200))
        partner_name = (self.param_partner_id or self.env.company.partner_id).display_name
        serie_name = self.param_serie_id.display_name if self.param_serie_id else 'Línea 25'
        scenes = []

        if scope == 'innova_e2e':
            u1, id1 = self._smart_find_record_url('product.scheme.design')
            u2, id2 = self._smart_find_record_url('sale.order')
            u4, id4 = self._smart_find_record_url('purchase.order')
            u5, id5 = self._smart_find_record_url('mrp.production')
            scenes = [
                {'sequence': 10, 'stage_code': 'engineering', 'name': f'1. Diseño Paramétrico ({serie_name} · {w_str}×{h_str} mm)',
                 'narration_text': f'En 540 Innova Pro Enterprise configuramos el diseño para {partner_name} usando {serie_name} de {w_str} por {h_str} milímetros con cálculo matemático AST.',
                 'target_menu_or_url': u1, 'target_model_name': 'product.scheme.design', 'target_res_id': id1, 'view_mode': 'form',
                 'min_duration_sec': 7.5, 'highlight_selector': '.o_form_sheet'},
                {'sequence': 20, 'stage_code': 'quotation', 'name': f'2. Cotización Comercial para {partner_name}',
                 'narration_text': f'Generamos automáticamente la cotización comercial para {partner_name} con despiece de perfiles, vidrios DVH, herrajes y margen calculado en tiempo real.',
                 'target_menu_or_url': u2, 'target_model_name': 'sale.order', 'target_res_id': id2, 'view_mode': 'form',
                 'min_duration_sec': 7.0, 'highlight_selector': '.o_form_statusbar'},
                {'sequence': 30, 'stage_code': 'approval', 'name': '3. Confirmación de Pedido y Reglas de Stock',
                 'narration_text': 'Confirmamos el pedido de venta y el sistema verifica disponibilidad por color, disparando las necesidades de compra y producción.',
                 'target_menu_or_url': u2, 'target_model_name': 'sale.order', 'target_res_id': id2, 'view_mode': 'form',
                 'min_duration_sec': 6.5, 'highlight_selector': '.o_field_widget[name="state"]'},
                {'sequence': 40, 'stage_code': 'purchasing', 'name': '4. Orden de Compra de Insumos Faltantes',
                 'narration_text': 'Para los materiales sin stock disponible, Odoo genera y confirma la orden de compra al proveedor habitual evitando demoras en planta.',
                 'target_menu_or_url': u4, 'target_model_name': 'purchase.order', 'target_res_id': id4, 'view_mode': 'form',
                 'min_duration_sec': 7.0, 'highlight_selector': '.o_form_statusbar'},
                {'sequence': 50, 'stage_code': 'manufacturing', 'name': '5. Orden de Producción MRP y Taller',
                 'narration_text': 'Lanzamos la orden de fabricación en planta con lista de materiales exacta, optimización de cortes 1D/2D y control en kiosco de taller.',
                 'target_menu_or_url': u5, 'target_model_name': 'mrp.production', 'target_res_id': id5, 'view_mode': 'form',
                 'min_duration_sec': 7.5, 'highlight_selector': '.o_form_statusbar'},
            ]
        elif scope in ('innova_workbench_3d', 'innova_structural_thermal'):
            u1, id1 = self._smart_find_record_url('product.scheme.design')
            scenes = [
                {'sequence': 10, 'stage_code': 'engineering', 'name': f'1. Workbench 3 Paneles y CAD 3D ({serie_name})',
                 'narration_text': f'Exploramos el Workbench de 3 paneles para {serie_name} ({w_str}×{h_str} mm): geometría a la izquierda, plano SVG 2D/3D al centro y herrajes a la derecha.',
                 'target_menu_or_url': u1, 'target_model_name': 'product.scheme.design', 'target_res_id': id1, 'view_mode': 'form',
                 'min_duration_sec': 8.0, 'highlight_selector': '.o_form_sheet'},
                {'sequence': 20, 'stage_code': 'engineering', 'name': '2. Verificación Estructural Viento (Ix) y Lab Térmico DVH',
                 'narration_text': 'Validamos la inercia estructural frente a carga de viento Ix, compatibilidad vidrio-canaleta Ee, transmitancia térmica Uw y aislamiento acústico Rw.',
                 'target_menu_or_url': u1, 'target_model_name': 'product.scheme.design', 'target_res_id': id1, 'view_mode': 'form',
                 'min_duration_sec': 8.0, 'highlight_selector': '.o_notebook'},
            ]
        elif scope == 'innova_nesting_offcuts':
            u1, id1 = self._smart_find_record_url('product.scheme.design')
            u_st, id_st = self._smart_find_record_url('stock.quant', view_type='list')
            scenes = [
                {'sequence': 10, 'stage_code': 'engineering', 'name': '1. Nesting 2D de Vidrio (Guillotine Cut SVG)',
                 'narration_text': 'El motor de Nesting 2D optimiza los cortes de vidrio sobre planchas estándar mediante algoritmo guillotina y semáforo de aprovechamiento.',
                 'target_menu_or_url': u1, 'target_model_name': 'product.scheme.design', 'target_res_id': id1, 'view_mode': 'form',
                 'min_duration_sec': 8.0, 'highlight_selector': '.o_notebook'},
                {'sequence': 20, 'stage_code': 'native_view', 'name': '2. Inventario de Retazos Físicos Reutilizables',
                 'narration_text': 'Los sobrantes útiles de aluminio y PVC quedan inventariados en almacén para priorizar su reutilización automática en nuevos cortes.',
                 'target_menu_or_url': u_st, 'target_model_name': 'stock.quant', 'target_res_id': 0, 'view_mode': 'list',
                 'min_duration_sec': 7.5, 'highlight_selector': '.o_list_view'},
            ]
        elif scope in ('innova_mobile_voice', 'innova_b2b_portal'):
            u_so, id_so = self._smart_find_record_url('sale.order')
            scenes = [
                {'sequence': 10, 'stage_code': 'quotation', 'name': f'1. Cotización Ágil y Portal B2B ({partner_name})',
                 'narration_text': f'Desde obra o desde el portal B2B de distribuidores generamos cotizaciones paramétricas para {partner_name} con envío directo en PDF por WhatsApp.',
                 'target_menu_or_url': u_so, 'target_model_name': 'sale.order', 'target_res_id': id_so, 'view_mode': 'form',
                 'min_duration_sec': 8.0, 'highlight_selector': '.o_form_sheet'},
                {'sequence': 20, 'stage_code': 'approval', 'name': '2. Aprobación Comercial y Pase a Fábrica',
                 'narration_text': 'Con un toque el presupuesto se convierte en pedido firme sincronizado con producción y compras.',
                 'target_menu_or_url': u_so, 'target_model_name': 'sale.order', 'target_res_id': id_so, 'view_mode': 'form',
                 'min_duration_sec': 7.0, 'highlight_selector': '.o_form_statusbar'},
            ]
        elif scope == 'innova_cnc_mes':
            u_mo, id_mo = self._smart_find_record_url('mrp.production')
            scenes = [
                {'sequence': 10, 'stage_code': 'manufacturing', 'name': '1. Postprocesador CNC y Mecanizados Automáticos',
                 'narration_text': 'Exportamos listas de corte y mecanizados de desagües y cerraduras directamente hacia centros de mecanizado y tronzadoras CNC.',
                 'target_menu_or_url': u_mo, 'target_model_name': 'mrp.production', 'target_res_id': id_mo, 'view_mode': 'form',
                 'min_duration_sec': 8.0, 'highlight_selector': '.o_form_sheet'},
                {'sequence': 20, 'stage_code': 'manufacturing', 'name': '2. Control de Planta MES y Etiquetas QR',
                 'narration_text': 'Cada estación escanea etiquetas QR para registrar avances en tiempo real, controlar eficiencia OEE y disparar recortes ante roturas.',
                 'target_menu_or_url': u_mo, 'target_model_name': 'mrp.production', 'target_res_id': id_mo, 'view_mode': 'form',
                 'min_duration_sec': 7.5, 'highlight_selector': '.o_form_statusbar'},
            ]
        elif scope == 'innova_express_tiers':
            u_cfg, id_cfg = self._smart_find_record_url('res.company')
            scenes = [
                {'sequence': 10, 'stage_code': 'native_view', 'name': '1. Modos Express, Estándar e Ingeniería en 1 Clic',
                 'narration_text': 'Con Innova Express UX cada rol trabaja con su interfaz ideal: Modo Express para ventas rápidas y Modo Experto para ingeniería total.',
                 'target_menu_or_url': u_cfg, 'target_model_name': 'res.company', 'target_res_id': id_cfg, 'view_mode': 'form',
                 'min_duration_sec': 8.0, 'highlight_selector': '.o_form_sheet'},
                {'sequence': 20, 'stage_code': 'native_view', 'name': '2. Escalamiento Comercial: Taller → Fábrica → Industrial',
                 'narration_text': 'Escala de Plan Taller a Fábrica e Industrial sobre la misma base de datos Odoo sin migraciones ni pérdida de información.',
                 'target_menu_or_url': u_cfg, 'target_model_name': 'res.company', 'target_res_id': id_cfg, 'view_mode': 'form',
                 'min_duration_sec': 7.5, 'highlight_selector': '.o_form_sheet'},
            ]
        elif scope in ('innova_siat_costing', 'odoo_sales_crm'):
            u_crm, id_crm = self._smart_find_record_url('crm.lead')
            u_so, id_so = self._smart_find_record_url('sale.order')
            u_inv, id_inv = self._smart_find_record_url('account.move')
            scenes = [
                {'sequence': 10, 'stage_code': 'native_view', 'name': f'1. Oportunidad Comercial ({partner_name})',
                 'narration_text': f'Registramos y damos seguimiento a la oportunidad comercial de {partner_name} en CRM con probabilidad de cierre.',
                 'target_menu_or_url': u_crm, 'target_model_name': 'crm.lead', 'target_res_id': id_crm, 'view_mode': 'form',
                 'min_duration_sec': 7.0, 'highlight_selector': '.o_form_statusbar'},
                {'sequence': 20, 'stage_code': 'quotation', 'name': '2. Pedido de Venta y Costeo por Obra',
                 'narration_text': 'Convertimos la propuesta en pedido confirmado validando precios, impuestos y rentabilidad por centro de costo.',
                 'target_menu_or_url': u_so, 'target_model_name': 'sale.order', 'target_res_id': id_so, 'view_mode': 'form',
                 'min_duration_sec': 7.0, 'highlight_selector': '.o_form_statusbar'},
                {'sequence': 30, 'stage_code': 'native_view', 'name': '3. Facturación Electrónica SIAT/SFV y Contabilidad',
                 'narration_text': 'Emitimos la factura electrónica generando automáticamente los asientos contables y cuentas por cobrar.',
                 'target_menu_or_url': u_inv, 'target_model_name': 'account.move', 'target_res_id': id_inv, 'view_mode': 'form',
                 'min_duration_sec': 7.0, 'highlight_selector': '.o_form_statusbar'},
            ]
        elif scope == 'odoo_inventory_purchase':
            u_po, id_po = self._smart_find_record_url('purchase.order')
            u_st, id_st = self._smart_find_record_url('stock.picking')
            scenes = [
                {'sequence': 10, 'stage_code': 'purchasing', 'name': '1. Orden de Compra a Proveedor',
                 'narration_text': 'Creamos y confirmamos la orden de compra a proveedores con trazabilidad de costos y fechas de entrega.',
                 'target_menu_or_url': u_po, 'target_model_name': 'purchase.order', 'target_res_id': id_po, 'view_mode': 'form',
                 'min_duration_sec': 7.0, 'highlight_selector': '.o_form_statusbar'},
                {'sequence': 20, 'stage_code': 'native_view', 'name': '2. Recepción en Almacén e Inventario',
                 'narration_text': 'Validamos la recepción física en almacén actualizando existencias disponibles en tiempo real.',
                 'target_menu_or_url': u_st, 'target_model_name': 'stock.picking', 'target_res_id': id_st, 'view_mode': 'form',
                 'min_duration_sec': 7.0, 'highlight_selector': '.o_form_statusbar'},
            ]
        elif scope == 'odoo_mrp_accounting':
            u_bom, id_bom = self._smart_find_record_url('mrp.bom')
            u_mo, id_mo = self._smart_find_record_url('mrp.production')
            u_acc, id_acc = self._smart_find_record_url('account.move')
            scenes = [
                {'sequence': 10, 'stage_code': 'manufacturing', 'name': '1. Lista de Materiales (BoM) y Rutas',
                 'narration_text': 'Configuramos la estructura de componentes y operaciones de manufactura en MRP.',
                 'target_menu_or_url': u_bom, 'target_model_name': 'mrp.bom', 'target_res_id': id_bom, 'view_mode': 'form',
                 'min_duration_sec': 7.0, 'highlight_selector': '.o_form_sheet'},
                {'sequence': 20, 'stage_code': 'manufacturing', 'name': '2. Orden de Fabricación Confirmada',
                 'narration_text': 'Lanzamos la orden de producción reservando componentes y registrando el avance en planta.',
                 'target_menu_or_url': u_mo, 'target_model_name': 'mrp.production', 'target_res_id': id_mo, 'view_mode': 'form',
                 'min_duration_sec': 7.0, 'highlight_selector': '.o_form_statusbar'},
                {'sequence': 30, 'stage_code': 'native_view', 'name': '3. Impacto Contable y Facturación',
                 'narration_text': 'Cada operación de fabricación y venta queda reflejada en la contabilidad general de Odoo.',
                 'target_menu_or_url': u_acc, 'target_model_name': 'account.move', 'target_res_id': id_acc, 'view_mode': 'form',
                 'min_duration_sec': 7.0, 'highlight_selector': '.o_form_sheet'},
            ]
        else:
            # Descubrimiento inteligente para cualquier módulo instalado (nativo o custom)
            mod_name = self.target_ir_module_id.name if self.target_ir_module_id else 'sale'
            mod_title = self.target_ir_module_id.shortdesc if self.target_ir_module_id else 'Módulo Odoo'
            imd_models = self.env['ir.model.data'].search([
                ('module', '=', mod_name),
                ('model', '=', 'ir.model'),
            ], limit=5)
            seq = 10
            for imd in imd_models:
                ir_m = self.env['ir.model'].browse(imd.res_id).exists()
                if not ir_m or ir_m.transient or ir_m.model.startswith(('ir.', 'base.')) or ir_m.model.endswith(('.applicability', '.line', '.wizard', '.report')):
                    continue
                url_m, rid_m = self._smart_find_record_url(ir_m.model)
                scenes.append({
                    'sequence': seq,
                    'stage_code': 'native_view',
                    'name': f"{seq // 10}. {ir_m.name} ({mod_title})",
                    'narration_text': f"Recorremos {ir_m.name} dentro del módulo {mod_title} para {partner_name}, mostrando sus registros reales y flujo operativo.",
                    'target_menu_or_url': url_m,
                    'target_model_name': ir_m.model,
                    'target_res_id': rid_m,
                    'view_mode': 'form' if rid_m else 'list',
                    'auto_create_tx': True,
                    'min_duration_sec': 7.0,
                    'highlight_selector': '.o_form_sheet, .o_list_view',
                })
                seq += 10
            if not scenes:
                u_so, id_so = self._smart_find_record_url('sale.order')
                scenes.append({
                    'sequence': 10,
                    'stage_code': 'native_view',
                    'name': f"Vista Operativa — {mod_title}",
                    'narration_text': f"Demostración en vivo del módulo {mod_title} integrado en {self.env.company.name}.",
                    'target_menu_or_url': u_so,
                    'target_model_name': 'sale.order',
                    'target_res_id': id_so,
                    'view_mode': 'form',
                    'min_duration_sec': 7.0,
                    'highlight_selector': '.o_form_sheet',
                })
        return scenes

    def action_load_default_e2e_script(self):
        """Recarga el guion aplicando la plantilla personalizada o parámetros actuales del proyecto."""
        for rec in self:
            lines_vals = rec._build_smart_scenes_vals()
            rec.scene_ids = [(5, 0, 0)] + [(0, 0, v) for v in lines_vals]
            rec.render_log = (rec.render_log or '') + f"\n[{fields.Datetime.now()}] Guion recargado ({len(rec.scene_ids)} escenas parametrizadas)."

    def action_save_current_as_template(self):
        """Guarda las escenas actuales del proyecto como una Plantilla de Guion Parametrizable reutilizable."""
        self.ensure_one()
        tpl = self.env['innova.tour.script.template'].create({
            'name': f"Plantilla · {self.name}",
            'tour_scope': self.tour_scope,
            'ir_module_id': self.target_ir_module_id.id if self.target_ir_module_id else False,
            'line_ids': [(0, 0, {
                'sequence': sc.sequence,
                'stage_code': sc.stage_code,
                'name': sc.name,
                'narration_text': sc.narration_text,
                'target_model_name': sc.target_model_name or 'sale.order',
                'view_mode': sc.view_mode or 'form',
                'auto_create_tx': sc.auto_create_tx,
                'default_vals_json': sc.default_vals_json or '{}',
                'min_duration_sec': sc.min_duration_sec,
                'highlight_selector': sc.highlight_selector,
                'click_action_selector': sc.click_action_selector,
            }) for sc in self.scene_ids],
        })
        self.script_template_id = tpl.id
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Plantilla de Guion Guardada'),
                'message': _('Se guardó la plantilla "%s" con %s escenas parametrizables.') % (tpl.name, len(tpl.line_ids)),
                'type': 'success',
                'sticky': False,
            },
        }

    def action_check_media_toolchain(self):
        self.ensure_one()
        checks = {
            'ffmpeg': bool(shutil.which('ffmpeg')),
            'ffprobe': bool(shutil.which('ffprobe')),
            'espeak-ng': bool(shutil.which('espeak-ng') or shutil.which('espeak')),
        }
        for mod_name in ('edge_tts', 'gtts'):
            try:
                __import__(mod_name)
                checks[mod_name] = True
            except ImportError:
                checks[mod_name] = False

        lines = [f"• {k}: {'OK' if v else 'No instalado'}" for k, v in checks.items()]
        msg = "Diagnóstico Multimedia (Audio TTS + Transcodificación MP4):\n" + "\n".join(lines)
        self.render_log = msg
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Diagnóstico Herramientas Audio y Video'),
                'message': msg,
                'type': 'info',
                'sticky': True,
            },
        }

    def _create_generic_model_record(self, model_name, extra_vals=None):
        """Crea de forma segura un registro real en cualquier modelo Odoo usando SAVEPOINT para evitar InFailedSqlTransaction."""
        if model_name not in self.env:
            return False
        Model = self.env[model_name]
        if Model._abstract or Model._transient:
            return False

        # Modelos de configuración/inventario interno que solo deben consultarse (no crearse)
        readonly_models = (
            'res.company', 'res.users', 'res.partner', 'stock.quant',
            'account.analytic.applicability', 'ir.module.module',
        )
        if model_name in readonly_models or model_name.endswith(('.applicability', '.line', '.wizard', '.report')):
            return Model.search([], order='id desc', limit=1)

        try:
            with self.env.cr.savepoint():
                defaults = Model.default_get(list(Model._fields.keys()))
                vals = dict(defaults)
                partner = self.param_partner_id or self.env['res.partner'].search([('customer_rank', '>', 0)], limit=1) or self.env.user.partner_id
                for fname, field in Model._fields.items():
                    if fname in vals and vals[fname]:
                        continue
                    if fname in ('name', 'title', 'subject', 'reference'):
                        vals[fname] = f"Demo {self.sequence_code} - {partner.name}"
                    elif field.required and field.type == 'selection':
                        sel = field.selection(Model) if callable(field.selection) else field.selection
                        if sel:
                            vals[fname] = sel[0][0]
                    elif field.required and field.type == 'many2one':
                        if field.comodel_name == 'res.partner':
                            vals[fname] = partner.id
                        elif field.comodel_name == 'res.company':
                            vals[fname] = self.env.company.id
                        elif field.comodel_name == 'res.users':
                            vals[fname] = self.env.uid
                        elif field.comodel_name in self.env:
                            rel = self.env[field.comodel_name].search([], limit=1)
                            if rel:
                                vals[fname] = rel.id
                    elif field.required and field.type in ('char', 'text'):
                        vals[fname] = f"Demo {self.sequence_code}"
                    elif field.required and field.type in ('integer', 'float', 'monetary'):
                        vals[fname] = 1
                if extra_vals and isinstance(extra_vals, dict):
                    vals.update(extra_vals)
                rec = Model.create(vals)
                if self.param_auto_confirm_tx:
                    for confirm_fn in ('action_confirm', 'button_confirm', 'action_post', 'action_validate'):
                        if hasattr(rec, confirm_fn):
                            try:
                                with self.env.cr.savepoint():
                                    getattr(rec, confirm_fn)()
                                break
                            except Exception:
                                pass
                return rec
        except Exception:
            return Model.search([], order='id desc', limit=1)

    def _run_e2e_transactions_internal(self):
        """Ejecuta transacciones reales parametrizadas para cualquier flujo o módulo (540 Innova + Odoo Nativo)."""
        self.ensure_one()
        if not self.scene_ids:
            self.action_load_default_e2e_script()

        scope = self.tour_scope or 'innova_e2e'
        partner = self.param_partner_id or self.env['res.partner'].search([('customer_rank', '>', 0)], limit=1) or self.env.user.partner_id
        serie = self.param_serie_id or (self.env['product.serie'].search([], limit=1) if 'product.serie' in self.env else False)
        w_mm = float(self.param_width_mm or 1500.0)
        h_mm = float(self.param_height_mm or 1200.0)

        log_lines = [f"[{fields.Datetime.now()}] Ejecutando transacciones reales ({scope}) para {partner.display_name}..."]
        created_links = []

        # 1. Flujos de Ingeniería 540 Innova Pro
        scheme = self.scheme_design_id
        if scope in ('innova_e2e', 'innova_workbench_3d', 'innova_structural_thermal', 'innova_nesting_offcuts') and 'product.scheme.design' in self.env:
            if not scheme:
                scheme_vals = {
                    'name': f'Abertura {serie.name if serie else "L25"} {int(w_mm)}x{int(h_mm)} ({self.sequence_code})',
                    'serie_id': serie.id if serie else False,
                }
                for f_k, f_v in (('is_sale_variant', True), ('opening_type', 'corrediza'), ('width_std', w_mm), ('height_std', h_mm), ('leaf_count', 2)):
                    if f_k in self.env['product.scheme.design']._fields:
                        scheme_vals[f_k] = f_v
                scheme = self.env['product.scheme.design'].create(scheme_vals)
                for calc_method in ('action_recalculate', 'action_compute_bom', 'action_calculate'):
                    if hasattr(scheme, calc_method):
                        try:
                            getattr(scheme, calc_method)()
                            break
                        except Exception:
                            pass
                self.scheme_design_id = scheme.id
            log_lines.append(f"• Ingeniería: {scheme.display_name} (ID={scheme.id})")
            created_links.append(('Diseño Ingeniería', 'product.scheme.design', scheme.id, scheme.display_name))

        # 2. Oportunidad CRM si el módulo crm está instalado
        lead = False
        if scope in ('odoo_sales_crm', 'innova_siat_costing') and 'crm.lead' in self.env:
            lead = self.env['crm.lead'].create({
                'name': f"Proyecto Carpintería {partner.name} ({self.sequence_code})",
                'partner_id': partner.id,
                'expected_revenue': 4500.0,
            })
            log_lines.append(f"• Oportunidad CRM: {lead.display_name} (ID={lead.id})")
            created_links.append(('Oportunidad CRM', 'crm.lead', lead.id, lead.display_name))

        # 3. Pedido de Venta
        so = self.sale_order_id
        if scope in ('innova_e2e', 'innova_mobile_voice', 'innova_b2b_portal', 'odoo_sales_crm', 'innova_siat_costing'):
            prod_var = self._resolve_scheme_product_variant(scheme) if scheme else (
                self.env['product.product'].search([('sale_ok', '=', True)], limit=1)
                or self.env['product.product'].create({'name': f'Producto Demo {self.sequence_code}', 'sale_ok': True, 'list_price': 1250.0})
            )
            if not so:
                price = max(100.0, float(getattr(scheme, 'suggested_price', 1250.0) or 1250.0)) if scheme else 1250.0
                so = self.env['sale.order'].create({
                    'partner_id': partner.id,
                    'origin': self.sequence_code,
                    'order_line': [(0, 0, {
                        'product_id': prod_var.id,
                        'name': f"{prod_var.display_name} ({int(w_mm)}x{int(h_mm)} mm)",
                        'product_uom_qty': 1.0,
                        'price_unit': price,
                    })],
                })
                self.sale_order_id = so.id
            if self.param_auto_confirm_tx and so.state in ('draft', 'sent'):
                so.action_confirm()
            log_lines.append(f"• Pedido Venta: {so.name} (Estado={so.state})")
            created_links.append(('Pedido Venta', 'sale.order', so.id, so.name))

        # 4. Orden de Compra
        po = self.purchase_order_id
        raw_prod = self.env['product.product'].search([('type', '=', 'product'), ('purchase_ok', '=', True)], limit=1)
        if not raw_prod:
            raw_prod = self.env['product.product'].create({
                'name': f'Perfil Aluminio Extruido {self.sequence_code}',
                'type': 'product',
                'purchase_ok': True,
                'standard_price': 85.0,
            })
        if scope in ('innova_e2e', 'odoo_inventory_purchase'):
            if not po:
                vendor = self.env['res.partner'].search([('supplier_rank', '>', 0)], limit=1) or partner
                po = self.env['purchase.order'].create({
                    'partner_id': vendor.id,
                    'origin': f"{self.sequence_code}",
                    'order_line': [(0, 0, {
                        'product_id': raw_prod.id,
                        'name': f"[Abastecimiento] {raw_prod.display_name}",
                        'product_qty': 4.0,
                        'product_uom': raw_prod.uom_po_id.id,
                        'price_unit': max(10.0, float(raw_prod.standard_price or 85.0)),
                        'date_planned': fields.Datetime.now(),
                    })],
                })
                self.purchase_order_id = po.id
            if self.param_auto_confirm_tx and po.state in ('draft', 'sent'):
                try:
                    po.button_confirm()
                except Exception:
                    pass
            log_lines.append(f"• Orden Compra: {po.name} (Estado={po.state})")
            created_links.append(('Orden Compra', 'purchase.order', po.id, po.name))

        # 5. Orden de Producción MRP
        mo = self.production_id
        if scope in ('innova_e2e', 'innova_cnc_mes', 'odoo_mrp_accounting') and 'mrp.production' in self.env:
            prod_var = self._resolve_scheme_product_variant(scheme) if scheme else (
                self.env['product.product'].search([('type', '=', 'product')], limit=1) or raw_prod
            )
            if not mo and so:
                mo = self.env['mrp.production'].search([('origin', 'ilike', so.name)], limit=1)
            if not mo and prod_var:
                bom = self.env['mrp.bom'].search([
                    '|', ('product_id', '=', prod_var.id), ('product_tmpl_id', '=', prod_var.product_tmpl_id.id)
                ], limit=1)
                if not bom and raw_prod and raw_prod.id != prod_var.id:
                    bom = self.env['mrp.bom'].create({
                        'product_tmpl_id': prod_var.product_tmpl_id.id,
                        'product_id': prod_var.id,
                        'product_qty': 1.0,
                        'type': 'normal',
                        'bom_line_ids': [(0, 0, {'product_id': raw_prod.id, 'product_qty': 2.0})],
                    })
                mo_vals = {
                    'product_id': prod_var.id,
                    'product_qty': 1.0,
                    'product_uom_id': prod_var.uom_id.id,
                    'origin': f"{so.name if so else self.sequence_code}",
                }
                if bom:
                    mo_vals['bom_id'] = bom.id
                mo = self.env['mrp.production'].create(mo_vals)
            if mo:
                if self.param_auto_confirm_tx and mo.state == 'draft':
                    try:
                        mo.action_confirm()
                    except Exception:
                        pass
                self.production_id = mo.id
                log_lines.append(f"• Producción MRP: {mo.name} (Estado={mo.state})")
                created_links.append(('Producción MRP', 'mrp.production', mo.id, mo.name))

        # 6. Factura Contable si aplica
        inv = self.invoice_move_id
        if scope in ('odoo_sales_crm', 'odoo_mrp_accounting', 'innova_siat_costing') and 'account.move' in self.env:
            if not inv:
                inv = self.env['account.move'].search([('move_type', '=', 'out_invoice')], order='id desc', limit=1)
                if inv:
                    self.invoice_move_id = inv.id
            if inv:
                log_lines.append(f"• Factura Contable: {inv.name} (ID={inv.id})")
                created_links.append(('Factura Contable', 'account.move', inv.id, inv.name))

        # 7. Enlazar cada escena con registros reales (incluyendo módulos personalizados/nativos genéricos)
        cid = self.env.company.id
        for scene in self.scene_ids:
            m_name = scene.target_model_name
            target_rec = False
            if m_name == 'product.scheme.design' and scheme:
                target_rec = scheme
            elif m_name == 'sale.order' and so:
                target_rec = so
            elif m_name == 'purchase.order' and po:
                target_rec = po
            elif m_name == 'mrp.production' and mo:
                target_rec = mo
            elif m_name == 'crm.lead' and lead:
                target_rec = lead
            elif m_name == 'account.move' and inv:
                target_rec = inv
            elif m_name and m_name in self.env and scene.auto_create_tx:
                extra = {}
                try:
                    extra = json.loads(scene.default_vals_json or '{}')
                except Exception:
                    extra = {}
                target_rec = self._create_generic_model_record(m_name, extra_vals=extra)
                if target_rec:
                    created_links.append((scene.name, m_name, target_rec.id, target_rec.display_name))
                    log_lines.append(f"• {m_name}: {target_rec.display_name} (ID={target_rec.id})")

            if target_rec:
                v_mode = scene.view_mode or 'form'
                scene.write({
                    'target_res_id': target_rec.id if v_mode == 'form' else 0,
                    'target_menu_or_url': (
                        f"/web#id={target_rec.id}&cids={cid}&model={m_name}&view_type=form"
                        if v_mode == 'form'
                        else f"/web#cids={cid}&model={m_name}&view_type={v_mode}"
                    ),
                    'name': self._interpolate_script_tokens(scene.name, target_rec.display_name),
                    'narration_text': self._interpolate_script_tokens(scene.narration_text, target_rec.display_name),
                })

        if created_links:
            items_html = "".join([
                f"<li><b>{lbl}:</b> <a href='/web#id={rid}&cids={cid}&model={mod}&view_type=form' target='_blank'>{rname}</a> <code>({mod})</code></li>"
                for lbl, mod, rid, rname in created_links
            ])
            self.generated_records_summary = Markup(f"<ul class='mb-0 ps-3'>{items_html}</ul>")

        self.write({
            'state': 'simulating',
            'render_log': "\n".join(log_lines),
        })
        return len(created_links)

    def action_execute_erp_end_to_end_flow(self):
        self.ensure_one()
        cnt = self._run_e2e_transactions_internal()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Transacciones Reales Ejecutadas'),
                'message': _('Se generaron y vincularon %s registros reales listos para grabar en vivo.') % cnt,
                'type': 'success',
                'sticky': False,
            },
        }

    def action_start_live_browser_tour(self):
        self.ensure_one()
        if not self.scene_ids:
            self.action_load_default_e2e_script()
        self._run_e2e_transactions_internal()

        tmp_dir = tempfile.mkdtemp(prefix='innova_live_aud_')
        try:
            for idx, scene in enumerate(self.scene_ids, start=1):
                mp3_path = os.path.join(tmp_dir, f"live_{idx:02d}.mp3")
                dur_sec = self._synthesize_scene_audio(scene, mp3_path)
                scene.actual_duration_sec = round(dur_sec, 1)
                if os.path.isfile(mp3_path) and os.path.getsize(mp3_path) > 0:
                    with open(mp3_path, 'rb') as af:
                        att = self.env['ir.attachment'].create({
                            'name': f"LiveVoice_{self.sequence_code}_{idx:02d}.mp3",
                            'type': 'binary',
                            'datas': base64.b64encode(af.read()),
                            'res_model': scene._name,
                            'res_id': scene.id,
                            'mimetype': 'audio/mpeg',
                        })
                    scene.custom_audio_file = att.datas
                    scene.custom_audio_filename = att.name
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

        self.state = 'rendering'
        return {
            'type': 'ir.actions.client',
            'tag': 'innova_tour_video.LiveTourRunner',
            'params': {'project_id': self.id},
        }

    @api.model
    def get_live_tour_playback_payload(self, project_id):
        proj = self.browse(int(project_id)).exists()
        if not proj:
            return {'project_name': '', 'scenes': []}
        scenes_out = []
        for sc in proj.scene_ids:
            att = self.env['ir.attachment'].search([
                ('res_model', '=', sc._name),
                ('res_id', '=', sc.id),
                ('res_field', '=', 'custom_audio_file'),
            ], order='id desc', limit=1)
            scenes_out.append({
                'id': sc.id,
                'name': sc.name,
                'narration_text': sc.narration_text,
                'duration_sec': sc.actual_duration_sec or sc.min_duration_sec or 7.0,
                'highlight_selector': sc.highlight_selector or '',
                'click_action_selector': sc.click_action_selector or '',
                'res_model': sc.target_model_name or False,
                'res_id': sc.target_res_id or 0,
                'view_mode': sc.view_mode or 'form',
                'audio_url': f"/web/content/{att.id}" if att else "",
            })
        return {
            'project_id': proj.id,
            'project_name': proj.name,
            'sequence_code': proj.sequence_code,
            'capture_mode': proj.capture_mode or 'app_only',
            'auto_record_on_start': bool(proj.auto_record_on_start),
            'auto_download_local': bool(proj.auto_download_local),
            'enable_subtitles': bool(proj.enable_subtitles),
            'fps': int(proj.fps or 30),
            'video_codec_preference': proj.video_codec_preference or 'auto',
            'video_bitrate_kbps': int(proj.video_bitrate_kbps or 4500),
            'audio_capture_source': proj.audio_capture_source or 'tts_only',
            'audio_sample_rate': proj.audio_sample_rate or 'auto',
            'audio_bitrate_kbps': int(proj.audio_bitrate_kbps or 192),
            'audio_gain': float(proj.audio_gain or 0.85),
            'enable_echo_cancellation': bool(proj.enable_echo_cancellation),
            'scenes': scenes_out,
        }

    def action_seed_full_system_video_catalog(self):
        preset = self.env['innova.tour.voice.preset'].search([], limit=1)
        catalog = [
            ('innova_e2e', '01 · Flujo Completo E2E (Ingeniería → Venta → Compras → Producción MRP)'),
            ('innova_workbench_3d', '02 · Workbench 3 Paneles, Visor CAD 3D y Aberturas Compuestas'),
            ('innova_structural_thermal', '03 · Ingeniería: Viento Ix, Canaleta Ee y Laboratorio Térmico DVH'),
            ('innova_nesting_offcuts', '04 · Optimización: Nesting 2D de Vidrio (SVG) y Retazos Físicos 1D'),
            ('innova_mobile_voice', '05 · Ventas en Obra: Cotizador Móvil Offline, Voz IA y WhatsApp'),
            ('innova_cnc_mes', '06 · Planta y Maquinaria: Kiosco Táctil MES, Etiquetas QR y CNC'),
            ('innova_b2b_portal', '07 · Canal Comercial: Portal B2B Distribuidores y Marca Blanca'),
            ('innova_express_tiers', '08 · Adopción y Escala: Express UX y Planes Taller / Fábrica / Industrial'),
            ('innova_siat_costing', '09 · Finanzas: Costeo Real por Obra y Facturación Electrónica SIAT/SFV'),
            ('odoo_sales_crm', '10 · Odoo Nativo: Ciclo Comercial CRM, Ventas y Facturación'),
        ]
        created_count = 0
        for scope_code, title in catalog:
            exists = self.search([('tour_scope', '=', scope_code), ('name', '=', title)], limit=1)
            if not exists:
                self.create({
                    'name': title,
                    'tour_scope': scope_code,
                    'voice_preset_id': preset.id if preset else False,
                    'capture_mode': 'app_only',
                    'audio_capture_source': 'tts_only',
                    'audio_gain': 0.85,
                    'enable_echo_cancellation': True,
                    'enable_subtitles': True,
                    'subtitle_burn_in': True,
                })
                created_count += 1
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Catálogo de Videos del Sistema Listo'),
                'message': _('Se generaron %s nuevos proyectos técnicos parametrizables.') % created_count,
                'type': 'success',
                'sticky': False,
            },
        }

    def _build_subtitles_srt_content(self, scene_timings):
        blocks = []
        cue_idx = 1
        for start_s, end_s, raw_text in scene_timings:
            clean = " ".join((raw_text or "").split())
            if not clean:
                continue
            wrapped_chunks = textwrap.wrap(clean, width=78) or [clean]
            cards = ["\n".join(wrapped_chunks[i:i + 2]) for i in range(0, len(wrapped_chunks), 2)]
            total_span = max(1.0, end_s - start_s)
            slice_dur = total_span / len(cards)
            for idx, card_text in enumerate(cards):
                c_start = start_s + idx * slice_dur
                c_end = min(end_s, c_start + slice_dur - 0.05)
                blocks.append(
                    f"{cue_idx}\n{_format_srt_timestamp(c_start)} --> {_format_srt_timestamp(c_end)}\n{card_text}\n"
                )
                cue_idx += 1
        return "\n".join(blocks)

    def _synthesize_scene_audio(self, scene, audio_out_path):
        if scene.custom_audio_file:
            with open(audio_out_path, 'wb') as af:
                af.write(base64.b64decode(scene.custom_audio_file))
        else:
            preset = self.voice_preset_id
            text = (scene.narration_text or scene.name or '').strip()
            rate_pct = int(round((float(preset.speaking_rate or 1.0) - 1.0) * 100.0))
            rate_str = f"{rate_pct:+d}%"
            pitch_str = f"{int(preset.pitch_hz or 0):+d}Hz"
            synthesized = False

            if preset.tts_engine == 'edge_tts':
                try:
                    import edge_tts
                    async def _run_edge():
                        comm = edge_tts.Communicate(
                            text=text,
                            voice=preset.voice_identifier or 'es-BO-MarceloNeural',
                            rate=rate_str,
                            pitch=pitch_str,
                        )
                        await comm.save(audio_out_path)
                    asyncio.run(_run_edge())
                    synthesized = os.path.isfile(audio_out_path) and os.path.getsize(audio_out_path) > 0
                except Exception:
                    synthesized = False

            if not synthesized and preset.tts_engine in ('gtts', 'edge_tts'):
                try:
                    from gtts import gTTS
                    lang_short = (preset.language_code or 'es-BO').split('-')[0]
                    tts = gTTS(text=text, lang=lang_short)
                    tts.save(audio_out_path)
                    synthesized = os.path.isfile(audio_out_path) and os.path.getsize(audio_out_path) > 0
                except Exception:
                    synthesized = False

            if not synthesized and (shutil.which('espeak-ng') or shutil.which('espeak')):
                bin_es = shutil.which('espeak-ng') or shutil.which('espeak')
                wav_tmp = audio_out_path + ".wav"
                wpm = int(round(160 * float(preset.speaking_rate or 1.0)))
                subprocess.run([bin_es, '-v', 'es-la', '-s', str(wpm), '-w', wav_tmp, text], check=False)
                if os.path.isfile(wav_tmp):
                    if shutil.which('ffmpeg'):
                        subprocess.run(['ffmpeg', '-y', '-i', wav_tmp, audio_out_path], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    else:
                        shutil.move(wav_tmp, audio_out_path)
                    synthesized = os.path.isfile(audio_out_path)

        if os.path.isfile(audio_out_path) and shutil.which('ffprobe'):
            res = subprocess.run([
                'ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                '-of', 'default=noprint_wrappers=1:nokey=1', audio_out_path
            ], capture_output=True, text=True, check=False)
            try:
                val = float((res.stdout or '').strip())
                if val > 0.2:
                    return max(float(scene.min_duration_sec or 4.0), val + 0.8)
            except ValueError:
                pass
        return max(4.0, float(scene.min_duration_sec or 6.0))
