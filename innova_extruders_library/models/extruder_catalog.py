# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from odoo import api, fields, models, _

# Definición Maestra de Series Exclusivas del Mercado Boliviano:
# (brand_code, serie_code, serie_name, region, mat_family, frame_t, depth, overlap, bar_len, gp, pc, ee, gasket, floor_cl, central_cl, def_ix, def_iy, color_hex)
EXTRUDER_SERIES_MASTER = [
    # 1. PARSIB / SISTEMAS NACIONALES BOLIVIA (7 Series)
    ('parsib_bo', 'BO-L20', 'Línea 20 Bolivia (Residencial Liviana)', 'bolivia_latam', 'aluminio', 35.0, 50.0, 20.0, 6000.0, 10.0, 4.0, 16.0, 3.0, 8.0, 4.0, 11.5, 4.2, '#64748b'),
    ('parsib_bo', 'BO-L25', 'Línea 25 Bolivia (Residencial Estándar)', 'bolivia_latam', 'aluminio', 45.0, 65.0, 25.0, 6000.0, 12.0, 4.0, 20.0, 3.0, 8.0, 4.0, 19.0, 7.0, '#1e293b'),
    ('parsib_bo', 'BO-L30', 'Línea 30 Bolivia (Semipesada / Puertas)', 'bolivia_latam', 'aluminio', 52.0, 80.0, 28.0, 6000.0, 14.0, 4.0, 22.0, 3.5, 10.0, 4.0, 33.0, 11.8, '#0f172a'),
    ('parsib_bo', 'BO-SUP', 'Línea Suprema Bolivia (Alta Prestación)', 'bolivia_latam', 'aluminio', 55.0, 85.0, 30.0, 6000.0, 15.0, 5.0, 26.0, 3.5, 10.0, 4.0, 49.0, 15.6, '#334155'),
    ('parsib_bo', 'BO-COL', 'Línea Colonial Bolivia (Estilo Clásico / Madera)', 'bolivia_latam', 'aluminio', 48.0, 70.0, 24.0, 6000.0, 12.0, 4.0, 20.0, 3.5, 8.0, 4.0, 24.0, 8.5, '#78350f'),
    ('parsib_bo', 'BO-PV50', 'Piel de Vidrio Bolivia Stick 50 mm (Fachada)', 'global_facade', 'aluminio', 50.0, 125.0, 0.0, 6000.0, 18.0, 6.0, 36.0, 4.5, 0.0, 0.0, 215.0, 48.0, '#0f172a'),
    ('parsib_bo', 'BO-MC60', 'Muro Cortina Bolivia Estructural 60 mm', 'global_facade', 'aluminio', 60.0, 150.0, 0.0, 6000.0, 18.0, 6.0, 40.0, 4.5, 0.0, 0.0, 340.0, 68.0, '#090d16'),

    # 2. ALUMINA / ALUMINIOS BOLIVIANOS (4 Series)
    ('alumina_bo', 'BO-ALM-2000', 'Alumina Serie 2000 (Corrediza Económica BO)', 'bolivia_latam', 'aluminio', 38.0, 52.0, 20.0, 6000.0, 10.0, 4.0, 16.0, 3.0, 8.0, 4.0, 12.2, 4.5, '#94a3b8'),
    ('alumina_bo', 'BO-ALM-2500', 'Alumina Serie 2500 (Corrediza Estándar BO)', 'bolivia_latam', 'aluminio', 46.0, 66.0, 25.0, 6000.0, 12.0, 4.0, 20.0, 3.0, 8.0, 4.0, 20.5, 7.4, '#475569'),
    ('alumina_bo', 'BO-ALM-3500', 'Alumina Serie 3500 (Batiente y Proyectante BO)', 'bolivia_latam', 'aluminio', 50.0, 68.0, 22.0, 6000.0, 14.0, 4.0, 24.0, 3.5, 9.0, 4.0, 29.0, 10.2, '#334155'),
    ('alumina_bo', 'BO-ALM-4200', 'Alumina Serie 4200 (Puerta Comercial Alto Tráfico)', 'bolivia_latam', 'aluminio', 56.0, 88.0, 28.0, 6000.0, 15.0, 5.0, 26.0, 3.5, 10.0, 4.0, 44.0, 14.8, '#1e293b'),

    # 3. ALUAR DISTRIBUCIÓN BOLIVIA (5 Series)
    ('aluar_bo', 'ALUAR-HER', 'Aluar Herrero Bolivia (Tradicional)', 'bolivia_latam', 'aluminio', 40.0, 55.0, 20.0, 6000.0, 10.0, 4.0, 18.0, 3.0, 8.0, 4.0, 14.2, 5.1, '#94a3b8'),
    ('aluar_bo', 'ALUAR-MOD', 'Aluar Módena Bolivia (Alta Prestación)', 'bolivia_latam', 'aluminio', 48.0, 70.0, 24.0, 6000.0, 13.0, 4.0, 24.0, 3.5, 8.0, 4.0, 28.5, 9.8, '#334155'),
    ('aluar_bo', 'ALUAR-MOD2', 'Aluar Módena 2 / RPT Bolivia (Doble Contacto)', 'bolivia_latam', 'aluminio', 52.0, 74.0, 25.0, 6000.0, 14.0, 4.0, 28.0, 3.5, 9.0, 4.0, 36.0, 12.0, '#1e293b'),
    ('aluar_bo', 'ALUAR-A30', 'Aluar A30 New Bolivia (Gran Luz / DVH)', 'bolivia_latam', 'aluminio', 62.0, 95.0, 32.0, 6000.0, 16.0, 5.0, 34.0, 4.0, 10.0, 5.0, 72.0, 22.5, '#0f172a'),
    ('aluar_bo', 'ALUAR-A40', 'Aluar A40 Bolivia (Minimalista Alta Prestación)', 'bolivia_latam', 'aluminio', 68.0, 110.0, 34.0, 6000.0, 18.0, 5.0, 42.0, 4.0, 10.0, 5.0, 118.0, 34.0, '#090d16'),

    # 4. HYDRO EXTRUSION DISTRIBUCIÓN BOLIVIA (4 Series)
    ('hydro_bo', 'HYDRO-R640', 'Hydro Rotonda 640 Bolivia (Corrediza / Batiente)', 'bolivia_latam', 'aluminio', 46.0, 64.0, 24.0, 6000.0, 12.0, 4.0, 22.0, 3.5, 8.0, 4.0, 26.8, 9.2, '#475569'),
    ('hydro_bo', 'HYDRO-R750', 'Hydro Rotonda 750 Bolivia (Gama Media-Alta)', 'bolivia_latam', 'aluminio', 54.0, 75.0, 26.0, 6000.0, 14.0, 4.5, 28.0, 3.5, 9.0, 4.0, 42.0, 13.8, '#334155'),
    ('hydro_bo', 'HYDRO-HA62', 'Hydro HA62 Bolivia (Cámara Europea / DVH)', 'bolivia_latam', 'aluminio', 62.0, 76.0, 28.0, 6000.0, 15.0, 5.0, 32.0, 4.0, 10.0, 4.5, 64.0, 19.5, '#1e293b'),
    ('hydro_bo', 'HYDRO-HA110', 'Hydro HA110 Bolivia (Corrediza Pesada Gran Luz)', 'bolivia_latam', 'aluminio', 66.0, 110.0, 34.0, 6000.0, 17.0, 5.0, 38.0, 4.0, 10.0, 5.0, 115.0, 32.5, '#0f172a'),

    # 5. TECNOPERFILES PVC BOLIVIA (4 Series)
    ('pvc_bo', 'TECNO-PRIME', 'Tecnoperfiles Prime Bolivia (Corrediza PVC)', 'bolivia_latam', 'pvc', 62.0, 74.0, 24.0, 5800.0, 15.0, 5.0, 30.0, 4.0, 8.0, 4.0, 32.0, 11.5, '#f8fafc'),
    ('pvc_bo', 'TECNO-JUMBO', 'Tecnoperfiles Jumbo Bolivia (Gran Luz PVC)', 'bolivia_latam', 'pvc', 72.0, 122.0, 32.0, 5800.0, 17.0, 5.0, 38.0, 4.0, 10.0, 5.0, 68.0, 21.0, '#f1f5f9'),
    ('pvc_bo', 'TECNO-ECOLIFE', 'Tecnoperfiles Ecolife Bolivia (Doble Contacto 60mm)', 'bolivia_latam', 'pvc', 60.0, 60.0, 22.0, 5800.0, 15.0, 5.0, 32.0, 4.0, 10.0, 4.0, 35.0, 12.5, '#ffffff'),
    ('pvc_bo', 'TECNO-ADVANCE', 'Tecnoperfiles Advance Bolivia (Oscilobatiente)', 'bolivia_latam', 'pvc', 66.0, 80.0, 25.0, 5800.0, 16.0, 5.0, 36.0, 4.0, 10.0, 4.0, 46.0, 15.5, '#f8fafc'),

    # 6. TEMPLADOS Y BARANDAS BOLIVIA (3 Series)
    ('templado_bo', 'BO-TMP-10', 'Sistema Vidrio Templado 10 mm Bolivia (Perfiles U / F)', 'bolivia_latam', 'aluminio', 20.0, 25.0, 0.0, 6000.0, 12.0, 3.0, 14.0, 2.0, 10.0, 4.0, 6.5, 2.8, '#0284c7'),
    ('templado_bo', 'BO-TMP-BOX', 'Sistema Box de Baño Corredizo Bolivia', 'bolivia_latam', 'aluminio', 28.0, 45.0, 18.0, 6000.0, 10.0, 3.0, 12.0, 2.0, 8.0, 4.0, 9.2, 3.5, '#0369a1'),
    ('templado_bo', 'BO-BAR-AL', 'Barandas Arquitectónicas Aluminio / Templado BO', 'bolivia_latam', 'aluminio', 50.0, 95.0, 0.0, 6000.0, 16.0, 4.0, 20.0, 3.0, 0.0, 0.0, 84.0, 24.0, '#1e293b'),
]

