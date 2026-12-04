# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import fields, models, _

# Standardized Multi-Market Engineering Catalog (Series + Typology + Master Scheme Design)
# Tuple: (code, name, region, serie_code, mat, otype, odir, leaves, thresh, w_mm, h_mm, glass_thick)
MULTIMARKET_ENGINEERING_DESIGNS = [
    # --- 1. BOLIVIA & SOUTH AMERICA (12 Master Engineering Designs) ---
    ('BO-L20-CORR-2H', '[BO/LATAM] Ventana Corrediza Línea 20 (2 Hojas)', 'bolivia_latam', 'L20', 'aluminio', 'corrediza', 'slide_all', 2, True, 1200, 1000, 4.0),
    ('BO-L25-CORR-2H', '[BO/LATAM] Ventana Corrediza Línea 25 (2 Hojas)', 'bolivia_latam', 'L25', 'aluminio', 'corrediza', 'slide_all', 2, True, 1500, 1200, 6.0),
    ('BO-L25-CORR-3H', '[BO/LATAM] Ventana Corrediza Línea 25 (3 Hojas / 3 Rieles)', 'bolivia_latam', 'L25', 'aluminio', 'corrediza', 'slide_all', 3, True, 2400, 1400, 6.0),
    ('BO-SUP-MAMP-4H', '[BO/LATAM] Mampara Terraza Suprema 4 Hojas (O-X-X-O)', 'bolivia_latam', 'SUP', 'aluminio', 'corrediza', 'slide_center', 4, True, 3600, 2200, 8.0),
    ('BO-L25-PROY-1H', '[BO/LATAM] Ventana Proyectante / Banderola Línea 25', 'bolivia_latam', 'L25', 'aluminio', 'proyectante', 'top', 1, True, 800, 1000, 6.0),
    ('BO-L25-VASI-1H', '[BO/LATAM] Ventana Vasistas / Baño Línea 25', 'bolivia_latam', 'L25', 'aluminio', 'proyectante', 'bottom', 1, True, 900, 600, 6.0),
    ('BO-L30-PUER-1H', '[BO/LATAM] Puerta Batiente Línea 30 (1 Hoja Sin Umbral)', 'bolivia_latam', 'L30', 'aluminio', 'batiente', 'left', 1, False, 950, 2150, 8.0),
    ('BO-L30-PUER-2H', '[BO/LATAM] Puerta Doble Batiente Línea 30 (2 Hojas)', 'bolivia_latam', 'L30', 'aluminio', 'batiente', 'both', 2, False, 1600, 2150, 8.0),
    ('BO-MOD-BAT-1H', '[BO/LATAM] Ventana Practicable Serie Módena (1 Hoja)', 'bolivia_latam', 'MOD', 'aluminio', 'batiente', 'right', 1, True, 850, 1300, 6.0),
    ('BO-A30-FIJO-PAN', '[BO/LATAM] Paño Fijo Panorámico Serie A30 New', 'bolivia_latam', 'A30', 'aluminio', 'fijo', 'none', 1, True, 2000, 1800, 8.0),
    ('BO-PRB-CORR-2H', '[BO/LATAM] Ventana Hermética Serie Probba (2 Hojas)', 'bolivia_latam', 'PRB', 'aluminio', 'corrediza', 'slide_all', 2, True, 1800, 1400, 6.0),
    ('BO-PVC60-CORR-2H', '[BO/LATAM] Ventana Corrediza PVC Residencial 60 mm', 'bolivia_latam', 'PVC-60', 'pvc', 'corrediza', 'slide_all', 2, True, 1600, 1300, 6.0),

    # --- 2. EUROPE EN STANDARD (6 Master Engineering Designs) ---
    ('EU-PVC70-OSC-1H', '[EUROPA EN] Ventana Oscilobatiente PVC Canal 16 (1 Hoja)', 'europe_en', 'PVC-C16-70', 'pvc', 'batiente', 'right', 1, True, 1000, 1400, 10.0),
    ('EU-PVC70-OSC-2H', '[EUROPA EN] Ventana Oscilobatiente Doble Hoja PVC Canal 16', 'europe_en', 'PVC-C16-70', 'pvc', 'batiente', 'both', 2, True, 1500, 1450, 10.0),
    ('EU-PVC82-PASSIV', '[EUROPA EN] Ventana Passivhaus 82 mm Triple Vidrio', 'europe_en', 'PVC-C16-82', 'pvc', 'batiente', 'left', 1, True, 1100, 1500, 10.0),
    ('EU-RPT65-BAT-1H', '[EUROPA EN] Ventana Aluminio RPT-65 Practicable', 'europe_en', 'RPT-65', 'aluminio', 'batiente', 'right', 1, True, 950, 1400, 10.0),
    ('EU-RPT75-BALC', '[EUROPA EN] Puerta Balconera RPT-75 Alta Acústica', 'europe_en', 'RPT-75', 'aluminio', 'batiente', 'left', 1, False, 1000, 2250, 10.0),
    ('EU-RPT-LIFT-2H', '[EUROPA EN] Corrediza Elevable Lift & Slide RPT', 'europe_en', 'RPT-LIFT', 'aluminio', 'corrediza', 'slide_right', 2, True, 3200, 2350, 10.0),

    # --- 3. NORTH AMERICA NFRC / AAMA (4 Master Engineering Designs) ---
    ('NA-VINYL-DH', '[USA/NFRC] Double Hung Vinyl Thermal Window', 'north_america_nfrc', 'NA-VINYL', 'pvc', 'guillotina', 'both', 2, True, 950, 1550, 8.0),
    ('NA-VINYL-SH', '[USA/NFRC] Single Hung Vinyl Thermal Window', 'north_america_nfrc', 'NA-VINYL', 'pvc', 'guillotina', 'bottom', 2, True, 900, 1450, 6.0),
    ('NA-ALUTB-CASE', '[USA/NFRC] AAMA Casement Window (Crank Out)', 'north_america_nfrc', 'NA-ALU-TB', 'aluminio', 'batiente', 'right', 1, True, 800, 1400, 8.0),
    ('NA-ALUTB-AWN', '[USA/NFRC] AAMA Awning Projecting Window', 'north_america_nfrc', 'NA-ALU-TB', 'aluminio', 'proyectante', 'top', 1, True, 1100, 750, 6.0),

    # --- 4. GLOBAL FACADES & CURTAIN WALLS (4 Master Engineering Designs) ---
    ('GL-CW50-FIX', '[FACHADA] Módulo Fijo Muro Cortina Stick 50 mm', 'global_facade', 'CW-STICK-50', 'aluminio', 'fijo', 'none', 1, True, 1200, 2800, 10.0),
    ('GL-CW50-PROJ', '[FACHADA] Módulo Proyectante Oculto Muro Cortina 50 mm', 'global_facade', 'CW-STICK-50', 'aluminio', 'proyectante', 'top', 1, True, 1200, 1500, 10.0),
    ('GL-SF100-DOOR', '[FACHADA] Puerta Comercial Storefront 100×45 Tráfico Pesado', 'global_facade', 'SF-100', 'aluminio', 'batiente', 'left', 1, False, 1050, 2300, 10.0),
    ('GL-SF100-VIT', '[FACHADA] Vitrina Comercial Fija Storefront 100×45', 'global_facade', 'SF-100', 'aluminio', 'fijo', 'none', 1, True, 2400, 2600, 10.0),
]


