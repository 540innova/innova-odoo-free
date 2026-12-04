# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from ..models.extruder_catalog import EXTRUDER_SERIES_MASTER


class InnovaExtruderInstallWizard(models.TransientModel):
    _name = 'innova.extruder.install.wizard'
    _description = 'Asistente de Instalación de Librería Oficial Bolivia'

    country_code = fields.Selection([
        ('BO', 'Bolivia (BO) — Catálogo Oficial Nacional Completo (6 Sistemas / 27 Series)'),
    ], string='Mercado Objetivo', default='BO', required=True)

    install_parsib_bo = fields.Boolean(string='PARSIB / Sistemas Nacionales BO (L20, L25, L30, Suprema, Colonial, PV50, MC60)', default=True)
    install_alumina_bo = fields.Boolean(string='ALUMINA / Aluminios Bolivianos (Series 2000, 2500, 3500, 4200)', default=True)
    install_aluar_bo = fields.Boolean(string='ALUAR Distribución Bolivia (Herrero, Módena, Módena 2, A30 New, A40)', default=True)
    install_hydro_bo = fields.Boolean(string='HYDRO Extrusion Bolivia (Rotonda 640, Rotonda 750, HA62, HA110)', default=True)
    install_pvc_bo = fields.Boolean(string='TECNOPERFILES PVC Bolivia (Prime, Jumbo, Ecolife, Advance)', default=True)
    install_templado_bo = fields.Boolean(string='Sistemas Templados, Box y Barandas Bolivia (10mm / U / F)', default=True)

    cost_per_kg_alu = fields.Float(string='Costo Base Aluminio Bolivia (Bs./kg)', default=38.0, required=True)
    cost_per_kg_pvc = fields.Float(string='Costo Base PVC Bolivia (Bs./kg)', default=26.0, required=True)
    sale_markup_pct = fields.Float(string='Margen Lista Precio Venta (%)', default=35.0)
    generate_typologies_and_designs = fields.Boolean(
        string='Crear Tipologías Técnicas (Recetas) y Diseños Maestros por Serie en Bolivia',
        default=True,
    )
    update_existing_prices = fields.Boolean(
        string='Actualizar Costos en Perfiles Ya Existentes',
        default=False,
    )

    @api.model
    def default_get(self, fields_list):
        self.env['innova.extruder.brand'].sudo()._ensure_extruders_master_data()
        return super().default_get(fields_list)

    def _selected_brand_codes(self):
        self.ensure_one()
        codes = []
        if self.install_parsib_bo:
            codes.append('parsib_bo')
        if self.install_alumina_bo:
            codes.append('alumina_bo')
        if self.install_aluar_bo:
            codes.append('aluar_bo')
        if self.install_hydro_bo:
            codes.append('hydro_bo')
        if self.install_pvc_bo:
            codes.append('pvc_bo')
        if self.install_templado_bo:
            codes.append('templado_bo')
        return codes

    def _get_or_create_piece(self, name):
        Piece = self.env['innova.piece'].sudo()
        p = Piece.search([('name', '=ilike', name)], limit=1)
        if not p:
            p = Piece.create({'name': name})
        return p

    def _create_series_typology_and_design(self, serie_rec, specs_for_serie, glass_prod, hw_prod):
        Typology = self.env['product.typology'].sudo()
        TipCom = self.env['product.tipologia'].sudo()
        Scheme = self.env['product.scheme.design'].sudo()

        scode = serie_rec.code
        is_curtain = scode in ('BO-PV50', 'BO-MC60', 'BO-BAR-AL')
        is_fixed_glass = scode in ('BO-TMP-10',)
        t_code = f"TYP-{scode}"
        if is_curtain:
            t_name = f"Módulo Fachada / Baranda — {serie_rec.name}"
        elif is_fixed_glass:
            t_name = f"Paño Fijo Templado 10mm — {serie_rec.name}"
        else:
            t_name = f"Ventana Corrediza 2 Hojas — {serie_rec.name}"

        by_role = {}
        for sp in specs_for_serie:
            if sp.product_tmpl_id and sp.product_tmpl_id.product_variant_id:
                by_role.setdefault(sp.profile_role, []).append(sp.product_tmpl_id.product_variant_id)

        any_prof = next((v[0] for v in by_role.values() if v), False)
        if not any_prof:
            return False

        p_frame_tb = (by_role.get('frame_top_bot') or [any_prof])[0]
        p_frame_jb = (by_role.get('frame_jamb') or by_role.get('mullion') or [p_frame_tb])[0]
        p_sash_h = (by_role.get('sash_horiz') or by_role.get('transom') or [p_frame_tb])[0]
        p_sash_v = (by_role.get('sash_vert') or [p_frame_jb])[0]
        p_meet = (by_role.get('meeting_stile') or by_role.get('mullion') or [p_sash_v])[0]
        p_bead = (by_role.get('glazing_bead') or [p_sash_h])[0]

        if is_curtain:
            recipe_specs = [
                ('perfil', 'Columna / Montante Estructural', p_frame_jb, 'H', 2, 0.0, 'straight_90'),
                ('perfil', 'Travesaño / Zócalo Horizontal', p_sash_h, 'W - 50', 2, 0.0, 'straight_90'),
                ('vidrio', 'Paño de Vidrio Estructural', glass_prod, 'W - 2*GP - 2*PC | H - 2*GP - 2*PC', 1, 0.0, 'straight_90'),
            ]
            o_type, o_dir, leaves, w_std, h_std = 'fijo', 'none', 1, 1200.0, 2600.0
        elif is_fixed_glass:
            recipe_specs = [
                ('perfil', 'Perfil U Superior / Inferior', p_frame_tb, 'W', 2, 0.0, 'straight_90'),
                ('perfil', 'Perfil F Lateral', p_frame_jb, 'H - 30', 2, 0.0, 'straight_90'),
                ('vidrio', 'Paño Vidrio Templado 10mm', glass_prod, 'W - 10 | H - 15', 1, 0.0, 'straight_90'),
            ]
            o_type, o_dir, leaves, w_std, h_std = 'fijo', 'none', 1, 1400.0, 2100.0
        else:
            recipe_specs = [
                ('perfil', 'Marco Superior / Inferior', p_frame_tb, 'W', 2, 0.0, 'miter_45'),
                ('perfil', 'Jamba Lateral Marco', p_frame_jb, 'H', 2, 0.0, 'miter_45'),
                ('perfil', 'Zócalo / Cabezal de Hoja', p_sash_h, '(W + O) / 2', 4, 0.0, 'straight_90'),
                ('perfil', 'Parante Lateral de Hoja', p_sash_v, 'H - 65', 2, 0.0, 'straight_90'),
                ('perfil', 'Parante Central / Encuentro', p_meet, 'H - 65', 2, 0.0, 'straight_90'),
                ('perfil', 'Junquillo / Contravidrio', p_bead, '((W + O) / 2) + (H - 65)', 4, 20.0, 'straight_90'),
                ('vidrio', 'Paño de Vidrio', glass_prod, '((W + O) / 2) - 2*GP - 2*PC | H - 65 - 2*GP - 2*PC', 2, 0.0, 'straight_90'),
                ('herraje', 'Kit Herrajes y Rodamientos BO', hw_prod, '1', 2, 0.0, 'straight_90'),
            ]
            o_type, o_dir, leaves, w_std, h_std = 'corrediza', 'slide_all', 2, 1600.0, 1300.0

        typ_lines = []
        scheme_lines = []
        for ctype, pname, prod, form, mult, disc, jtype in recipe_specs:
            if not prod:
                continue
            piece = self._get_or_create_piece(pname)
            typ_lines.append((0, 0, {
                'component_type': ctype,
                'piece_id': piece.id,
                'product_id': prod.id,
                'formula': form,
                'multiplier': mult,
                'discount': disc,
                'joint_type': jtype,
            }))
            scheme_lines.append((0, 0, {
                'component_type': ctype,
                'piece_id': piece.id,
                'product_id': prod.id,
                'formula': form,
                'multiplier': mult,
                'discount': disc,
                'joint_type': jtype,
                'cost_price': prod.standard_price or 0.0,
            }))

        typ = Typology.search([('code', '=', t_code)], limit=1)
        if not typ:
            typ = Typology.create({
                'code': t_code,
                'name': t_name,
                'market_region': serie_rec.market_region or 'bolivia_latam',
                'serie_id': serie_rec.id,
                'leaf_count': leaves,
                'opening_type': o_type,
                'opening_dir': o_dir,
                'has_bottom_threshold': True,
                'line_ids': typ_lines,
            })

        if not TipCom.search([('name', '=', t_name), ('serie_id', '=', serie_rec.id)], limit=1):
            TipCom.create({
                'name': t_name,
                'serie_id': serie_rec.id,
                'cantidad_hojas': leaves,
            })

        d_code = f"DSN-{scode}"
        design = Scheme.search([('code', '=', d_code), ('is_sale_variant', '=', False)], limit=1)
        if not design:
            design = Scheme.create({
                'name': t_name,
                'code': d_code,
                'design_type': 'master',
                'is_sale_variant': False,
                'is_available_in_sales': True,
                'market_region': serie_rec.market_region or 'bolivia_latam',
                'is_auto_generated': True,
                'serie_id': serie_rec.id,
                'typology_id': typ.id,
                'material_type': serie_rec.material_family if serie_rec.material_family in ('aluminio', 'pvc', 'madera') else 'aluminio',
                'width_std': w_std,
                'height_std': h_std,
                'leaf_count': leaves,
                'opening_type': o_type,
                'opening_dir': o_dir,
                'has_bottom_threshold': True,
                'margin_percent': 30.0,
                'line_ids': scheme_lines,
            })
            if hasattr(design, 'action_recalculate'):
                design.with_context(innova_preserve_multipliers=True).action_recalculate()
            if hasattr(design, 'action_enable_for_sales'):
                design.action_enable_for_sales()
        return design

    def action_install_extruders_library(self):
        self.ensure_one()
        self.env['innova.extruder.brand'].sudo()._ensure_extruders_master_data()
        brand_codes = self._selected_brand_codes()
        if not brand_codes:
            raise UserError(_('Seleccione al menos una extrusora o sistema de Bolivia para instalar.'))

        Serie = self.env['product.serie'].sudo()
        Tmpl = self.env['product.template'].sudo()
        Product = self.env['product.product'].sudo()
        Spec = self.env['innova.extruder.profile.spec'].sudo()

        uom_m = self.env['uom.uom'].sudo().search([('name', '=', 'm')], limit=1)
        if not uom_m:
            uom_m = self.env.ref('uom.product_uom_meter', raise_if_not_found=False)

        glass_prod = Product.search(['|', ('default_code', 'ilike', 'VID-'), ('name', 'ilike', 'Vidrio')], limit=1)
        if not glass_prod:
            glass_prod = Product.create({
                'name': 'Vidrio Flotado / Templado 6mm BO (m²)',
                'default_code': 'VID-BO-6MM',
                'type': 'product',
                'standard_price': 65.0,
                'list_price': 95.0,
            })
        hw_prod = Product.search(['|', ('default_code', 'ilike', 'HERR-'), ('name', 'ilike', 'Herraje')], limit=1)
        if not hw_prod:
            hw_prod = Product.create({
                'name': 'Kit Herrajes y Rodamientos Estándar BO',
                'default_code': 'HERR-BO-01',
                'type': 'product',
                'standard_price': 35.0,
                'list_price': 55.0,
            })

        serie_records = {}
        for (
            b_code, s_code, s_name, region, mat_fam, ft, depth, ov, bar_l,
            gp, pc, ee, gasket, fl_cl, cen_cl, def_ix, def_iy, chex
        ) in EXTRUDER_SERIES_MASTER:
            if b_code not in brand_codes:
                continue
            s_rec = Serie.search([('code', '=', s_code)], limit=1)
            s_vals = {
                'name': s_name,
                'code': s_code,
                'market_region': region,
                'material_family': mat_fam,
                'frame_thickness': ft,
                'profile_depth': depth,
                'overlap_mm': ov,
                'bar_length_mm': bar_l,
                'glazing_pocket_depth_mm': gp,
                'perimeter_clearance_mm': pc,
                'glazing_channel_depth_mm': ee,
                'compressed_gasket_thickness_mm': gasket,
                'floor_clearance_mm': fl_cl,
                'central_meeting_clearance_mm': cen_cl,
                'default_ix_cm4': def_ix,
                'default_iy_cm4': def_iy,
                'color_hex': chex,
            }
            if not s_rec:
                s_rec = Serie.create(s_vals)
            else:
                s_rec.write(s_vals)
            serie_records[s_code] = s_rec

        specs = Spec.search([('brand_id.code', 'in', brand_codes)])
        markup_mult = 1.0 + (float(self.sale_markup_pct or 0.0) / 100.0)
        specs_by_serie = {}

        for sp in specs:
            s_rec = serie_records.get(sp.serie_code)
            specs_by_serie.setdefault(sp.serie_code, []).append(sp)
            kg_price = self.cost_per_kg_alu if sp.material_family == 'aluminio' else self.cost_per_kg_pvc
            calc_cost = round((sp.linear_weight_kg_m or 1.0) * float(kg_price or 38.0), 2)
            calc_price = round(calc_cost * markup_mult, 2)

            tmpl = sp.product_tmpl_id or Tmpl.search([('default_code', '=', sp.die_code)], limit=1)
            p_vals = {
                'name': sp.name,
                'default_code': sp.die_code,
                'weight': sp.linear_weight_kg_m,
                'is_structural_profile': sp.is_structural_profile,
                'structural_serie_id': s_rec.id if s_rec else False,
                'moment_of_inertia_ix_cm4': sp.moment_of_inertia_ix_cm4,
                'moment_of_inertia_iy_cm4': sp.moment_of_inertia_iy_cm4,
                'section_modulus_wx_cm3': sp.section_modulus_wx_cm3,
                'innova_tracks_color': True,
            }
            if not tmpl:
                create_vals = dict(
                    p_vals,
                    standard_price=calc_cost,
                    list_price=calc_price,
                    **({'type': 'consu', 'is_storable': True} if 'is_storable' in Tmpl._fields else {'detailed_type': 'product'}),
                )
                if uom_m:
                    create_vals['uom_id'] = uom_m.id
                    create_vals['uom_po_id'] = uom_m.id
                tmpl = Tmpl.create(create_vals)
            else:
                if self.update_existing_prices:
                    p_vals['standard_price'] = calc_cost
                    p_vals['list_price'] = calc_price
                tmpl.write(p_vals)

            sp.write({
                'product_tmpl_id': tmpl.id,
                'reference_cost_per_m': calc_cost,
            })

        if self.generate_typologies_and_designs:
            for s_code, s_rec in serie_records.items():
                self._create_series_typology_and_design(
                    s_rec,
                    specs_by_serie.get(s_code, []),
                    glass_prod,
                    hw_prod,
                )

        return {
            'type': 'ir.actions.act_window',
            'name': _('Catálogo Oficial de Matrices Bolivia Instaladas'),
            'res_model': 'innova.extruder.profile.spec',
            'view_mode': 'tree,form',
            'domain': [('brand_id.code', 'in', brand_codes)],
        }
