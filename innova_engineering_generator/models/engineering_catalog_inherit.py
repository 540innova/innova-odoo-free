# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _

MARKET_REGION_SELECTION = [
    ('bolivia_latam', 'Bolivia y Sudamérica (L20/L25/L30/Suprema/Módena/A30/PVC)'),
    ('europe_en', 'Europa (Norma EN — PVC Canal 16 / RPT / Elevable)'),
    ('north_america_nfrc', 'Norteamérica (Norma NFRC / AAMA — Hung / Casement)'),
    ('global_facade', 'Fachadas y Muro Cortina Global (Stick / Storefront)'),
    ('universal', 'Universal / Multi-Mercado'),
]


def evaluate_single_design_engineering_checks(
    serie_rec,
    width_mm,
    height_mm,
    leaf_count,
    opening_type,
    glass_thickness_mm,
    lines_spec,
):
    """Evaluate constructive engineering rules for a single parametric opening design:
    1. Glazing channel compatibility: glass_thickness + 2*gasket <= glazing_channel_depth_mm (Ee)
    2. Max glass weight per leaf: > 60 kg hinged/projecting/tilt-turn; > 85 kg sliding
    3. Dimensional bounds & ergonomic sash limits (width > 1100 mm, aspect ratio width > height)
    4. Recipe completeness (has profiles & glass when not blind)
    """
    warnings = []
    W = float(width_mm or 1000.0)
    H = float(height_mm or 1000.0)
    leaves = max(1, int(leaf_count or 1))
    otype = opening_type or 'fijo'
    thick = float(glass_thickness_mm or 6.0)

    # 1. Glazing channel compatibility
    if serie_rec:
        ee = float(serie_rec.glazing_channel_depth_mm or 20.0)
        gasket = float(serie_rec.compressed_gasket_thickness_mm or 3.0)
        required_channel = thick + (2.0 * gasket)
        if ee > 0 and required_channel > ee:
            warnings.append(
                _('Incompatibilidad de canaleta en serie %s: vidrio (%.1f mm) + 2 burletes (%.1f mm) = %.1f mm supera la canaleta útil Ee (%.1f mm).')
                % (serie_rec.name, thick, 2.0 * gasket, required_channel, ee)
            )

    # 2. Ergonomic sash limits & aspect ratio
    leaf_w = W / leaves
    is_hinged = otype in ('batiente', 'proyectante')
    if is_hinged:
        if leaf_w > 1100.0:
            warnings.append(
                _('Ancho por hoja (%.0f mm) supera el límite ergonómico recomendado (1100 mm) para apertura %s; considere dividir en más hojas o usar corrediza.')
                % (leaf_w, otype)
            )
        if H > 2450.0:
            warnings.append(
                _('Alto de hoja (%.0f mm) supera 2450 mm; se recomienda incorporar banderola o montante superior.')
                % H
            )
        if leaves == 1 and leaf_w > H:
            warnings.append(
                _('Relación de esbeltez: el ancho de hoja (%.0f mm) supera el alto (%.0f mm) en apertura batiente de 1 hoja, generando riesgo de descuelgue de bisagras.')
                % (leaf_w, H)
            )

    # 3. Max glass weight per leaf
    gp = float(serie_rec.glazing_pocket_depth_mm if serie_rec else 12.0)
    pc = float(serie_rec.perimeter_clearance_mm if serie_rec else 4.0)
    net_leaf_w_m = max(0.05, (leaf_w - (2.0 * gp) - (2.0 * pc)) / 1000.0)
    net_leaf_h_m = max(0.05, (H - (2.0 * gp) - (2.0 * pc)) / 1000.0)
    leaf_glass_kg = net_leaf_w_m * net_leaf_h_m * thick * 2.5

    if is_hinged and leaf_glass_kg > 60.0:
        warnings.append(
            _('Peso estimado por hoja de vidrio (~%.1f kg) supera los 60 kg recomendados para herrajes batientes/proyectantes/oscilobatientes.')
            % leaf_glass_kg
        )
    elif otype == 'corrediza' and leaf_glass_kg > 85.0:
        warnings.append(
            _('Peso estimado por hoja de vidrio (~%.1f kg) supera los 85 kg para rodamientos corredizos estándar; evalúe dividir en más hojas o usar sistema elevable.')
            % leaf_glass_kg
        )

    # 4. Recipe completeness
    if lines_spec is not None:
        has_profile = any(l.get('component_type') == 'perfil' for l in lines_spec)
        has_glass = any(l.get('component_type') == 'vidrio' for l in lines_spec)
        if not has_profile:
            warnings.append(_('El despiece actual no incluye perfiles principales (component_type = perfil).'))
        if not has_glass and otype != 'techo':
            warnings.append(_('El despiece actual no incluye paño de vidrio (component_type = vidrio).'))

    return list(dict.fromkeys(warnings))