# Matrices Completas de Perfiles Extruidos en Bolivia:
# (Die Code, Brand, Serie Code, Role, Name, Weight kg/m, Perim mm, Structural, Ix cm4, Iy cm4, Wx cm3)
EXTRUDER_PROFILES_MASTER = [
    # --- PARSIB / SISTEMAS NACIONALES BOLIVIA (BO-L20, BO-L25, BO-L30, BO-SUP, BO-COL, BO-PV50, BO-MC60) ---
    ('BO-2001', 'parsib_bo', 'BO-L20', 'frame_top_bot', 'Línea 20 BO - Riel Superior / Inferior 2 Guías (2001)', 0.72, 205, False, 8.0, 2.9, 3.2),
    ('BO-2002', 'parsib_bo', 'BO-L20', 'frame_jamb', 'Línea 20 BO - Jamba Lateral Marco Corredizo (2002)', 0.66, 190, False, 7.4, 2.7, 2.9),
    ('BO-2003', 'parsib_bo', 'BO-L20', 'sash_horiz', 'Línea 20 BO - Zócalo / Cabezal Hoja Corrediza (2003)', 0.64, 185, False, 6.9, 2.5, 2.7),
    ('BO-2004', 'parsib_bo', 'BO-L20', 'sash_vert', 'Línea 20 BO - Parante Lateral Hoja Corrediza (2004)', 0.68, 192, True, 11.5, 4.2, 4.6),
    ('BO-2005', 'parsib_bo', 'BO-L20', 'meeting_stile', 'Línea 20 BO - Parante Central / Traslape (2005)', 0.75, 208, True, 13.8, 4.8, 5.1),
    ('BO-2008', 'parsib_bo', 'BO-L20', 'glazing_bead', 'Línea 20 BO - Junquillo Vidrio 4-6 mm (2008)', 0.24, 85, False, 0.7, 0.3, 0.4),

    ('BO-2501', 'parsib_bo', 'BO-L25', 'frame_top_bot', 'Línea 25 BO - Riel Superior / Inferior 2 Guías (2501)', 1.05, 270, False, 14.5, 5.4, 5.1),
    ('BO-2501-3G', 'parsib_bo', 'BO-L25', 'frame_top_bot', 'Línea 25 BO - Riel Superior / Inferior 3 Guías (2501-3G)', 1.48, 360, False, 21.0, 8.2, 7.4),
    ('BO-2502', 'parsib_bo', 'BO-L25', 'frame_jamb', 'Línea 25 BO - Jamba Lateral Marco Corredizo (2502)', 0.98, 258, False, 13.8, 5.1, 4.8),
    ('BO-2505', 'parsib_bo', 'BO-L25', 'sash_horiz', 'Línea 25 BO - Zócalo / Cabezal Hoja Corrediza (2505)', 0.92, 245, False, 12.6, 4.7, 4.4),
    ('BO-2506', 'parsib_bo', 'BO-L25', 'sash_vert', 'Línea 25 BO - Parante Lateral Hoja Corrediza (2506)', 1.02, 265, True, 19.0, 7.0, 6.4),
    ('BO-2507', 'parsib_bo', 'BO-L25', 'meeting_stile', 'Línea 25 BO - Parante Central / Traslape (2507)', 1.18, 290, True, 24.5, 8.6, 7.8),
    ('BO-2509', 'parsib_bo', 'BO-L25', 'mullion', 'Línea 25 BO - Travesaño / Montante Divisor (2509)', 1.12, 275, True, 20.5, 7.4, 6.8),
    ('BO-2512', 'parsib_bo', 'BO-L25', 'glazing_bead', 'Línea 25 BO - Junquillo Vidrio Simple / Laminado (2512)', 0.30, 98, False, 0.9, 0.4, 0.5),
    ('BO-2515', 'parsib_bo', 'BO-L25', 'coupler', 'Línea 25 BO - Riel / Guía Mosquitero (2515)', 0.48, 145, False, 2.4, 1.0, 1.2),

    ('BO-3001', 'parsib_bo', 'BO-L30', 'frame_top_bot', 'Línea 30 BO - Marco Puerta / Mampara Pesada (3001)', 1.45, 340, False, 24.0, 8.9, 7.8),
    ('BO-3002', 'parsib_bo', 'BO-L30', 'frame_jamb', 'Línea 30 BO - Jamba Marco Puerta Batiente (3002)', 1.38, 325, False, 22.5, 8.3, 7.3),
    ('BO-3004', 'parsib_bo', 'BO-L30', 'sash_horiz', 'Línea 30 BO - Zócalo Ancho Puerta 100 mm (3004)', 1.75, 395, True, 38.0, 13.0, 11.2),
    ('BO-3005', 'parsib_bo', 'BO-L30', 'sash_vert', 'Línea 30 BO - Parante Puerta Batiente / Corrediza (3005)', 1.62, 365, True, 35.0, 12.4, 10.5),
    ('BO-3008', 'parsib_bo', 'BO-L30', 'meeting_stile', 'Línea 30 BO - Encuentro Central Doble Hoja (3008)', 1.80, 390, True, 42.0, 14.2, 12.0),
    ('BO-3012', 'parsib_bo', 'BO-L30', 'glazing_bead', 'Línea 30 BO - Junquillo Clip 6-10 mm (3012)', 0.35, 112, False, 1.1, 0.5, 0.6),

    ('BO-SUP01', 'parsib_bo', 'BO-SUP', 'frame_top_bot', 'Línea Suprema BO - Marco Perimetral Alta Prestación (SUP01)', 1.72, 390, False, 34.0, 12.0, 10.2),
    ('BO-SUP02', 'parsib_bo', 'BO-SUP', 'frame_jamb', 'Línea Suprema BO - Jamba Lateral Reforzada (SUP02)', 1.64, 375, False, 32.0, 11.4, 9.6),
    ('BO-SUP05', 'parsib_bo', 'BO-SUP', 'sash_horiz', 'Línea Suprema BO - Zócalo / Cabezal Hoja DVH (SUP05)', 1.56, 360, False, 29.5, 10.5, 8.9),
    ('BO-SUP06', 'parsib_bo', 'BO-SUP', 'sash_vert', 'Línea Suprema BO - Parante Lateral Hoja DVH (SUP06)', 1.68, 380, True, 39.0, 13.5, 11.4),
    ('BO-SUP08', 'parsib_bo', 'BO-SUP', 'meeting_stile', 'Línea Suprema BO - Parante Central Reforzado (SUP08)', 2.15, 435, True, 56.0, 17.5, 14.8),
    ('BO-SUP15', 'parsib_bo', 'BO-SUP', 'glazing_bead', 'Línea Suprema BO - Junquillo DVH 20-24 mm (SUP15)', 0.42, 125, False, 1.5, 0.6, 0.8),

    ('BO-COL01', 'parsib_bo', 'BO-COL', 'frame_top_bot', 'Línea Colonial BO - Marco Perimetral Moldurado (COL01)', 1.24, 310, False, 19.5, 7.2, 6.4),
    ('BO-COL05', 'parsib_bo', 'BO-COL', 'sash_vert', 'Línea Colonial BO - Parante Hoja Moldurado (COL05)', 1.28, 315, True, 24.0, 8.5, 7.6),
    ('BO-COL09', 'parsib_bo', 'BO-COL', 'mullion', 'Línea Colonial BO - Palillo / Divisor Colonial (COL09)', 0.65, 180, False, 5.2, 2.1, 2.3),

    ('BO-PV50-80', 'parsib_bo', 'BO-PV50', 'mullion', 'Piel de Vidrio BO Stick 50 - Columna 80 mm (Ix=95 cm⁴)', 2.25, 410, True, 95.0, 26.0, 23.8),
    ('BO-PV50-100', 'parsib_bo', 'BO-PV50', 'mullion', 'Piel de Vidrio BO Stick 50 - Columna 100 mm (Ix=158 cm⁴)', 2.68, 450, True, 158.0, 34.0, 31.6),
    ('BO-PV50-125', 'parsib_bo', 'BO-PV50', 'mullion', 'Piel de Vidrio BO Stick 50 - Columna 125 mm (Ix=265 cm⁴)', 3.15, 500, True, 265.0, 44.0, 42.4),
    ('BO-PV50-150', 'parsib_bo', 'BO-PV50', 'mullion', 'Piel de Vidrio BO Stick 50 - Columna 150 mm (Ix=440 cm⁴)', 3.72, 550, True, 440.0, 56.0, 58.6),
    ('BO-PV50-TR', 'parsib_bo', 'BO-PV50', 'transom', 'Piel de Vidrio BO Stick 50 - Travesaño Horizontal 80 mm', 1.95, 380, True, 78.0, 22.0, 19.5),
    ('BO-PV50-HJ', 'parsib_bo', 'BO-PV50', 'sash_vert', 'Piel de Vidrio BO - Bastidor Proyectante Oculto', 1.48, 320, False, 24.0, 8.5, 7.5),
    ('BO-MC60-150', 'parsib_bo', 'BO-MC60', 'mullion', 'Muro Cortina BO 60 - Columna Estructural 150 mm (Ix=485 cm⁴)', 4.10, 580, True, 485.0, 68.0, 64.6),
    ('BO-MC60-TR', 'parsib_bo', 'BO-MC60', 'transom', 'Muro Cortina BO 60 - Travesaño Modular 100 mm', 2.45, 420, True, 128.0, 32.0, 25.6),

    # --- ALUMINA / ALUMINIOS BOLIVIANOS (BO-ALM-2000, BO-ALM-2500, BO-ALM-3500, BO-ALM-4200) ---
    ('ALM-2001', 'alumina_bo', 'BO-ALM-2000', 'frame_top_bot', 'Alumina 2000 BO - Marco Corredizo Liviano (ALM-2001)', 0.76, 212, False, 8.6, 3.1, 3.4),
    ('ALM-2004', 'alumina_bo', 'BO-ALM-2000', 'sash_vert', 'Alumina 2000 BO - Parante Hoja Corrediza (ALM-2004)', 0.72, 200, True, 12.2, 4.5, 4.8),
    ('ALM-2501', 'alumina_bo', 'BO-ALM-2500', 'frame_top_bot', 'Alumina 2500 BO - Marco Corredizo 2 Guías (ALM-2501)', 1.10, 280, False, 15.2, 5.6, 5.3),
    ('ALM-2506', 'alumina_bo', 'BO-ALM-2500', 'sash_vert', 'Alumina 2500 BO - Parante Lateral Hoja (ALM-2506)', 1.06, 272, True, 20.5, 7.4, 6.7),
    ('ALM-2507', 'alumina_bo', 'BO-ALM-2500', 'meeting_stile', 'Alumina 2500 BO - Encuentro Central Reforzado (ALM-2507)', 1.24, 302, True, 26.0, 9.0, 8.2),
    ('ALM-3501', 'alumina_bo', 'BO-ALM-3500', 'frame_top_bot', 'Alumina 3500 BO - Marco Batiente / Proyectante (ALM-3501)', 1.22, 305, False, 21.0, 7.8, 6.9),
    ('ALM-3505', 'alumina_bo', 'BO-ALM-3500', 'sash_vert', 'Alumina 3500 BO - Hoja Batiente / Oscilobatiente (ALM-3505)', 1.32, 320, True, 29.0, 10.2, 8.9),
    ('ALM-4201', 'alumina_bo', 'BO-ALM-4200', 'frame_top_bot', 'Alumina 4200 BO - Marco Puerta Comercial Pesada (ALM-4201)', 1.65, 380, False, 34.0, 12.0, 10.2),
    ('ALM-4205', 'alumina_bo', 'BO-ALM-4200', 'sash_vert', 'Alumina 4200 BO - Parante Puerta Alto Tráfico (ALM-4205)', 1.85, 410, True, 44.0, 14.8, 12.6),

    # --- ALUAR DISTRIBUCIÓN BOLIVIA ---
    ('H-01', 'aluar_bo', 'ALUAR-HER', 'frame_top_bot', 'Aluar Herrero BO - Marco Superior / Inferior 2 Guías (H-01)', 0.78, 215, False, 8.4, 3.1, 3.4),
    ('H-02', 'aluar_bo', 'ALUAR-HER', 'frame_jamb', 'Aluar Herrero BO - Jamba Lateral Marco Corredizo (H-02)', 0.74, 205, False, 8.1, 3.0, 3.2),
    ('H-05', 'aluar_bo', 'ALUAR-HER', 'sash_horiz', 'Aluar Herrero BO - Zócalo / Cabezal Hoja Corrediza (H-05)', 0.68, 190, False, 7.2, 2.8, 2.9),
    ('H-06', 'aluar_bo', 'ALUAR-HER', 'sash_vert', 'Aluar Herrero BO - Parante Lateral Hoja Corrediza (H-06)', 0.72, 198, True, 11.8, 4.1, 4.5),
    ('H-07', 'aluar_bo', 'ALUAR-HER', 'meeting_stile', 'Aluar Herrero BO - Parante Central / Enganche (H-07)', 0.85, 224, True, 14.2, 5.1, 5.2),

    ('6201', 'aluar_bo', 'ALUAR-MOD', 'frame_top_bot', 'Aluar Módena BO - Marco Superior / Inferior 2 Guías (6201)', 1.18, 295, False, 16.5, 6.4, 5.8),
    ('6203', 'aluar_bo', 'ALUAR-MOD', 'frame_jamb', 'Aluar Módena BO - Jamba Lateral Marco Corredizo (6203)', 1.12, 280, False, 15.8, 6.1, 5.5),
    ('6208', 'aluar_bo', 'ALUAR-MOD', 'sash_horiz', 'Aluar Módena BO - Zócalo / Cabezal Hoja Corrediza (6208)', 1.05, 265, False, 14.2, 5.4, 4.9),
    ('6214', 'aluar_bo', 'ALUAR-MOD', 'sash_vert', 'Aluar Módena BO - Parante Lateral Hoja Corrediza (6214)', 1.14, 285, True, 21.4, 7.8, 6.9),
    ('6226', 'aluar_bo', 'ALUAR-MOD', 'meeting_stile', 'Aluar Módena BO - Parante Central Reforzado (6226)', 1.48, 330, True, 34.5, 11.2, 10.4),
    ('6242', 'aluar_bo', 'ALUAR-MOD', 'mullion', 'Aluar Módena BO - Travesaño / Montante Divisor T (6242)', 1.36, 315, True, 28.5, 9.8, 8.6),
    ('6250', 'aluar_bo', 'ALUAR-MOD', 'glazing_bead', 'Aluar Módena BO - Junquillo Recto DVH / Vidrio Simple (6250)', 0.34, 110, False, 1.1, 0.5, 0.6),

    ('6401', 'aluar_bo', 'ALUAR-MOD2', 'frame_top_bot', 'Aluar Módena 2 BO - Marco Perimetral 45° Doble Contacto (6401)', 1.34, 320, False, 22.0, 8.1, 7.2),
    ('6410', 'aluar_bo', 'ALUAR-MOD2', 'sash_vert', 'Aluar Módena 2 BO - Hoja Batiente / Oscilobatiente (6410)', 1.42, 335, True, 29.5, 10.4, 9.1),

    ('6701', 'aluar_bo', 'ALUAR-A30', 'frame_top_bot', 'Aluar A30 New BO - Marco Corredizo 2 Guías Gran Luz (6701)', 1.85, 410, False, 38.0, 13.5, 11.2),
    ('6705', 'aluar_bo', 'ALUAR-A30', 'sash_horiz', 'Aluar A30 New BO - Zócalo / Cabezal Hoja Corrediza (6705)', 1.62, 370, False, 31.5, 11.0, 9.4),
    ('6712', 'aluar_bo', 'ALUAR-A30', 'sash_vert', 'Aluar A30 New BO - Parante Lateral Hoja Corrediza (6712)', 1.78, 395, True, 48.0, 16.2, 13.6),
    ('6720', 'aluar_bo', 'ALUAR-A30', 'meeting_stile', 'Aluar A30 New BO - Parante Central Alta Inercia (6720)', 2.45, 460, True, 92.0, 26.5, 22.4),
    ('6750', 'aluar_bo', 'ALUAR-A30', 'glazing_bead', 'Aluar A30 New BO - Junquillo Clip DVH hasta 34mm (6750)', 0.45, 135, False, 1.8, 0.8, 0.9),

    ('7401', 'aluar_bo', 'ALUAR-A40', 'frame_top_bot', 'Aluar A40 BO - Marco Corredizo Minimalista (7401)', 2.25, 470, False, 54.0, 18.5, 15.0),
    ('7408', 'aluar_bo', 'ALUAR-A40', 'meeting_stile', 'Aluar A40 BO - Parante Central Gran Luz (7408)', 3.10, 520, True, 148.0, 39.0, 32.5),

    # --- HYDRO DISTRIBUCIÓN BOLIVIA ---
    ('R640-01', 'hydro_bo', 'HYDRO-R640', 'frame_top_bot', 'Hydro Rotonda 640 BO - Marco 2 Guías (R640-01)', 1.12, 285, False, 15.4, 5.9, 5.4),
    ('R640-12', 'hydro_bo', 'HYDRO-R640', 'sash_vert', 'Hydro Rotonda 640 BO - Parante Lateral Hoja (R640-12)', 1.09, 278, True, 20.5, 7.4, 6.6),
    ('R640-15', 'hydro_bo', 'HYDRO-R640', 'meeting_stile', 'Hydro Rotonda 640 BO - Parante Central Reforzado (R640-15)', 1.42, 322, True, 32.8, 10.6, 9.8),
    ('R750-01', 'hydro_bo', 'HYDRO-R750', 'frame_top_bot', 'Hydro Rotonda 750 BO - Marco Perimetral 75mm (R750-01)', 1.45, 340, False, 26.0, 9.5, 8.1),
    ('HA62-101', 'hydro_bo', 'HYDRO-HA62', 'frame_top_bot', 'Hydro HA62 BO - Marco Cámara Europea DVH (HA62-101)', 1.58, 365, False, 34.0, 12.2, 10.4),
    ('HA62-104', 'hydro_bo', 'HYDRO-HA62', 'sash_vert', 'Hydro HA62 BO - Hoja Oscilobatiente DVH (HA62-104)', 1.74, 390, True, 44.5, 15.0, 12.8),
    ('HA110-201', 'hydro_bo', 'HYDRO-HA110', 'frame_top_bot', 'Hydro HA110 BO - Marco Corredizo Pesado 110mm (HA110-201)', 2.15, 455, False, 52.0, 17.8, 14.5),

    # --- TECNOPERFILES PVC BOLIVIA ---
    ('TP-PRM-01', 'pvc_bo', 'TECNO-PRIME', 'frame_top_bot', 'Tecnoperfiles Prime BO - Marco Corredizo PVC (TP-PRM-01)', 1.38, 310, False, 24.5, 8.8, 7.6),
    ('TP-PRM-02', 'pvc_bo', 'TECNO-PRIME', 'sash_vert', 'Tecnoperfiles Prime BO - Hoja Corrediza PVC + Acero (TP-PRM-02)', 1.46, 325, True, 32.0, 11.5, 9.5),
    ('TP-JMB-01', 'pvc_bo', 'TECNO-JUMBO', 'frame_top_bot', 'Tecnoperfiles Jumbo BO - Marco Gran Luz 122mm (TP-JMB-01)', 2.10, 440, False, 54.0, 18.0, 14.8),
    ('TP-ECO-01', 'pvc_bo', 'TECNO-ECOLIFE', 'frame_top_bot', 'Tecnoperfiles Ecolife BO - Marco Doble Contacto 60mm (TP-ECO-01)', 1.28, 295, False, 26.0, 9.4, 8.0),
    ('TP-ADV-01', 'pvc_bo', 'TECNO-ADVANCE', 'sash_vert', 'Tecnoperfiles Advance BO - Hoja Oscilobatiente (TP-ADV-01)', 1.58, 345, True, 48.0, 16.0, 13.4),

    # --- TEMPLADOS Y BARANDAS BOLIVIA ---
    ('TMP-U15', 'templado_bo', 'BO-TMP-10', 'frame_top_bot', 'Templado 10mm BO - Perfil U 15x15 mm (TMP-U15)', 0.42, 95, False, 2.2, 1.1, 1.4),
    ('TMP-F20', 'templado_bo', 'BO-TMP-10', 'frame_jamb', 'Templado 10mm BO - Perfil F Remate Muro (TMP-F20)', 0.56, 125, False, 3.8, 1.6, 2.1),
    ('BOX-CAB', 'templado_bo', 'BO-TMP-BOX', 'frame_top_bot', 'Box Baño BO - Cabezal / Riel Superior Colgante (BOX-CAB)', 0.94, 210, True, 14.5, 4.8, 5.2),
    ('BOX-JAM', 'templado_bo', 'BO-TMP-BOX', 'frame_jamb', 'Box Baño BO - Jamba Lateral U Compensación (BOX-JAM)', 0.52, 130, False, 3.4, 1.4, 1.8),
    ('BAR-ZOC', 'templado_bo', 'BO-BAR-AL', 'frame_top_bot', 'Baranda BO - Zócalo Estructural Embutido Vidrio 10-12mm (BAR-ZOC)', 2.85, 420, True, 68.0, 19.5, 18.0),
    ('BAR-PAS', 'templado_bo', 'BO-BAR-AL', 'transom', 'Baranda BO - Pasamanos Superior Ranurado (BAR-PAS)', 1.45, 290, True, 22.0, 8.4, 7.6),
]


