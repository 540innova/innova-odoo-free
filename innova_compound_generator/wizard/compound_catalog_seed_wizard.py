# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import fields, models, _

# 60 Standardized Multi-Market Compound Templates:
# 22 bolivia_latam + 14 europe_en + 12 north_america_nfrc + 12 global_facade = 60
# Tuple: (code, name, market_region, arch_family, W, H, cells_tuple_list)
# Cell tuple: (row, col, w_ratio, h_ratio, cell_code)
MULTIMARKET_TEMPLATES_CATALOG = [
    # =========================================================================
    # 1. BOLIVIA & SOUTH AMERICA (22 Templates: L20, L25, L30, Suprema, Probba, Módena, Herrero, A30, PVC)
    # =========================================================================
    ('bo_l25_3x2_band_corr', '[BO/LATAM] Ventana 3 Paños + Banderola Sup. y Corrediza Central', 'bolivia_latam', 'window_transom', 2400, 1800, [
        (1, 1, 33.33, 30.0, 'proyectante'), (1, 2, 33.33, 30.0, 'fijo_x'), (1, 3, 33.34, 30.0, 'proyectante'),
        (2, 1, 33.33, 70.0, 'fijo_x'), (2, 2, 33.33, 70.0, 'corrediza_2h'), (2, 3, 33.34, 70.0, 'fijo_x'),
    ]),
    ('bo_l25_2x2_band_corr2h', '[BO/LATAM] Ventana Banderola 2 Paños + Corrediza 2 Hojas', 'bolivia_latam', 'window_transom', 1800, 1600, [
        (1, 1, 50.0, 30.0, 'fijo_x'), (1, 2, 50.0, 30.0, 'fijo_x'),
        (2, 1, 100.0, 70.0, 'corrediza_2h'),
    ]),
    ('bo_suprema_mampara_4h_fijos', '[BO/LATAM] Mampara Terraza Corrediza 4 Hojas + 2 Fijos Laterales', 'bolivia_latam', 'sliding_patio_sidelights', 4200, 2300, [
        (1, 1, 20.0, 100.0, 'fijo_x'), (1, 2, 60.0, 100.0, 'corrediza_4h'), (1, 3, 20.0, 100.0, 'fijo_x'),
    ]),
    ('bo_l25_corrediza_3r_band', '[BO/LATAM] Ventana Corrediza 3 Rieles + Banderola Continua', 'bolivia_latam', 'window_transom', 2700, 1750, [
        (1, 1, 100.0, 28.0, 'fijo_x'),
        (2, 1, 100.0, 72.0, 'corrediza_3h'),
    ]),
    ('bo_puerta_principal_band_lat', '[BO/LATAM] Puerta Principal Batiente + Montante y 2 Fijos Laterales', 'bolivia_latam', 'entrance_door_sidelights', 1900, 2500, [
        (1, 1, 25.0, 22.0, 'fijo_x'), (1, 2, 50.0, 22.0, 'fijo_x'), (1, 3, 25.0, 22.0, 'fijo_x'),
        (2, 1, 25.0, 78.0, 'fijo_x'), (2, 2, 50.0, 78.0, 'puerta_1h'), (2, 3, 25.0, 78.0, 'fijo_x'),
    ]),
    ('bo_ventana_zocalo_ciego_3x2', '[BO/LATAM] Ventana Corrediza Superior + Zócalo Ciego Aluminio/ACP', 'bolivia_latam', 'window_sill_kickplate', 2400, 2100, [
        (1, 1, 33.33, 75.0, 'fijo_x'), (1, 2, 33.33, 75.0, 'corrediza_2h'), (1, 3, 33.34, 75.0, 'fijo_x'),
        (2, 1, 33.33, 25.0, 'panel_ciego'), (2, 2, 33.33, 25.0, 'panel_ciego'), (2, 3, 33.34, 25.0, 'panel_ciego'),
    ]),
    ('bo_modena_batientes_lat_fijo', '[BO/LATAM] Ventana 3 Cuerpos Batientes Laterales + Fijo Central', 'bolivia_latam', 'window_transom', 2200, 1500, [
        (1, 1, 28.0, 100.0, 'batiente_izq'), (1, 2, 44.0, 100.0, 'fijo_x'), (1, 3, 28.0, 100.0, 'batiente_der'),
    ]),
    ('bo_bano_proyectante_fijo', '[BO/LATAM] Ventana Baño/Cocina Proyectante Superior + Fijo Inferior', 'bolivia_latam', 'window_transom', 900, 1400, [
        (1, 1, 100.0, 45.0, 'proyectante'),
        (2, 1, 100.0, 55.0, 'fijo_x'),
    ]),
    ('bo_lavanderia_celosia_corr', '[BO/LATAM] Cerramiento Lavandería Celosía Ventilada + Corrediza', 'bolivia_latam', 'custom_matrix', 2000, 1600, [
        (1, 1, 35.0, 100.0, 'celosia_fija'), (1, 2, 65.0, 100.0, 'corrediza_2h'),
    ]),
    ('bo_oficina_mampara_doble_band', '[BO/LATAM] Mampara Oficina Puerta Batiente + 2 Fijos + Banderola', 'bolivia_latam', 'entrance_door_sidelights', 2800, 2600, [
        (1, 1, 35.0, 20.0, 'fijo_limpio'), (1, 2, 32.5, 20.0, 'fijo_limpio'), (1, 3, 32.5, 20.0, 'fijo_limpio'),
        (2, 1, 35.0, 80.0, 'puerta_1h'), (2, 2, 32.5, 80.0, 'fijo_limpio'), (2, 3, 32.5, 80.0, 'fijo_limpio'),
    ]),
    ('bo_antepecho_vidrio_2x2', '[BO/LATAM] Ventana Balcón Corrediza + Antepecho Vidrio Seguridad', 'bolivia_latam', 'window_sill_kickplate', 2400, 2200, [
        (1, 1, 100.0, 62.0, 'corrediza_2h'),
        (2, 1, 50.0, 38.0, 'fijo_x'), (2, 2, 50.0, 38.0, 'fijo_x'),
    ]),
    ('bo_doble_batiente_banderola', '[BO/LATAM] Puerta Doble Batiente + Banderola Proyectante Superior', 'bolivia_latam', 'entrance_door_sidelights', 1800, 2500, [
        (1, 1, 100.0, 22.0, 'proyectante'),
        (2, 1, 100.0, 78.0, 'batiente_2h'),
    ]),
    ('bo_l20_dormitorio_corr_fijo', '[BO/LATAM] Ventana Dormitorio L20 Corrediza 2H + Fijo Lateral', 'bolivia_latam', 'sliding_patio_sidelights', 2000, 1400, [
        (1, 1, 65.0, 100.0, 'corrediza_2h'), (1, 2, 35.0, 100.0, 'fijo_x'),
    ]),
    ('bo_l25_sala_3cuerpos_corr_lat', '[BO/LATAM] Ventana Sala L25 Corredizas Laterales + Fijo Panorámico', 'bolivia_latam', 'sliding_patio_sidelights', 3000, 1600, [
        (1, 1, 30.0, 100.0, 'corrediza_2h'), (1, 2, 40.0, 100.0, 'fijo_limpio'), (1, 3, 30.0, 100.0, 'corrediza_2h'),
    ]),
    ('bo_suprema_mampara_4h_band', '[BO/LATAM] Mampara Suprema 4 Hojas + Banderola Superior 4 Paños', 'bolivia_latam', 'window_transom', 3800, 2500, [
        (1, 1, 25.0, 22.0, 'fijo_x'), (1, 2, 25.0, 22.0, 'proyectante'), (1, 3, 25.0, 22.0, 'proyectante'), (1, 4, 25.0, 22.0, 'fijo_x'),
        (2, 1, 100.0, 78.0, 'corrediza_4h'),
    ]),
    ('bo_l30_quincho_4cuerpos', '[BO/LATAM] Cerramiento Quincho / Galería 4 Cuerpos (2 Corredizas + 2 Fijos)', 'bolivia_latam', 'sliding_patio_sidelights', 4400, 2300, [
        (1, 1, 20.0, 100.0, 'fijo_x'), (1, 2, 30.0, 100.0, 'corrediza_2h'), (1, 3, 30.0, 100.0, 'corrediza_2h'), (1, 4, 20.0, 100.0, 'fijo_x'),
    ]),
    ('bo_puerta_1sidelight_band', '[BO/LATAM] Puerta Ingreso Asimétrica + 1 Fijo Lateral y Montante', 'bolivia_latam', 'entrance_door_sidelights', 1450, 2450, [
        (1, 1, 65.0, 20.0, 'fijo_x'), (1, 2, 35.0, 20.0, 'fijo_x'),
        (2, 1, 65.0, 80.0, 'puerta_1h'), (2, 2, 35.0, 80.0, 'fijo_x'),
    ]),
    ('bo_cocina_pasa_platos_band', '[BO/LATAM] Ventana Cocina Corrediza 2H + Banderola Proyectante', 'bolivia_latam', 'window_transom', 1500, 1350, [
        (1, 1, 100.0, 32.0, 'proyectante'),
        (2, 1, 100.0, 68.0, 'corrediza_2h'),
    ]),
    ('bo_sotano_vasistas_doble', '[BO/LATAM] Ventana Alta / Sótano Doble Vasistas + Fijo Central', 'bolivia_latam', 'custom_matrix', 2100, 800, [
        (1, 1, 33.33, 100.0, 'vasistas'), (1, 2, 33.33, 100.0, 'fijo_x'), (1, 3, 33.34, 100.0, 'vasistas'),
    ]),
    ('bo_escalera_vertical_3filas', '[BO/LATAM] Ventanal Vertical Escalera 3 Niveles (Fijos + Proyectante)', 'bolivia_latam', 'custom_matrix', 1200, 3200, [
        (1, 1, 100.0, 30.0, 'proyectante'),
        (2, 1, 100.0, 40.0, 'fijo_limpio'),
        (3, 1, 100.0, 30.0, 'fijo_x'),
    ]),
    ('bo_local_comercial_puerta_vitrina', '[BO/LATAM] Frente Local Comercial Puerta Batiente + 2 Vitrinas + Banderola', 'bolivia_latam', 'entrance_door_sidelights', 3600, 2700, [
        (1, 1, 28.0, 24.0, 'fijo_limpio'), (1, 2, 36.0, 24.0, 'fijo_limpio'), (1, 3, 36.0, 24.0, 'fijo_limpio'),
        (2, 1, 28.0, 76.0, 'puerta_1h'), (2, 2, 36.0, 76.0, 'fijo_limpio'), (2, 3, 36.0, 76.0, 'fijo_limpio'),
    ]),
    ('bo_duplex_antepecho_3cuerpos', '[BO/LATAM] Ventana Dúplex 3 Cuerpos + Antepecho 3 Paños Laminados', 'bolivia_latam', 'window_sill_kickplate', 2700, 2300, [
        (1, 1, 30.0, 65.0, 'fijo_limpio'), (1, 2, 40.0, 65.0, 'corrediza_2h'), (1, 3, 30.0, 65.0, 'fijo_limpio'),
        (2, 1, 30.0, 35.0, 'fijo_x'), (2, 2, 40.0, 35.0, 'fijo_x'), (2, 3, 30.0, 35.0, 'fijo_x'),
    ]),

    # =========================================================================
    # 2. EUROPE EN STANDARD (14 Templates: Tilt & Turn, Lift & Slide, Bi-Fold, Pivot)
    # =========================================================================
    ('eu_oscilo_fijo_2cuerpos', '[EUROPA EN] Ventana 2 Cuerpos Fijo Panorámico + Oscilobatiente Der.', 'europe_en', 'european_tilt_turn_combo', 1800, 1450, [
        (1, 1, 55.0, 100.0, 'fijo_limpio'), (1, 2, 45.0, 100.0, 'oscilobatiente_der'),
    ]),
    ('eu_oscilo_3cuerpos_sim', '[EUROPA EN] Ventana 3 Cuerpos Oscilobatientes Laterales + Fijo Central', 'europe_en', 'european_tilt_turn_combo', 2600, 1500, [
        (1, 1, 28.0, 100.0, 'oscilobatiente_1h'), (1, 2, 44.0, 100.0, 'fijo_limpio'), (1, 3, 28.0, 100.0, 'oscilobatiente_der'),
    ]),
    ('eu_elevable_fijo_terraza', '[EUROPA EN] Corrediza Elevable (Lift & Slide) + Paño Fijo Panorámico', 'europe_en', 'sliding_patio_sidelights', 3800, 2400, [
        (1, 1, 60.0, 100.0, 'elevable_2h'), (1, 2, 40.0, 100.0, 'fijo_limpio'),
    ]),
    ('eu_osciloparalela_balcon', '[EUROPA EN] Puerta Balcón Osciloparalela + Montante Fijo Superior', 'europe_en', 'window_transom', 2200, 2500, [
        (1, 1, 100.0, 20.0, 'fijo_limpio'),
        (2, 1, 100.0, 80.0, 'osciloparalela'),
    ]),
    ('eu_plegable_4h_terraza', '[EUROPA EN] Cerramiento Plegable / Libro 4 Hojas Terraza', 'europe_en', 'sliding_patio_sidelights', 3600, 2300, [
        (1, 1, 100.0, 100.0, 'plegable_4h'),
    ]),
    ('eu_oscilo_doble_antepecho', '[EUROPA EN] Ventana Oscilobatiente Doble Hoja + Antepecho Fijo', 'europe_en', 'window_sill_kickplate', 1600, 2100, [
        (1, 1, 100.0, 68.0, 'oscilobatiente_2h'),
        (2, 1, 100.0, 32.0, 'fijo_limpio'),
    ]),
    ('eu_pivotante_fijos_lat', '[EUROPA EN] Ventana Arquitectónica Pivotante Central + Fijos Laterales', 'europe_en', 'european_tilt_turn_combo', 2800, 1800, [
        (1, 1, 25.0, 100.0, 'fijo_limpio'), (1, 2, 50.0, 100.0, 'pivotante'), (1, 3, 25.0, 100.0, 'fijo_limpio'),
    ]),
    ('eu_plegable_3h_fijo', '[EUROPA EN] Plegable 3 Hojas + Paño Fijo Lateral de Paso', 'europe_en', 'sliding_patio_sidelights', 3400, 2300, [
        (1, 1, 75.0, 100.0, 'plegable_3h'), (1, 2, 25.0, 100.0, 'fijo_limpio'),
    ]),
    ('eu_elevable_4h_simetrica', '[EUROPA EN] Gran Ventanal Elevable (2 Fijos Laterales + 2 Elevables Centrales)', 'europe_en', 'sliding_patio_sidelights', 4800, 2500, [
        (1, 1, 22.0, 100.0, 'fijo_limpio'), (1, 2, 56.0, 100.0, 'elevable_2h'), (1, 3, 22.0, 100.0, 'fijo_limpio'),
    ]),
    ('eu_oscilo_1h_montante_sup', '[EUROPA EN] Ventana Oscilobatiente 1 Hoja + Montante Fijo Superior', 'europe_en', 'window_transom', 1100, 2000, [
        (1, 1, 100.0, 25.0, 'fijo_limpio'),
        (2, 1, 100.0, 75.0, 'oscilobatiente_der'),
    ]),
    ('eu_oscilo_2h_fijos_lat', '[EUROPA EN] Ventana 3 Cuerpos Oscilobatiente Doble Central + 2 Fijos', 'europe_en', 'european_tilt_turn_combo', 3000, 1600, [
        (1, 1, 25.0, 100.0, 'fijo_limpio'), (1, 2, 50.0, 100.0, 'oscilobatiente_2h'), (1, 3, 25.0, 100.0, 'fijo_limpio'),
    ]),
    ('eu_balconera_oscilo_fijo_lat', '[EUROPA EN] Puerta Balconera Oscilobatiente + Paño Fijo Lateral', 'europe_en', 'entrance_door_sidelights', 1900, 2300, [
        (1, 1, 48.0, 100.0, 'oscilobatiente_1h'), (1, 2, 52.0, 100.0, 'fijo_limpio'),
    ]),
    ('eu_rpt_4cuerpos_alternados', '[EUROPA EN] Ventanal RPT 4 Cuerpos (Fijo + Oscilo + Oscilo + Fijo)', 'europe_en', 'european_tilt_turn_combo', 3400, 1550, [
        (1, 1, 25.0, 100.0, 'fijo_limpio'), (1, 2, 25.0, 100.0, 'oscilobatiente_1h'), (1, 3, 25.0, 100.0, 'oscilobatiente_der'), (1, 4, 25.0, 100.0, 'fijo_limpio'),
    ]),
    ('eu_fijo_vasistas_superior', '[EUROPA EN] Paño Fijo Panorámico + Vasistas Motorizado Superior', 'europe_en', 'window_transom', 2000, 2200, [
        (1, 1, 100.0, 24.0, 'vasistas'),
        (2, 1, 100.0, 76.0, 'fijo_limpio'),
    ]),

    # =========================================================================
    # 3. NORTH AMERICA NFRC / AAMA (12 Templates: Single/Double Hung, Casement, Awning, Picture)
    # =========================================================================
    ('na_picture_double_hung_3', '[USA/NFRC] Picture Window Central + 2 Double Hung Laterales', 'north_america_nfrc', 'american_hung_bay', 2700, 1600, [
        (1, 1, 25.0, 100.0, 'double_hung'), (1, 2, 50.0, 100.0, 'picture_window'), (1, 3, 25.0, 100.0, 'double_hung'),
    ]),
    ('na_double_hung_transom', '[USA/NFRC] Twin Double Hung + Transom Picture Superior', 'north_america_nfrc', 'window_transom', 1800, 2100, [
        (1, 1, 100.0, 24.0, 'picture_window'),
        (2, 1, 50.0, 76.0, 'double_hung'), (2, 2, 50.0, 76.0, 'double_hung'),
    ]),
    ('na_casement_awning_combo', '[USA/NFRC] Casement con Manivela + Picture + Awning Inferior', 'north_america_nfrc', 'window_sill_kickplate', 2400, 1800, [
        (1, 1, 30.0, 72.0, 'casement_crank'), (1, 2, 70.0, 72.0, 'picture_window'),
        (2, 1, 30.0, 28.0, 'fijo_limpio'), (2, 2, 70.0, 28.0, 'awning'),
    ]),
    ('na_single_hung_triple', '[USA/NFRC] Triple Single Hung Window Wall (3 Cuerpos)', 'north_america_nfrc', 'american_hung_bay', 2700, 1650, [
        (1, 1, 33.33, 100.0, 'single_hung'), (1, 2, 33.33, 100.0, 'single_hung'), (1, 3, 33.34, 100.0, 'single_hung'),
    ]),
    ('na_awning_picture_stack', '[USA/NFRC] Picture Window Superior + Awning Ventilación Inferior', 'north_america_nfrc', 'window_sill_kickplate', 1500, 1800, [
        (1, 1, 100.0, 72.0, 'picture_window'),
        (2, 1, 100.0, 28.0, 'awning'),
    ]),
    ('na_patio_casement_sidelights', '[USA/NFRC] Patio Door + Sidelights & Full Transom', 'north_america_nfrc', 'entrance_door_sidelights', 2100, 2500, [
        (1, 1, 100.0, 20.0, 'picture_window'),
        (2, 1, 25.0, 80.0, 'picture_window'), (2, 2, 50.0, 80.0, 'puerta_1h'), (2, 3, 25.0, 80.0, 'picture_window'),
    ]),
    ('na_twin_double_hung_mull', '[USA/NFRC] Twin Double Hung Mulled Unit (2 Cuerpos)', 'north_america_nfrc', 'american_hung_bay', 1800, 1650, [
        (1, 1, 50.0, 100.0, 'double_hung'), (1, 2, 50.0, 100.0, 'double_hung'),
    ]),
    ('na_casement_picture_3wide', '[USA/NFRC] 3-Wide Casement + Picture Window + Casement', 'north_america_nfrc', 'american_hung_bay', 2800, 1550, [
        (1, 1, 25.0, 100.0, 'casement_crank'), (1, 2, 50.0, 100.0, 'picture_window'), (1, 3, 25.0, 100.0, 'casement_crank'),
    ]),
    ('na_triple_transom_3dh', '[USA/NFRC] Triple Double Hung + 3 Individual Transoms', 'north_america_nfrc', 'window_transom', 2700, 2150, [
        (1, 1, 33.33, 22.0, 'picture_window'), (1, 2, 33.33, 22.0, 'picture_window'), (1, 3, 33.34, 22.0, 'picture_window'),
        (2, 1, 33.33, 78.0, 'double_hung'), (2, 2, 33.33, 78.0, 'double_hung'), (2, 3, 33.34, 78.0, 'double_hung'),
    ]),
    ('na_bow_window_4cuerpos', '[USA/NFRC] Bow / Bay Window 4 Cuerpos (Casements + 2 Pictures)', 'north_america_nfrc', 'american_hung_bay', 3200, 1600, [
        (1, 1, 22.0, 100.0, 'casement_crank'), (1, 2, 28.0, 100.0, 'picture_window'), (1, 3, 28.0, 100.0, 'picture_window'), (1, 4, 22.0, 100.0, 'casement_crank'),
    ]),
    ('na_awning_top_picture_bot', '[USA/NFRC] Awning Superior + Picture Window Panorámico', 'north_america_nfrc', 'window_transom', 1600, 1900, [
        (1, 1, 100.0, 28.0, 'awning'),
        (2, 1, 100.0, 72.0, 'picture_window'),
    ]),
    ('na_sliding_patio_transom_3', '[USA/NFRC] Sliding Patio Door + 3-Lite Transom Header', 'north_america_nfrc', 'window_transom', 2400, 2550, [
        (1, 1, 33.33, 18.0, 'picture_window'), (1, 2, 33.33, 18.0, 'picture_window'), (1, 3, 33.34, 18.0, 'picture_window'),
        (2, 1, 100.0, 82.0, 'corrediza_2h'),
    ]),

    # =========================================================================
    # 4. GLOBAL CURTAIN WALLS & FACADES (12 Templates: Stick, Unitized, Ribbon, Spandrel, Louvers)
    # =========================================================================
    ('gl_curtain_wall_3x3_proj', '[FACHADA] Muro Cortina Stick 3×3 con Módulos Proyectantes', 'global_facade', 'curtain_wall_grid', 3600, 3300, [
        (1, 1, 33.33, 33.33, 'fijo_limpio'), (1, 2, 33.33, 33.33, 'fijo_limpio'), (1, 3, 33.34, 33.33, 'fijo_limpio'),
        (2, 1, 33.33, 33.33, 'curtain_wall_proj'), (2, 2, 33.33, 33.33, 'fijo_limpio'), (2, 3, 33.34, 33.33, 'curtain_wall_proj'),
        (3, 1, 33.33, 33.34, 'fijo_limpio'), (3, 2, 33.33, 33.34, 'fijo_limpio'), (3, 3, 33.34, 33.34, 'fijo_limpio'),
    ]),
    ('gl_curtain_wall_4x2_spandrel', '[FACHADA] Muro Cortina 4×2 con Antepecho Spandrel Ciego', 'global_facade', 'curtain_wall_grid', 4800, 2800, [
        (1, 1, 25.0, 68.0, 'fijo_limpio'), (1, 2, 25.0, 68.0, 'curtain_wall_proj'), (1, 3, 25.0, 68.0, 'curtain_wall_proj'), (1, 4, 25.0, 68.0, 'fijo_limpio'),
        (2, 1, 25.0, 32.0, 'panel_ciego'), (2, 2, 25.0, 32.0, 'panel_ciego'), (2, 3, 25.0, 32.0, 'panel_ciego'), (2, 4, 25.0, 32.0, 'panel_ciego'),
    ]),
    ('gl_facade_louver_vent_3x2', '[FACHADA] Cerramiento Técnico con Louvers Superiores + Fijos', 'global_facade', 'curtain_wall_grid', 3300, 2400, [
        (1, 1, 33.33, 30.0, 'louvre_ajustable'), (1, 2, 33.33, 30.0, 'louvre_ajustable'), (1, 3, 33.34, 30.0, 'louvre_ajustable'),
        (2, 1, 33.33, 70.0, 'fijo_limpio'), (2, 2, 33.33, 70.0, 'fijo_limpio'), (2, 3, 33.34, 70.0, 'fijo_limpio'),
    ]),
    ('gl_storefront_commercial_4x2', '[FACHADA] Vitrina Comercial / Showroom 4 Columnas + Banderola', 'global_facade', 'entrance_door_sidelights', 4400, 3000, [
        (1, 1, 25.0, 25.0, 'fijo_limpio'), (1, 2, 25.0, 25.0, 'fijo_limpio'), (1, 3, 25.0, 25.0, 'fijo_limpio'), (1, 4, 25.0, 25.0, 'fijo_limpio'),
        (2, 1, 25.0, 75.0, 'fijo_limpio'), (2, 2, 25.0, 75.0, 'puerta_1h'), (2, 3, 25.0, 75.0, 'fijo_limpio'), (2, 4, 25.0, 75.0, 'fijo_limpio'),
    ]),
    ('gl_ribbon_window_4x1', '[FACHADA] Ventana Corrida Horizontal (Ribbon Window) 4 Módulos', 'global_facade', 'curtain_wall_grid', 4800, 1400, [
        (1, 1, 25.0, 100.0, 'fijo_limpio'), (1, 2, 25.0, 100.0, 'curtain_wall_proj'), (1, 3, 25.0, 100.0, 'fijo_limpio'), (1, 4, 25.0, 100.0, 'curtain_wall_proj'),
    ]),
    ('gl_tower_unitized_2x3', '[FACHADA] Módulo Unitized Torre Altura Completa 2×3', 'global_facade', 'curtain_wall_grid', 2400, 3600, [
        (1, 1, 50.0, 25.0, 'fijo_limpio'), (1, 2, 50.0, 25.0, 'fijo_limpio'),
        (2, 1, 50.0, 50.0, 'fijo_limpio'), (2, 2, 50.0, 50.0, 'curtain_wall_proj'),
        (3, 1, 50.0, 25.0, 'panel_ciego'), (3, 2, 50.0, 25.0, 'panel_ciego'),
    ]),
    ('gl_curtain_wall_4x3_corporativo', '[FACHADA] Muro Cortina Corporativo 4×3 (Visión + Proyectantes)', 'global_facade', 'curtain_wall_grid', 4800, 3600, [
        (1, 1, 25.0, 30.0, 'fijo_limpio'), (1, 2, 25.0, 30.0, 'fijo_limpio'), (1, 3, 25.0, 30.0, 'fijo_limpio'), (1, 4, 25.0, 30.0, 'fijo_limpio'),
        (2, 1, 25.0, 45.0, 'curtain_wall_proj'), (2, 2, 25.0, 45.0, 'fijo_limpio'), (2, 3, 25.0, 45.0, 'fijo_limpio'), (2, 4, 25.0, 45.0, 'curtain_wall_proj'),
        (3, 1, 25.0, 25.0, 'panel_ciego'), (3, 2, 25.0, 25.0, 'panel_ciego'), (3, 3, 25.0, 25.0, 'panel_ciego'), (3, 4, 25.0, 25.0, 'panel_ciego'),
    ]),
    ('gl_ribbon_window_5x1', '[FACHADA] Ventana Corrida Horizontal 5 Módulos', 'global_facade', 'curtain_wall_grid', 6000, 1500, [
        (1, 1, 20.0, 100.0, 'fijo_limpio'), (1, 2, 20.0, 100.0, 'curtain_wall_proj'), (1, 3, 20.0, 100.0, 'fijo_limpio'), (1, 4, 20.0, 100.0, 'curtain_wall_proj'), (1, 5, 20.0, 100.0, 'fijo_limpio'),
    ]),
    ('gl_curtain_wall_5x3_sky', '[FACHADA] Muro Cortina Gran Escala 5×3', 'global_facade', 'curtain_wall_grid', 6000, 3900, [
        (1, 1, 20.0, 33.33, 'fijo_limpio'), (1, 2, 20.0, 33.33, 'fijo_limpio'), (1, 3, 20.0, 33.33, 'fijo_limpio'), (1, 4, 20.0, 33.33, 'fijo_limpio'), (1, 5, 20.0, 33.33, 'fijo_limpio'),
        (2, 1, 20.0, 33.33, 'fijo_limpio'), (2, 2, 20.0, 33.33, 'curtain_wall_proj'), (2, 3, 20.0, 33.33, 'fijo_limpio'), (2, 4, 20.0, 33.33, 'curtain_wall_proj'), (2, 5, 20.0, 33.33, 'fijo_limpio'),
        (3, 1, 20.0, 33.34, 'fijo_limpio'), (3, 2, 20.0, 33.34, 'fijo_limpio'), (3, 3, 20.0, 33.34, 'fijo_limpio'), (3, 4, 20.0, 33.34, 'fijo_limpio'), (3, 5, 20.0, 33.34, 'fijo_limpio'),
    ]),
    ('gl_lobby_doble_altura_3x3', '[FACHADA] Lobby Doble Altura 3×3 con Puerta Doble Central', 'global_facade', 'entrance_door_sidelights', 4200, 4500, [
        (1, 1, 25.0, 30.0, 'fijo_limpio'), (1, 2, 50.0, 30.0, 'fijo_limpio'), (1, 3, 25.0, 30.0, 'fijo_limpio'),
        (2, 1, 25.0, 20.0, 'fijo_limpio'), (2, 2, 50.0, 20.0, 'fijo_limpio'), (2, 3, 25.0, 20.0, 'fijo_limpio'),
        (3, 1, 25.0, 50.0, 'fijo_limpio'), (3, 2, 50.0, 50.0, 'batiente_2h'), (3, 3, 25.0, 50.0, 'fijo_limpio'),
    ]),
    ('gl_sala_maquinas_louver_full', '[FACHADA] Fachada Técnica Ventilada 100% Louvers 3×2', 'global_facade', 'curtain_wall_grid', 3600, 2400, [
        (1, 1, 33.33, 50.0, 'louvre_ajustable'), (1, 2, 33.33, 50.0, 'louvre_ajustable'), (1, 3, 33.34, 50.0, 'louvre_ajustable'),
        (2, 1, 33.33, 50.0, 'louvre_ajustable'), (2, 2, 33.33, 50.0, 'louvre_ajustable'), (2, 3, 33.34, 50.0, 'louvre_ajustable'),
    ]),
    ('gl_atrio_3x2_proyectante_centro', '[FACHADA] Módulo Atrio 3×2 con Proyectantes Centrales', 'global_facade', 'curtain_wall_grid', 3600, 2600, [
        (1, 1, 30.0, 35.0, 'fijo_limpio'), (1, 2, 40.0, 35.0, 'curtain_wall_proj'), (1, 3, 30.0, 35.0, 'fijo_limpio'),
        (2, 1, 30.0, 65.0, 'fijo_limpio'), (2, 2, 40.0, 65.0, 'fijo_limpio'), (2, 3, 30.0, 65.0, 'fijo_limpio'),
    ]),
]