class ProductSerieMultimarket(models.Model):
    _inherit = 'product.serie'

    market_region = fields.Selection(
        MARKET_REGION_SELECTION,
        string='Mercado / Norma',
        default='bolivia_latam',
    )
    material_family = fields.Selection([
        ('aluminio', 'Aluminio'),
        ('pvc', 'PVC'),
        ('madera', 'Madera'),
        ('mixto', 'Mixto / Muro Cortina'),
    ], string='Material Principal', default='aluminio')


class ProductTypologyMultimarket(models.Model):
    _inherit = 'product.typology'

    code = fields.Char(string='Código Técnico', index=True)
    market_region = fields.Selection(
        MARKET_REGION_SELECTION,
        string='Mercado / Norma',
        default='bolivia_latam',
    )


class ProductSchemeDesignGeneratorInherit(models.Model):
    _inherit = 'product.scheme.design'

    market_region = fields.Selection(
        MARKET_REGION_SELECTION,
        string='Mercado / Norma',
        default='bolivia_latam',
    )
    is_auto_generated = fields.Boolean(
        string='Generado Automáticamente',
        default=False,
        readonly=True,
    )
    nlp_source_prompt = fields.Char(
        string='Descripción Técnica / Prompt Origen',
        readonly=True,
    )

    def action_open_engineering_generator(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Generador Inteligente de Diseños de Ingeniería'),
            'res_model': 'innova.engineering.design.generator',
            'view_mode': 'form',
            'target': 'current',
        }

    def action_open_engineering_catalog_seeder(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Catálogo Multi-Mercado (Series, Tipologías y Diseños)'),
            'res_model': 'innova.engineering.catalog.seed.wizard',
            'view_mode': 'form',
            'target': 'new',
        }

    @api.model
    def _ensure_multimarket_engineering_catalog(self):
        """Idempotently seed international and regional Series (`product.serie`) and Pieces (`innova.piece`)."""
        Serie = self.env['product.serie'].sudo()
        Piece = self.env['innova.piece'].sudo()

        # Ensure standard technical pieces exist
        pieces_names = [
            'Marco Superior (Cabezal)',
            'Marco Inferior (Riel / Umbral)',
            'Jamba Lateral Marco',
            'Zócalo / Cabezal de Hoja',
            'Parante Lateral de Hoja',
            'Parante Central / Traslape',
            'Junquillo / Contravidrio',
            'Paño de Vidrio',
            'Kit de Herrajes y Rodamientos',
            'Burlete EPDM Perimetral',
            'Felpa / Cepillo Hermético',
        ]
        for pname in pieces_names:
            if not Piece.search([('name', '=ilike', pname)], limit=1):
                Piece.create({'name': pname})

        # (code, name, region, mat, frame_t, depth, overlap, bar_len, kerf, gp, pc, ee, gasket, floor_cl, central_cl, color_hex)
        series_catalog = [
            # Bolivia & South America
            ('L20', 'Línea 20 (Económica Corrediza)', 'bolivia_latam', 'aluminio', 35.0, 50.0, 20.0, 6000.0, 5.0, 10.0, 4.0, 16.0, 3.0, 8.0, 4.0, '#64748b'),
            ('L25', 'Línea 25 (Residencial Estándar)', 'bolivia_latam', 'aluminio', 45.0, 65.0, 25.0, 6000.0, 5.0, 12.0, 4.0, 20.0, 3.0, 8.0, 4.0, '#1e293b'),
            ('L30', 'Línea 30 (Semipesada / Puertas)', 'bolivia_latam', 'aluminio', 52.0, 80.0, 28.0, 6000.0, 5.0, 14.0, 4.0, 22.0, 3.5, 10.0, 4.0, '#0f172a'),
            ('SUP', 'Serie Suprema (Alta Prestación)', 'bolivia_latam', 'aluminio', 55.0, 85.0, 30.0, 6000.0, 5.0, 15.0, 5.0, 26.0, 3.5, 10.0, 4.0, '#334155'),
            ('PRB', 'Serie Probba (Hermética Europea LATAM)', 'bolivia_latam', 'aluminio', 58.0, 75.0, 28.0, 6000.0, 5.0, 15.0, 5.0, 28.0, 4.0, 10.0, 4.0, '#1e293b'),
            ('MOD', 'Serie Módena (Estándar Sudamérica)', 'bolivia_latam', 'aluminio', 48.0, 70.0, 24.0, 6000.0, 5.0, 13.0, 4.0, 24.0, 3.5, 8.0, 4.0, '#475569'),
            ('HER', 'Serie Herrero (Tradicional)', 'bolivia_latam', 'aluminio', 40.0, 55.0, 20.0, 6000.0, 5.0, 10.0, 4.0, 18.0, 3.0, 8.0, 4.0, '#94a3b8'),
            ('A30', 'Serie A30 New (Gran Luz / DVH)', 'bolivia_latam', 'aluminio', 62.0, 95.0, 32.0, 6000.0, 5.0, 16.0, 5.0, 34.0, 4.0, 10.0, 5.0, '#0f172a'),
            ('PVC-60', 'Serie PVC Residencial 60 mm (3 Cámaras)', 'bolivia_latam', 'pvc', 60.0, 60.0, 24.0, 5800.0, 5.0, 15.0, 5.0, 28.0, 4.0, 8.0, 4.0, '#f8fafc'),

            # Europe EN Standard
            ('PVC-C16-70', 'PVC Europeo Canal 16 - 70 mm (5 Cámaras EN)', 'europe_en', 'pvc', 70.0, 70.0, 22.0, 6000.0, 5.0, 16.0, 5.0, 36.0, 4.0, 10.0, 4.0, '#f1f5f9'),
            ('PVC-C16-82', 'PVC Europeo Passivhaus 82 mm (Triple Vidrio EN)', 'europe_en', 'pvc', 82.0, 82.0, 24.0, 6000.0, 5.0, 18.0, 5.0, 48.0, 4.5, 10.0, 4.0, '#e2e8f0'),
            ('RPT-65', 'Aluminio Rotura Puente Térmico RPT-65 (EN)', 'europe_en', 'aluminio', 65.0, 65.0, 22.0, 6000.0, 5.0, 16.0, 5.0, 34.0, 4.0, 10.0, 4.0, '#334155'),
            ('RPT-75', 'Aluminio RPT-75 Alta Atenuación Acústica (EN)', 'europe_en', 'aluminio', 75.0, 75.0, 24.0, 6000.0, 5.0, 18.0, 5.0, 44.0, 4.5, 10.0, 4.0, '#1e293b'),
            ('RPT-LIFT', 'Corrediza Elevable RPT Lift & Slide (EN)', 'europe_en', 'aluminio', 85.0, 160.0, 40.0, 6000.0, 5.0, 18.0, 6.0, 44.0, 4.5, 12.0, 6.0, '#0f172a'),

            # North America NFRC / AAMA
            ('NA-VINYL', 'North America Vinyl Thermal Series (NFRC)', 'north_america_nfrc', 'pvc', 68.0, 82.0, 22.0, 6000.0, 5.0, 15.0, 5.0, 28.0, 3.5, 8.0, 4.0, '#f8fafc'),
            ('NA-ALU-TB', 'North America Aluminum Thermal Break (AAMA)', 'north_america_nfrc', 'aluminio', 64.0, 88.0, 24.0, 6000.0, 5.0, 16.0, 5.0, 32.0, 4.0, 8.0, 4.0, '#475569'),

            # Global Facades & Curtain Walls
            ('CW-STICK-50', 'Muro Cortina Stick 50×120 mm (Fachada Global)', 'global_facade', 'mixto', 50.0, 120.0, 0.0, 6000.0, 5.0, 18.0, 6.0, 36.0, 4.5, 0.0, 0.0, '#0f172a'),
            ('SF-100', 'Storefront Comercial 100×45 mm (Tráfico Pesado)', 'global_facade', 'aluminio', 45.0, 100.0, 0.0, 6000.0, 5.0, 16.0, 5.0, 28.0, 4.0, 12.0, 4.0, '#1e293b'),
        ]

        for (
            code, name, region, mat, ft, depth, ov, bar_l, kerf,
            gp, pc, ee, gasket, fl_cl, cen_cl, chex
        ) in series_catalog:
            existing = Serie.search([('code', '=', code)], limit=1)
            if existing:
                upd = {}
                if not existing.market_region:
                    upd['market_region'] = region
                if not existing.material_family:
                    upd['material_family'] = mat
                if upd:
                    existing.write(upd)
            else:
                Serie.create({
                    'code': code,
                    'name': name,
                    'market_region': region,
                    'material_family': mat,
                    'frame_thickness': ft,
                    'profile_depth': depth,
                    'overlap_mm': ov,
                    'bar_length_mm': bar_l,
                    'saw_kerf_mm': kerf,
                    'glazing_pocket_depth_mm': gp,
                    'perimeter_clearance_mm': pc,
                    'glazing_channel_depth_mm': ee,
                    'compressed_gasket_thickness_mm': gasket,
                    'floor_clearance_mm': fl_cl,
                    'central_meeting_clearance_mm': cen_cl,
                    'color_hex': chex,
                })
        return True