class InnovaExtruderBrand(models.Model):
    _name = 'innova.extruder.brand'
    _description = 'Extrusora / Marca de Perfiles Bolivia (540 Innova)'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Secuencia', default=10)
    name = fields.Char(string='Extrusora / Sistema Bolivia', required=True)
    code = fields.Char(string='Código Marca', required=True, index=True)
    country_codes = fields.Char(string='Cobertura', default='BO')
    material_category = fields.Selection([
        ('aluminio', 'Aluminio Arquitectónico Bolivia'),
        ('pvc', 'PVC Multicámara Bolivia'),
        ('facade', 'Piel de Vidrio, Muro Cortina y Templados BO'),
    ], string='Especialidad', default='aluminio', required=True)
    website = fields.Char(string='Sitio Web / Referencia')
    active = fields.Boolean(default=True)

    spec_ids = fields.One2many('innova.extruder.profile.spec', 'brand_id', string='Matrices de Perfiles')
    profile_count = fields.Integer(string='Perfiles en Catálogo', compute='_compute_counts')
    installed_count = fields.Integer(string='Perfiles Instalados en Odoo', compute='_compute_counts')

    @api.depends('spec_ids', 'spec_ids.product_tmpl_id')
    def _compute_counts(self):
        for rec in self:
            rec.profile_count = len(rec.spec_ids)
            rec.installed_count = len(rec.spec_ids.filtered(lambda s: s.product_tmpl_id))

    @api.model
    def _ensure_extruders_master_data(self):
        """Carga idempotente del Catálogo Oficial Exclusivo Bolivia (6 extrusoras/sistemas, 27 series, 67 matrices)."""
        brands_seed = [
            (10, 'PARSIB / Sistemas Nacionales Bolivia (L20, L25, L30, Suprema, Colonial, PV50, MC60)', 'parsib_bo', 'BO', 'aluminio', 'https://www.540innova.com'),
            (20, 'ALUMINA / Aluminios Bolivianos (Series 2000, 2500, 3500, 4200)', 'alumina_bo', 'BO', 'aluminio', 'https://www.540innova.com'),
            (30, 'ALUAR Distribución Bolivia (Herrero, Módena, Módena 2, A30 New, A40)', 'aluar_bo', 'BO', 'aluminio', 'https://www.aluar.com.ar'),
            (40, 'HYDRO Extrusion Bolivia (Rotonda 640, Rotonda 750, HA62, HA110)', 'hydro_bo', 'BO', 'aluminio', 'https://www.hydro.com'),
            (50, 'TECNOPERFILES PVC Bolivia (Prime, Jumbo, Ecolife, Advance)', 'pvc_bo', 'BO', 'pvc', 'https://www.tecnoperfiles.com.ar'),
            (60, 'Sistemas Templados, Box y Barandas Bolivia (10mm / U / F)', 'templado_bo', 'BO', 'facade', 'https://www.540innova.com'),
        ]
        # Desactivar marcas heredadas no exclusivas de Bolivia si existieran
        legacy = self.search([('code', 'in', ('aluar', 'hydro', 'tecnoperfiles', 'rehau', 'andina_facade'))])
        if legacy:
            legacy.write({'active': False})

        brand_map = {}
        for seq, name, code, countries, mcat, web in brands_seed:
            b_rec = self.with_context(active_test=False).search([('code', '=', code)], limit=1)
            if not b_rec:
                b_rec = self.create({
                    'sequence': seq,
                    'name': name,
                    'code': code,
                    'country_codes': countries,
                    'material_category': mcat,
                    'website': web,
                    'active': True,
                })
            else:
                b_rec.write({
                    'sequence': seq,
                    'name': name,
                    'country_codes': countries,
                    'material_category': mcat,
                    'active': True,
                })
            brand_map[code] = b_rec

        serie_meta_map = {row[1]: row for row in EXTRUDER_SERIES_MASTER}
        Spec = self.env['innova.extruder.profile.spec'].sudo()

        for idx, (
            die_code, b_code, s_code, role, p_name, weight_kg, perim_mm, is_struct, ix, iy, wx
        ) in enumerate(EXTRUDER_PROFILES_MASTER, start=1):
            b_rec = brand_map.get(b_code)
            s_row = serie_meta_map.get(s_code)
            s_name = s_row[2] if s_row else s_code
            region = s_row[3] if s_row else 'bolivia_latam'
            mat_fam = s_row[4] if s_row else 'aluminio'
            bar_len = s_row[8] if s_row else 6000.0
            unit_kg_price = 38.0 if mat_fam == 'aluminio' else 26.0
            ref_cost_m = round(weight_kg * unit_kg_price, 2)

            existing = Spec.search([('brand_id', '=', b_rec.id), ('die_code', '=', die_code)], limit=1)
            vals = {
                'sequence': idx * 10,
                'brand_id': b_rec.id,
                'serie_code': s_code,
                'serie_name': s_name,
                'market_region': region,
                'material_family': mat_fam,
                'die_code': die_code,
                'name': p_name,
                'profile_role': role,
                'linear_weight_kg_m': weight_kg,
                'outer_perimeter_mm': perim_mm,
                'bar_length_mm': bar_len,
                'is_structural_profile': is_struct,
                'moment_of_inertia_ix_cm4': ix,
                'moment_of_inertia_iy_cm4': iy,
                'section_modulus_wx_cm3': wx,
                'reference_cost_per_m': ref_cost_m,
            }
            if not existing:
                Spec.create(vals)
            else:
                existing.write(vals)
        return True

    def action_open_install_wizard(self):
        ctx = {'default_country_code': 'BO'}
        if len(self) == 1:
            ctx.update({
                'default_install_parsib_bo': self.code == 'parsib_bo',
                'default_install_alumina_bo': self.code == 'alumina_bo',
                'default_install_aluar_bo': self.code == 'aluar_bo',
                'default_install_hydro_bo': self.code == 'hydro_bo',
                'default_install_pvc_bo': self.code == 'pvc_bo',
                'default_install_templado_bo': self.code == 'templado_bo',
            })
        return {
            'type': 'ir.actions.act_window',
            'name': _('Instalar Librería Oficial de Extrusoras Bolivia'),
            'res_model': 'innova.extruder.install.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': ctx,
        }