class InnovaEngineeringCatalogSeedWizard(models.TransientModel):
    _name = 'innova.engineering.catalog.seed.wizard'
    _description = 'Sembrador en Lote de Catálogo Multi-Mercado de Ingeniería'

    market_region = fields.Selection([
        ('all', 'Todos los Mercados (18 Series + 26 Tipologías y Diseños Maestros)'),
        ('bolivia_latam', 'Bolivia y Sudamérica (9 Series + 12 Diseños L20/L25/L30/Suprema/Módena/A30/PVC)'),
        ('europe_en', 'Europa Norma EN (5 Series + 6 Diseños PVC Canal 16 / RPT / Lift & Slide)'),
        ('north_america_nfrc', 'Norteamérica Norma NFRC / AAMA (2 Series + 4 Diseños Hung / Casement / Awning)'),
        ('global_facade', 'Fachadas y Muro Cortina (2 Series + 4 Diseños Stick 50 / Storefront)'),
    ], string='Mercado a Poblar', default='all', required=True)

    enable_designs_in_sales = fields.Boolean(
        string='Habilitar Todos los Diseños Generados en Ventas',
        default=True,
    )
    overwrite_existing = fields.Boolean(
        string='Actualizar Registros Existentes con el Mismo Código',
        default=False,
    )

    def action_seed_engineering_catalog(self):
        self.ensure_one()
        Scheme = self.env['product.scheme.design'].sudo()
        Scheme._ensure_multimarket_engineering_catalog()

        Serie = self.env['product.serie'].sudo()
        Typology = self.env['product.typology'].sudo()
        TipCom = self.env['product.tipologia'].sudo()
        GenModel = self.env['innova.engineering.design.generator']

        created_design_ids = []
        for (
            code, name, region, s_code, mat, otype, odir, leaves, thresh, w_mm, h_mm, g_thick
        ) in MULTIMARKET_ENGINEERING_DESIGNS:
            if self.market_region != 'all' and region != self.market_region:
                continue

            serie = Serie.search([('code', '=', s_code)], limit=1)
            if not serie:
                continue

            # 1. Ensure Commercial Catalog entry (product.tipologia)
            if not TipCom.search([('name', '=', name), ('serie_id', '=', serie.id)], limit=1):
                TipCom.create({
                    'name': name,
                    'serie_id': serie.id,
                    'cantidad_hojas': leaves,
                })

            # 2. Build recipe lines via generator helper
            gen_helper = GenModel.new({
                'name': name,
                'code': code,
                'market_region': region,
                'serie_id': serie.id,
                'material_type': mat if mat in ('aluminio', 'pvc', 'madera') else 'aluminio',
                'opening_type': otype,
                'opening_dir': odir,
                'leaf_count': leaves,
                'has_bottom_threshold': thresh,
                'width_std': float(w_mm),
                'height_std': float(h_mm),
                'glass_thickness_mm': float(g_thick),
            })
            recipe_cmds = gen_helper._build_parametric_recipe_commands()

            # 3. Ensure Technical Typology (product.typology + product.typology.line)
            typ = Typology.search([('code', '=', code)], limit=1)
            typ_lines = [
                (0, 0, {
                    'component_type': cmd[2]['component_type'],
                    'piece_id': cmd[2]['piece_id'],
                    'product_id': cmd[2]['product_id'],
                    'formula': cmd[2]['formula'],
                    'multiplier': cmd[2]['multiplier'],
                    'discount': cmd[2]['discount'],
                    'joint_type': cmd[2]['joint_type'],
                })
                for cmd in recipe_cmds if cmd[0] == 0
            ]
            if not typ:
                typ = Typology.create({
                    'code': code,
                    'name': name,
                    'market_region': region,
                    'serie_id': serie.id,
                    'leaf_count': leaves,
                    'opening_type': otype,
                    'opening_dir': odir,
                    'has_bottom_threshold': thresh,
                    'line_ids': typ_lines,
                })
            elif self.overwrite_existing:
                typ.line_ids.unlink()
                typ.write({
                    'name': name,
                    'market_region': region,
                    'serie_id': serie.id,
                    'leaf_count': leaves,
                    'opening_type': otype,
                    'opening_dir': odir,
                    'has_bottom_threshold': thresh,
                    'line_ids': typ_lines,
                })

            # 4. Ensure Master Engineering Design (product.scheme.design)
            existing_design = Scheme.search([('code', '=', code), ('is_sale_variant', '=', False)], limit=1)
            if existing_design and not self.overwrite_existing:
                created_design_ids.append(existing_design.id)
                continue

            scheme_lines = [
                (0, 0, {
                    'component_type': cmd[2]['component_type'],
                    'piece_id': cmd[2]['piece_id'],
                    'product_id': cmd[2]['product_id'],
                    'formula': cmd[2]['formula'],
                    'multiplier': cmd[2]['multiplier'],
                    'discount': cmd[2]['discount'],
                    'joint_type': cmd[2]['joint_type'],
                    'cost_price': cmd[2]['cost_price'],
                    'glass_thickness_mm': float(g_thick) if cmd[2]['component_type'] == 'vidrio' else 4.0,
                })
                for cmd in recipe_cmds if cmd[0] == 0
            ]
            d_vals = {
                'name': name,
                'code': code,
                'design_type': 'master',
                'is_sale_variant': False,
                'is_available_in_sales': bool(self.enable_designs_in_sales),
                'market_region': region,
                'is_auto_generated': True,
                'serie_id': serie.id,
                'typology_id': typ.id,
                'material_type': mat if mat in ('aluminio', 'pvc', 'madera') else 'aluminio',
                'width_std': float(w_mm),
                'height_std': float(h_mm),
                'leaf_count': leaves,
                'opening_type': otype,
                'opening_dir': odir,
                'has_bottom_threshold': thresh,
                'margin_percent': 30.0,
                'line_ids': ([(5, 0, 0)] + scheme_lines) if existing_design else scheme_lines,
            }
            if existing_design:
                existing_design.write(d_vals)
                target_design = existing_design
            else:
                target_design = Scheme.create(d_vals)

            if hasattr(target_design, 'action_recalculate'):
                target_design.with_context(innova_preserve_multipliers=True).action_recalculate()
            if self.enable_designs_in_sales and hasattr(target_design, 'action_enable_for_sales'):
                target_design.action_enable_for_sales()
            created_design_ids.append(target_design.id)

        return {
            'type': 'ir.actions.act_window',
            'name': _('Diseños de Ingeniería Multi-Mercado Generados'),
            'res_model': 'product.scheme.design',
            'view_mode': 'kanban,tree,form',
            'domain': [('id', 'in', created_design_ids)],
        }