class InnovaCompoundCatalogSeedWizard(models.TransientModel):
    _name = 'innova.compound.catalog.seed.wizard'
    _description = 'Generador en Lote de Catálogo Multi-Mercado de Plantillas Compuestas'

    market_region = fields.Selection([
        ('all', 'Todos los Mercados (60 Plantillas Estándar Globales)'),
        ('bolivia_latam', 'Bolivia y Sudamérica (22 Plantillas L20/L25/L30/Suprema/Módena/PVC)'),
        ('europe_en', 'Europa Norma EN (14 Plantillas Oscilobatientes / Elevables / Plegables)'),
        ('north_america_nfrc', 'Norteamérica Norma NFRC / AAMA (12 Plantillas Hung / Casement / Picture)'),
        ('global_facade', 'Fachadas y Muro Cortina (12 Plantillas Stick / Unitized / Ribbon / Louvers)'),
    ], string='Mercado a Generar', default='all', required=True)

    default_glass_product_id = fields.Many2one('product.product', string='Vidrio por Defecto para las Plantillas')
    overwrite_existing = fields.Boolean(
        string='Actualizar Plantillas Existentes con el Mismo Código',
        default=False,
    )

    def action_seed_market_templates(self):
        self.ensure_one()
        self.env['innova.scheme.cell.type'].sudo()._ensure_multimarket_cell_types()
        CellType = self.env['innova.scheme.cell.type'].sudo()
        Template = self.env['innova.compound.template'].sudo()

        ct_cache = {ct.code: ct for ct in CellType.search([])}
        fallback_ct = ct_cache.get('fijo_x') or next(iter(ct_cache.values()), False)

        created_or_updated_ids = []
        for idx, (code, name, region, fam, w_mm, h_mm, cells) in enumerate(MULTIMARKET_TEMPLATES_CATALOG, start=1):
            if self.market_region != 'all' and region != self.market_region:
                continue
            existing = Template.search([('code', '=', code)], limit=1)
            if existing and not self.overwrite_existing:
                created_or_updated_ids.append(existing.id)
                continue

            line_cmds = [(5, 0, 0)] if existing else []
            for seq_i, (r_idx, c_idx, w_rat, h_rat, c_code) in enumerate(cells, start=1):
                ct = ct_cache.get(c_code) or fallback_ct
                is_blind = bool(ct and ct.is_blind_panel)
                line_cmds.append((0, 0, {
                    'sequence': seq_i * 10,
                    'row_index': r_idx,
                    'col_index': c_idx,
                    'width_ratio': w_rat,
                    'height_ratio': h_rat,
                    'cell_type_id': ct.id if ct else False,
                    'sub_leaf_count': ct.default_sub_leaves if ct else 1,
                    'show_x_symbol': ct.default_show_x if ct else True,
                    'glass_product_id': self.default_glass_product_id.id if (self.default_glass_product_id and not is_blind) else False,
                }))

            vals = {
                'sequence': 100 + idx,
                'name': name,
                'code': code,
                'market_region': region,
                'architectural_family': fam,
                'is_auto_generated': True,
                'default_width_mm': float(w_mm),
                'default_height_mm': float(h_mm),
                'default_glass_product_id': self.default_glass_product_id.id if self.default_glass_product_id else False,
                'line_ids': line_cmds,
            }
            if existing:
                existing.write(vals)
                created_or_updated_ids.append(existing.id)
            else:
                rec = Template.create(vals)
                created_or_updated_ids.append(rec.id)

        return {
            'type': 'ir.actions.act_window',
            'name': _('Plantillas de Cerramiento Compuesto Generadas'),
            'res_model': 'innova.compound.template',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', created_or_updated_ids)],
        }