class InnovaExtruderProfileSpec(models.Model):
    _name = 'innova.extruder.profile.spec'
    _description = 'Especificación Técnica de Matriz de Perfil Extruido (Bolivia)'
    _order = 'brand_id asc, serie_code asc, sequence asc, id asc'

    sequence = fields.Integer(string='Sec.', default=10)
    brand_id = fields.Many2one('innova.extruder.brand', string='Extrusora / Sistema Bolivia', required=True, ondelete='cascade', index=True)
    serie_code = fields.Char(string='Cód. Serie', required=True, index=True)
    serie_name = fields.Char(string='Nombre Serie', required=True)
    market_region = fields.Selection([
        ('bolivia_latam', 'Bolivia (Mercado Nacional)'),
        ('global_facade', 'Fachadas y Muro Cortina Bolivia'),
        ('europe_en', 'Referencia Técnica EN'),
        ('north_america_nfrc', 'Referencia Técnica NFRC'),
    ], string='Mercado', default='bolivia_latam', required=True)
    material_family = fields.Selection([
        ('aluminio', 'Aluminio'),
        ('pvc', 'PVC'),
    ], string='Material', default='aluminio', required=True)

    die_code = fields.Char(string='Código Matriz / Extrusora', required=True, index=True)
    name = fields.Char(string='Descripción del Perfil', required=True)
    profile_role = fields.Selection([
        ('frame_top_bot', 'Marco Superior / Inferior'),
        ('frame_jamb', 'Jamba Lateral Marco'),
        ('sash_horiz', 'Zócalo / Cabezal de Hoja'),
        ('sash_vert', 'Parante Lateral de Hoja'),
        ('meeting_stile', 'Parante Central / Encuentro'),
        ('mullion', 'Montante Estructural / Columna'),
        ('transom', 'Travesaño Horizontal'),
        ('glazing_bead', 'Junquillo / Contravidrio'),
        ('coupler', 'Acople / Refuerzo / Mosquitero'),
    ], string='Función en Cerramiento', default='frame_top_bot', required=True)

    linear_weight_kg_m = fields.Float(string='Peso Lineal (kg/m)', digits=(8, 3), default=1.0)
    outer_perimeter_mm = fields.Float(string='Perímetro Pintura (mm)', digits=(8, 1), default=250.0)
    bar_length_mm = fields.Float(string='Largo Barra Estándar (mm)', digits=(8, 1), default=6000.0)

    is_structural_profile = fields.Boolean(string='Es Perfil Estructural', default=False)
    moment_of_inertia_ix_cm4 = fields.Float(string='Inercia Ix (cm⁴)', digits=(10, 2), default=0.0)
    moment_of_inertia_iy_cm4 = fields.Float(string='Inercia Iy (cm⁴)', digits=(10, 2), default=0.0)
    section_modulus_wx_cm3 = fields.Float(string='Módulo Wx (cm³)', digits=(10, 2), default=0.0)
    reference_cost_per_m = fields.Float(string='Costo Ref. (Bs./m)', digits=(10, 2), default=0.0)

    product_tmpl_id = fields.Many2one(
        'product.template',
        string='Producto Inventario Odoo',
        ondelete='set null',
        readonly=True,
    )
