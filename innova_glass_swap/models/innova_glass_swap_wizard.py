# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)

import logging
import re
from markupsafe import escape
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


class InnovaGlassSwapWizard(models.TransientModel):
    _name = 'innova.glass.swap.wizard'
    _description = 'Asistente de Sustitución de Vidrios'

    GLASS_KEYWORDS = [
        'vidrio', 'glass', 'cristal', 'vidr', 'dvh',
        'laminado', 'laminated', 'templado', 'tempered',
    ]
    GLASS_CATEGORY_KEYWORDS = [
        'vidrio', 'glass', 'cristal', 'cristaleria', 'vidrieria',
    ]
    GLASS_CODE_PREFIXES = ['VID-', 'GLASS-', 'CRIS-']
    GLASS_CATEG_CODE_PREFIXES = ['VID']
    GLASS_MATERIAL_CODE_PREFIXES = ['VID-']

    scheme_ids = fields.Many2many(
        'product.scheme.design',
        string='Diseños a actualizar',
        required=True,
    )
    filter_scheme_id = fields.Many2one(
        'product.scheme.design',
        string='Filtrar por esquema',
        domain="[('id', 'in', scheme_ids)]",
        help='Esquema sobre el que operan los botones de asignación y marcado.',
    )
    available_glass_ids = fields.Many2many(
        'product.product',
        string='Vidrios disponibles',
        compute='_compute_available_glass_ids',
    )
    mass_new_glass_id = fields.Many2one(
        'product.product',
        string='Vidrio nuevo (masivo)',
        domain="[('id', 'in', available_glass_ids)]",
    )
    mass_thickness_mm = fields.Float(
        string='Espesor masivo (mm)',
        default=4.0,
    )
    swap_line_ids = fields.One2many(
        'innova.glass.swap.line',
        'wizard_id',
        string='Sustituciones',
    )
    affected_lines_count = fields.Integer(
        string='Elementos afectados',
        compute='_compute_affected_lines_count',
    )
    impact_html = fields.Html(
        string='Simulación de impacto',
        sanitize=False,
        readonly=True,
    )

    @api.depends('scheme_ids')
    def _compute_available_glass_ids(self):
        products = self.env['product.product'].search([('active', '=', True)])
        glass_prods = products.filtered(lambda p: self._is_glass_product(p))
        for wizard in self:
            wizard.available_glass_ids = glass_prods

    @api.model
    def _is_glass_product(self, product):
        if not product:
            return False
        if 'custom_tipologia_id' in product._fields:
            tipologia = product.custom_tipologia_id
            if tipologia and not getattr(tipologia, 'requiere_vidrio', True):
                return False
        if product.categ_id and 'custom_category_code' in product.categ_id._fields:
            categ_code = (product.categ_id.custom_category_code or '').upper()
            if any(categ_code.startswith(p) for p in self.GLASS_CATEG_CODE_PREFIXES):
                return True
        if 'custom_material_code' in product._fields:
            mat_code = (product.custom_material_code or '').upper()
            if any(mat_code.startswith(p) for p in self.GLASS_MATERIAL_CODE_PREFIXES):
                return True
        categ_name = (product.categ_id.name or '').lower() if product.categ_id else ''
        if any(kw in categ_name for kw in self.GLASS_CATEGORY_KEYWORDS):
            return True
        prod_name = (product.name or '').lower()
        if any(kw in prod_name for kw in self.GLASS_KEYWORDS):
            return True
        prod_code = (product.default_code or '').upper()
        if any(prod_code.startswith(p) for p in self.GLASS_CODE_PREFIXES):
            return True
        return False

    @api.model
    def _is_compound_scheme(self, scheme):
        if not scheme:
            return False
        return bool('is_compound_design' in scheme._fields and getattr(scheme, 'is_compound_design', False))

    @api.model
    def _get_glass_lines(self, scheme):
        if not scheme:
            return self.env['product.scheme.line']
        return scheme.line_ids.filtered(
            lambda l: getattr(l, 'component_type', '') == 'vidrio'
            or self._is_glass_product(l.product_id)
        )

    @api.model
    def _get_compound_glass_cells(self, scheme, glass_product=None):
        if not scheme or 'innova.scheme.cell' not in self.env:
            return self.env['product.scheme.line']
        domain = [('scheme_design_id', '=', scheme.id)]
        if glass_product:
            domain.append(('glass_product_id', '=', glass_product.id))
        else:
            domain.append(('glass_product_id', '!=', False))
        return self.env['innova.scheme.cell'].search(domain)

    @api.model
    def _get_scheme_glass_products(self, scheme):
        prods = self._get_glass_lines(scheme).mapped('product_id')
        if self._is_compound_scheme(scheme):
            cells = self._get_compound_glass_cells(scheme)
            if cells:
                prods |= cells.mapped('glass_product_id')
            if 'default_glass_product_id' in scheme._fields and scheme.default_glass_product_id:
                prods |= scheme.default_glass_product_id
        return prods.filtered(lambda p: p)

    @api.model
    def _extract_thickness_from_product(self, product):
        if not product:
            return 4.0
        parts = [product.name or '', product.default_code or '']
        if 'custom_material_code' in product._fields:
            parts.append(product.custom_material_code or '')
        text = ' '.join(parts).upper()
        dvh_match = re.search(r'DVH\s*\(?\s*(\d+)\s*-\s*(\d+)\s*-\s*(\d+)', text)
        if dvh_match:
            return float(dvh_match.group(1)) + float(dvh_match.group(2)) + float(dvh_match.group(3))
        lam_match = re.search(r'(\d+)\s*\+\s*(\d+)', text)
        if lam_match:
            return float(lam_match.group(1)) + float(lam_match.group(2))
        mm_match = re.search(r'(\d+(?:\.\d+)?)\s*MM', text)
        if mm_match:
            return float(mm_match.group(1))
        num_match = re.search(r'(\d+(?:\.\d+)?)', text)
        if num_match:
            num = float(num_match.group(1))
            if 1 <= num <= 50:
                return num
        return 4.0

    @api.model
    def _estimate_line_glass_area_m2(self, scheme, glass_product):
        area_m2 = 0.0
        if self._is_compound_scheme(scheme):
            cells = self._get_compound_glass_cells(scheme, glass_product)
            if cells and 'computed_glass_m2' in cells._fields:
                area_m2 = sum(float(getattr(c, 'computed_glass_m2', 0.0) or 0.0) for c in cells)
        if area_m2 <= 0.0:
            lines = self._get_glass_lines(scheme).filtered(lambda l: l.product_id == glass_product)
            for ln in lines:
                val = float(getattr(ln, 'calculated_value', 0.0) or 0.0)
                if val > 0.0:
                    area_m2 += val
                else:
                    cw = float(getattr(ln, 'cut_width', 0.0) or 0.0)
                    ch = float(getattr(ln, 'cut_height', 0.0) or 0.0)
                    if cw > 0.0 and ch > 0.0:
                        area_m2 += (cw * ch) / 1000000.0
        return area_m2

    @api.model
    def _apply_swap_to_scheme(self, scheme, old_glass, new_glass, new_thickness_mm):
        # Aplica el cambio de vidrio de forma atomica en disenos simples y compuestos.
        is_compound = self._is_compound_scheme(scheme)
        glass_lines = self._get_glass_lines(scheme).filtered(lambda l: l.product_id == old_glass)
        if new_glass == old_glass:
            glass_lines = glass_lines.filtered(
                lambda l: abs((getattr(l, 'glass_thickness_mm', 0.0) or 0.0) - new_thickness_mm) > 0.001
            )

        updated_count = 0
        old_thickness = 4.0
        if glass_lines:
            old_thickness = float(getattr(glass_lines[0], 'glass_thickness_mm', 4.0) or 4.0)
            vals = {'product_id': new_glass.id}
            if 'glass_thickness_mm' in glass_lines._fields:
                vals['glass_thickness_mm'] = new_thickness_mm
            glass_lines.write(vals)
            updated_count += len(glass_lines)
        else:
            old_thickness = self._extract_thickness_from_product(old_glass)

        if is_compound:
            cells = self._get_compound_glass_cells(scheme, old_glass)
            if cells:
                cell_vals = {'glass_product_id': new_glass.id}
                if 'glass_label' in cells._fields:
                    if hasattr(cells, '_short_glass_label_from_product'):
                        try:
                            cell_vals['glass_label'] = cells._short_glass_label_from_product(new_glass)
                        except Exception:
                            cell_vals['glass_label'] = new_glass.name
                    else:
                        cell_vals['glass_label'] = new_glass.name
                cells.write(cell_vals)
                if updated_count == 0:
                    updated_count += len(cells)

            if 'default_glass_product_id' in scheme._fields and scheme.default_glass_product_id == old_glass:
                scheme.write({'default_glass_product_id': new_glass.id})

            sale_lines = self.env['sale.order.line'].search([('innova_scheme_id', '=', scheme.id)])
            for sol in sale_lines:
                if 'innova_compound_glass_id' in sol._fields and sol.innova_compound_glass_id == old_glass:
                    sol.write({'innova_compound_glass_id': new_glass.id})

        if updated_count > 0:
            self._trigger_core_recalc(scheme)
            self._notify_nesting(scheme, old_glass, new_glass)

        return updated_count, old_thickness, is_compound

    @api.model
    def _trigger_core_recalc(self, records):
        # Cadena defensiva conectada a los metodos reales de innova_pro_enterprise v17.0.1.0.9.
        if not records:
            return
        schemes = (
            records if records._name == 'product.scheme.design'
            else records.mapped('scheme_id') if 'scheme_id' in records._fields
            else self.env['product.scheme.design']
        )
        if not schemes:
            return

        for scheme in schemes:
            if self._is_compound_scheme(scheme):
                for mname in (
                    'action_recalculate_compound_dimensions',
                    '_sync_compound_scheme_proper_recipe',
                    '_compute_compound_totals',
                    '_compute_compound_svg_preview',
                ):
                    if hasattr(scheme, mname):
                        try:
                            getattr(scheme, mname)()
                        except Exception as exc:
                            _logger.debug("[innova_glass_swap] %s omitido en %s: %s", mname, scheme.id, exc)

            if hasattr(scheme, 'action_recalculate'):
                try:
                    scheme.action_recalculate()
                except Exception as exc:
                    _logger.debug("[innova_glass_swap] action_recalculate fallback en %s: %s", scheme.id, exc)
                    for mname in ('_compute_op21_metrics', '_compute_financials_local', '_compute_optimization_html', '_compute_technical_svg'):
                        if hasattr(scheme, mname):
                            try:
                                getattr(scheme, mname)()
                            except Exception:
                                pass
            else:
                for mname in ('_compute_op21_metrics', '_compute_financials_local', '_compute_optimization_html', '_compute_technical_svg'):
                    if hasattr(scheme, mname):
                        try:
                            getattr(scheme, mname)()
                        except Exception:
                            pass

        sale_lines = self.env['sale.order.line'].search([('innova_scheme_id', 'in', schemes.ids)])
        for sol in sale_lines:
            if hasattr(sol, '_compute_live_previews'):
                try:
                    sol._compute_live_previews()
                except Exception:
                    pass
            if not getattr(sol, 'innova_is_price_locked', False):
                if 'total_sale_price' in sol.innova_scheme_id._fields and sol.innova_scheme_id.total_sale_price:
                    try:
                        sol.write({'price_unit': sol.innova_scheme_id.total_sale_price})
                    except Exception:
                        pass

        orders = sale_lines.mapped('order_id')
        for order in orders:
            line_count = len(order.order_line.filtered(lambda l: not l.display_type))
            if line_count > 50 and hasattr(order, 'action_compute_engineering'):
                try:
                    order.action_compute_engineering()
                except Exception:
                    pass
            elif hasattr(order, '_compute_engineering_html'):
                try:
                    order._compute_engineering_html()
                except Exception:
                    pass

    @api.model
    def _notify_nesting(self, scheme, old_glass, new_glass):
        if hasattr(scheme, '_on_glass_swap_applied'):
            try:
                scheme._on_glass_swap_applied(old_glass, new_glass)
            except Exception:
                pass

    def _build_lines_by_scheme(self, schemes, mass_new=None, thickness=4.0):
        vals = [(5, 0, 0)]
        for scheme in schemes:
            products = self._get_scheme_glass_products(scheme)
            for product in products.sorted(lambda p: p.name or ''):
                vals.append((0, 0, {
                    'selected': True,
                    'scheme_id': scheme.id,
                    'current_glass_id': product.id,
                    'new_glass_id': mass_new.id if mass_new else False,
                    'new_thickness_mm': thickness if mass_new else self._extract_thickness_from_product(product),
                }))
        return vals

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if res.get('scheme_ids') and not res.get('swap_line_ids'):
            scheme_ids = []
            for cmd in res['scheme_ids']:
                if isinstance(cmd, (list, tuple)):
                    if cmd[0] == 6:
                        scheme_ids.extend(cmd[2])
                    elif cmd[0] == 4:
                        scheme_ids.append(cmd[1])
                else:
                    scheme_ids.append(cmd)
            schemes = self.env['product.scheme.design'].browse(scheme_ids)
            res['swap_line_ids'] = self._build_lines_by_scheme(schemes)
        return res

    @api.onchange('scheme_ids')
    def _onchange_scheme_ids(self):
        if self.scheme_ids:
            self.swap_line_ids = self._build_lines_by_scheme(
                self.scheme_ids, self.mass_new_glass_id, self.mass_thickness_mm
            )

    @api.onchange('mass_new_glass_id')
    def _onchange_mass_new_glass_id(self):
        if self.mass_new_glass_id:
            self.mass_thickness_mm = self._extract_thickness_from_product(self.mass_new_glass_id)

    @api.depends('swap_line_ids.selected', 'swap_line_ids.scheme_id', 'swap_line_ids.current_glass_id')
    def _compute_affected_lines_count(self):
        for wizard in self:
            total = sum(wizard.swap_line_ids.filtered(lambda l: l.selected).mapped('affected_count'))
            wizard.affected_lines_count = total or sum(wizard.swap_line_ids.mapped('affected_count'))

    def action_load_all_current_glasses(self):
        self.ensure_one()
        if not self.scheme_ids:
            raise UserError(_('Seleccione al menos un diseño.'))
        self.write({'swap_line_ids': self._build_lines_by_scheme(
            self.scheme_ids, self.mass_new_glass_id, self.mass_thickness_mm
        )})

    def action_assign_mass_to_all(self):
        self.ensure_one()
        if not self.mass_new_glass_id:
            raise UserError(_('Seleccione un vidrio nuevo masivo.'))
        thickness = self.mass_thickness_mm or self._extract_thickness_from_product(self.mass_new_glass_id)
        self.swap_line_ids.filtered(lambda l: l.selected).write({
            'new_glass_id': self.mass_new_glass_id.id,
            'new_thickness_mm': thickness,
        })

    def action_assign_mass_to_scheme(self):
        self.ensure_one()
        if not self.filter_scheme_id:
            raise UserError(_('Seleccione el esquema en Filtrar por esquema.'))
        if not self.mass_new_glass_id:
            raise UserError(_('Seleccione un vidrio nuevo masivo.'))
        thickness = self.mass_thickness_mm or self._extract_thickness_from_product(self.mass_new_glass_id)
        self.swap_line_ids.filtered(
            lambda l: l.scheme_id == self.filter_scheme_id
        ).write({
            'selected': True,
            'new_glass_id': self.mass_new_glass_id.id,
            'new_thickness_mm': thickness,
        })

    def action_select_only_scheme(self):
        self.ensure_one()
        if not self.filter_scheme_id:
            raise UserError(_('Seleccione el esquema en Filtrar por esquema.'))
        for line in self.swap_line_ids:
            line.selected = (line.scheme_id == self.filter_scheme_id)

    def action_mark_all(self):
        self.ensure_one()
        if self.swap_line_ids:
            self.swap_line_ids.write({'selected': True})

    def action_unmark_all(self):
        self.ensure_one()
        if self.swap_line_ids:
            self.swap_line_ids.write({'selected': False})

    def action_clear_lines(self):
        self.ensure_one()
        self.write({'swap_line_ids': [(5, 0, 0)]})

    def action_simulate_impact(self):
        self.ensure_one()
        selected = self.swap_line_ids.filtered(lambda l: l.selected and l.new_glass_id)
        if not selected:
            raise UserError(_('Marque al menos una línea con vidrio nuevo para simular.'))

        rows = []
        total_old = 0.0
        total_new = 0.0
        total_weight_diff = 0.0

        for line in selected:
            scheme = line.scheme_id
            area_m2 = self._estimate_line_glass_area_m2(scheme, line.current_glass_id) if scheme else 0.0
            qty_basis = area_m2 if area_m2 > 0.0 else float(line.affected_count or 1)
            old_price = float(line.current_glass_id.standard_price or 0.0)
            new_price = float(line.new_glass_id.standard_price or 0.0)
            old_sub = old_price * qty_basis
            new_sub = new_price * qty_basis
            total_old += old_sub
            total_new += new_sub

            old_thick = self._extract_thickness_from_product(line.current_glass_id)
            new_thick = float(line.new_thickness_mm or self._extract_thickness_from_product(line.new_glass_id))
            weight_diff = area_m2 * (new_thick - old_thick) * 2.5
            total_weight_diff += weight_diff

            tipo_label = _('Compuesto') if line.is_compound_scheme else _('Simple')
            rows.append(
                '<tr>'
                '<td style="padding:4px;border:1px solid #ddd;">%s</td>'
                '<td style="padding:4px;border:1px solid #ddd;">%s</td>'
                '<td style="padding:4px;border:1px solid #ddd;">%s</td>'
                '<td style="padding:4px;border:1px solid #ddd;">%s</td>'
                '<td style="padding:4px;border:1px solid #ddd;text-align:right;">%.2f</td>'
                '<td style="padding:4px;border:1px solid #ddd;text-align:right;">%.2f</td>'
                '<td style="padding:4px;border:1px solid #ddd;text-align:right;">%.2f</td>'
                '<td style="padding:4px;border:1px solid #ddd;text-align:right;">%+.2f kg</td>'
                '</tr>' % (
                    escape(scheme.name if scheme else '-'),
                    escape(tipo_label),
                    escape(line.current_glass_id.name or ''),
                    escape(line.new_glass_id.name or ''),
                    area_m2,
                    old_sub,
                    new_sub,
                    weight_diff,
                )
            )

        diff = total_new - total_old
        html = [
            '<div style="font-size:12px;">',
            '<p><b>%s</b> %s %.2f | %s %.2f | %s %+.2f | %s %+.2f kg</p>' % (
                escape(_('Impacto estimado (costo real por m² y peso):')),
                escape(_('Antes')), total_old,
                escape(_('Después')), total_new,
                escape(_('Diferencia')), diff,
                escape(_('Variación de peso')), total_weight_diff,
            ),
            '<table style="border-collapse:collapse;width:100%;">',
            '<tr style="background:#875A7B;color:white;">'
            '<th style="padding:4px;border:1px solid #ddd;">%s</th>'
            '<th style="padding:4px;border:1px solid #ddd;">%s</th>'
            '<th style="padding:4px;border:1px solid #ddd;">%s</th>'
            '<th style="padding:4px;border:1px solid #ddd;">%s</th>'
            '<th style="padding:4px;border:1px solid #ddd;">%s</th>'
            '<th style="padding:4px;border:1px solid #ddd;">%s</th>'
            '<th style="padding:4px;border:1px solid #ddd;">%s</th>'
            '<th style="padding:4px;border:1px solid #ddd;">%s</th></tr>' % (
                escape(_('Esquema')),
                escape(_('Tipo')),
                escape(_('Vidrio actual')),
                escape(_('Vidrio nuevo')),
                escape(_('Área (m²)')),
                escape(_('Costo antes')),
                escape(_('Costo después')),
                escape(_('Var. Peso')),
            ),
        ]
        html.extend(rows)
        html.append('</table>')
        html.append('<p style="color:#666;margin-top:6px;">%s</p>' % escape(
            _('Los costos OP 2.1, Nesting 2D de planchas y precios de venta (no bloqueados) se recalcularán automáticamente al aplicar.')
        ))
        html.append('</div>')
        self.impact_html = ''.join(html)
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'innova.glass.swap.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_apply_swap(self):
        self.ensure_one()
        if not self.scheme_ids:
            raise UserError(_('Seleccione al menos un diseño.'))
        selected = self.swap_line_ids.filtered(lambda l: l.selected)
        if not selected:
            raise UserError(_('Debe haber al menos una línea seleccionada.'))
        for swap in selected:
            if not swap.new_glass_id:
                raise UserError(_('La línea %s no tiene vidrio nuevo.') % swap.current_glass_id.name)
            if not self._is_glass_product(swap.new_glass_id):
                raise ValidationError(_(
                    'El producto %s no parece vidrio. Verifique categoría, nombre o código.')
                    % swap.new_glass_id.name)
            if swap.new_thickness_mm <= 0 or swap.new_thickness_mm > 100:
                raise ValidationError(_('El espesor debe estar entre 0.1 y 100 mm.'))

        total_lines_updated = 0
        scheme_changes = {}
        log_vals = []

        for swap in selected:
            schemes = swap.scheme_id or self.scheme_ids
            for scheme in schemes:
                updated_count, old_thickness, is_compound = self._apply_swap_to_scheme(
                    scheme, swap.current_glass_id, swap.new_glass_id, swap.new_thickness_mm
                )
                if not updated_count:
                    continue
                total_lines_updated += updated_count
                log_vals.append({
                    'scheme_id': scheme.id,
                    'is_compound_scheme': is_compound,
                    'old_glass_id': swap.current_glass_id.id,
                    'new_glass_id': swap.new_glass_id.id,
                    'old_thickness_mm': old_thickness,
                    'new_thickness_mm': swap.new_thickness_mm,
                    'lines_count': updated_count,
                })
                scheme_changes.setdefault(scheme, 0)
                scheme_changes[scheme] += updated_count

        if total_lines_updated == 0:
            raise UserError(_('No se actualizaron líneas. No hay coincidencias en los diseños.'))

        if log_vals:
            self.env['innova.glass.swap.log'].create(log_vals)

        for scheme, count in scheme_changes.items():
            scheme.message_post(
                body=_('<b>Sustitución de Vidrios Aplicada</b><br/>Usuario: %s<br/>Elementos actualizados: %s') % (
                    self.env.user.name, count),
                message_type='notification',
                subtype_xmlid='mail.mt_note'
            )

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Sustitución de Vidrio Exitosa'),
                'message': _('%s elementos actualizados en %s diseños.') % (
                    total_lines_updated, len(scheme_changes)),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            }
        }
