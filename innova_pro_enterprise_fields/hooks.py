# -*- coding: utf-8 -*-
import csv
import logging
import os
import re
from odoo.modules.module import get_module_resource

_logger = logging.getLogger(__name__)

SERIE_CODE_FALLBACK = {
    'l20': 'L20',
    'línea 20': 'L20',
    'linea 20': 'L20',
    'l25': 'L25',
    'línea 25': 'L25',
    'linea 25': 'L25',
    'm60': 'M60',
    'moderna 60': 'M60',
    'm85': 'M85',
    'moderna 85': 'M85',
    'a85': 'A85',
    'alvi 85': 'A85',
    'linea 15': 'L15',
    'línea 15': 'L15',
    'rpt 65': 'RPT65',
    'rpt 75': 'RPT75',
    'thermally broken 54': 'TB54',
    'storefront 450': 'SF450',
}

CATEGORY_CODE_MAP = {
    '1. perfilería de aluminio': 'CAT-01-ALU-PER',
    '2. inserto / rodadura': 'CAT-02-INOX-ROD',
    '3. acristalamiento': 'CAT-03-VID-CRIST',
    '4. herrajes de ensamble': 'CAT-04-HRR-ENS',
    '5. herrajes de rodadura': 'CAT-05-HRR-ROD',
    '6. herrajes de cierre': 'CAT-06-HRR-CIE',
    '7. sellos y burletes': 'CAT-07-SEL-BUR',
    '8. accesorios': 'CAT-08-ACC-COMP',
    '9. fijación y obra': 'CAT-09-FIJ-OBR',
    '10. selladores y químicos': 'CAT-10-QUI-SEL',
    '11. insumos de taller': 'CAT-11-INS-TAL',
    'perfiles de aluminio': 'CAT-ALU-GEN',
    'vidrios y cristales': 'CAT-VID-GEN',
    'herrajes y accesorios': 'CAT-HRR-GEN',
}


def _infer_serie_code(serie_name):
    low = (serie_name or '').lower()
    for k, code in SERIE_CODE_FALLBACK.items():
        if k in low:
            return code
    words = re.findall(r'[A-Za-z0-9]+', serie_name or '')
    return ("".join(w[:2] for w in words[:2]) or "SER").upper()


def classify_existing_catalog_products(env):
    '''
    Sincroniza automáticamente custom_category_code en las 11 categorías industriales
    y asigna custom_serie_id, custom_tipologia_id y custom_material_code a los 126 SKUs
    y productos de diseño de innova_pro_enterprise v17.0.1.0.7.
    '''
    Category = env['product.category'].sudo()
    for cat in Category.search([]):
        if not cat.custom_category_code and cat.name:
            c_low = cat.name.strip().lower()
            for key_str, code_val in CATEGORY_CODE_MAP.items():
                if key_str in c_low:
                    if not Category.search([('custom_category_code', '=', code_val)], limit=1):
                        cat.write({'custom_category_code': code_val})
                    break

    Serie = env['product.serie'].sudo()
    Tipologia = env['product.tipologia'].sudo()
    serie_by_code = {}
    tip_by_serie_code = {}
    for code in ('L20', 'L25', 'M60', 'M85', 'A85'):
        s_rec = Serie.search([('code', '=', code)], limit=1)
        if s_rec:
            serie_by_code[code] = s_rec
            t_rec = Tipologia.search([('serie_id', '=', s_rec.id)], order='id asc', limit=1)
            if t_rec:
                tip_by_serie_code[code] = t_rec

    Templates = env['product.template'].sudo().search([('default_code', '!=', False)])
    for tmpl in Templates:
        sku = (tmpl.default_code or '').strip().upper()
        if not sku:
            continue
        vals = {}
        matched_code = None
        for s_code in ('L20', 'L25', 'M60', 'M85', 'A85'):
            if f"-{s_code}-" in sku or sku.endswith(f"-{s_code}"):
                matched_code = s_code
                break
        if matched_code and matched_code in serie_by_code:
            if not tmpl.custom_serie_id:
                vals['custom_serie_id'] = serie_by_code[matched_code].id
            if not tmpl.custom_tipologia_id and matched_code in tip_by_serie_code:
                vals['custom_tipologia_id'] = tip_by_serie_code[matched_code].id

        if not tmpl.custom_material_code:
            if sku.startswith('ALU-') and 'RINO' in sku:
                vals['custom_material_code'] = 'INOX-AISI-304'
            elif sku.startswith('ALU-'):
                vals['custom_material_code'] = 'ALU-6063-T5'
            elif sku.startswith('VID-') and 'DVH' in sku:
                vals['custom_material_code'] = 'VID-DVH-TERMOPANEL'
            elif sku.startswith('VID-'):
                vals['custom_material_code'] = 'VID-FLOAT-MONOLITICO'
            elif sku.startswith('HRR-'):
                vals['custom_material_code'] = 'HRR-INOX-ZAMAK'
            elif sku.startswith('SEL-') and 'FELP' in sku:
                vals['custom_material_code'] = 'SEL-FELPA-FINSEAL'
            elif sku.startswith('SEL-'):
                vals['custom_material_code'] = 'SEL-EPDM-PEROXIDO'
            elif sku.startswith('ACC-'):
                vals['custom_material_code'] = 'ACC-POLIAMIDA-PA66'
            elif sku.startswith('FIJ-'):
                vals['custom_material_code'] = 'FIJ-INOX-A2'
            elif sku.startswith('QUI-'):
                vals['custom_material_code'] = 'QUI-PU-POLIMERO-MS'
            elif sku.startswith('INS-'):
                vals['custom_material_code'] = 'INS-POLIETILENO-UV'
            elif sku.startswith('DSN-'):
                vals['custom_material_code'] = 'SISTEMA-CARPINTERIA-ALUMINIO'

        if vals:
            try:
                tmpl.write(vals)
            except Exception as e:
                _logger.warning("[Innova Fields] No se pudo clasificar producto %s: %s", sku, e)



def pre_init_hook(env):
    # Control preventivo e idempotente de datos repetitivos en produccion
    cr = env.cr
    try:
        # 1. Deduplicar custom_category_code en product_category antes del UNIQUE SQL
        cr.execute(
            "SELECT 1 FROM information_schema.columns "
            "WHERE table_name = 'product_category' AND column_name = 'custom_category_code';"
        )
        if cr.fetchone():
            cr.execute(
                "WITH dups AS ("
                "  SELECT id, custom_category_code, "
                "         ROW_NUMBER() OVER (PARTITION BY custom_category_code ORDER BY id) AS rn "
                "  FROM product_category "
                "  WHERE custom_category_code IS NOT NULL AND TRIM(custom_category_code) <> ''"
                ") "
                "UPDATE product_category pc "
                "SET custom_category_code = d.custom_category_code || '-' || d.rn "
                "FROM dups d "
                "WHERE pc.id = d.id AND d.rn > 1;"
            )
    except Exception as exc:
        _logger.warning("[innova_pro_enterprise_fields] Aviso en pre_init_hook: %s", exc)


def post_init_hook(env):
    '''
    Ejecuta la carga automática de la matriz CSV de Tipologías,
    creando de forma dinámica los parámetros relacionales (Many2one)
    y clasificando los 126 SKUs reales de innova_pro_enterprise.
    '''
    # 1. PURGA SEGURA DE DUPLICADOS EN LA BASE DE DATOS
    _logger.info("[Innova Fields] Verificando y saneando Tipologías duplicadas en Odoo...")
    all_tipologias = env['product.tipologia'].sudo().search([], order='id asc')
    seen_tips = set()
    for t in all_tipologias:
        key = (t.serie_id.id, t.name.strip().lower() if t.name else '')
        if key in seen_tips:
            try:
                t.unlink()
            except Exception as e:
                _logger.warning("No se pudo eliminar tipología duplicada %s: %s", t.name, e)
        else:
            seen_tips.add(key)

    _logger.info("[Innova Fields] Verificando y saneando Series duplicadas en Odoo...")
    all_series = env['product.serie'].sudo().search([], order='id asc')
    seen_series = set()
    for s in all_series:
        key = s.name.strip().lower() if s.name else ''
        if key in seen_series:
            try:
                s.unlink()
            except Exception:
                pass
        else:
            seen_series.add(key)

    # 2. LECTURA Y FILTRADO DEL CSV
    csv_path = get_module_resource('innova_pro_enterprise_fields', 'data', 'datos_tipologias.csv')
    if not csv_path or not os.path.exists(csv_path):
        _logger.warning("[Innova Fields] No se encontró datos_tipologias.csv en la carpeta data.")
        return

    with open(csv_path, mode='r', encoding='utf-8-sig', errors='replace') as f:
        sample = f.read(1024)
        f.seek(0)
        first_line = sample.split('\n')[0]
        delimiter = ';' if first_line.count(';') > first_line.count(',') else ','
        reader = csv.DictReader(f, delimiter=delimiter)

        if reader.fieldnames:
            reader.fieldnames = [
                str(name).strip('\ufeff').strip().strip('"').strip("'")
                for name in reader.fieldnames if name
            ]

        unique_csv_rows = {}
        for row in reader:
            row_clean = {k: str(v).strip() for k, v in row.items() if k and v is not None}
            serie_name = row_clean.get('Serie / Sistema')
            tipologia_name = row_clean.get('Tipologia')
            if not serie_name or not tipologia_name:
                continue
            csv_key = (serie_name.lower(), tipologia_name.lower())
            if csv_key not in unique_csv_rows:
                unique_csv_rows[csv_key] = row_clean

    # 3. CREACIÓN Y ACTUALIZACIÓN (UPSERT)
    for row_clean in unique_csv_rows.values():
        serie_name = row_clean.get('Serie / Sistema')
        tipologia_name = row_clean.get('Tipologia')
        tipo_apertura_str = row_clean.get('Tipo de Apertura', 'No Definido')
        aplicacion = row_clean.get('Aplicacion', '')

        try:
            cantidad_hojas = int(row_clean.get('Cantidad de Hojas', 0))
        except ValueError:
            cantidad_hojas = 0

        s_code = _infer_serie_code(serie_name)
        serie = env['product.serie'].sudo().search([
            '|', ('name', '=ilike', serie_name), ('code', '=', s_code)
        ], limit=1)
        if not serie:
            serie = env['product.serie'].sudo().create({
                'name': serie_name,
                'code': s_code,
            })

        trafico_str = 'Residencial / Estándar'
        ap_low = aplicacion.lower()
        if any(w in ap_low for w in ('comercial', 'pesado', 'instituciones', 'corporativo', 'bancos')):
            trafico_str = 'Alto Tráfico / Industrial' if 'pesado' in ap_low else 'Comercial / Medio'

        apertura_obj = env['product.tipo.apertura'].sudo().search([('name', '=ilike', tipo_apertura_str)], limit=1)
        if not apertura_obj:
            apertura_obj = env['product.tipo.apertura'].sudo().create({
                'name': tipo_apertura_str,
                'code': (tipo_apertura_str[:4] or 'GEN').upper(),
            })

        trafico_obj = env['product.nivel.trafico'].sudo().search([('name', '=ilike', trafico_str)], limit=1)
        if not trafico_obj:
            trafico_obj = env['product.nivel.trafico'].sudo().create({
                'name': trafico_str,
                'code': (trafico_str[:3] or 'RES').upper(),
            })

        requiere_vidrio = False if 'mosquitero' in tipologia_name.lower() else True

        vals = {
            'tipo_apertura_id': apertura_obj.id,
            'cantidad_hojas': cantidad_hojas,
            'aplicacion': aplicacion,
            'requiere_vidrio': requiere_vidrio,
            'nivel_trafico_id': trafico_obj.id,
        }

        tipologia = env['product.tipologia'].sudo().search([
            ('name', '=ilike', tipologia_name),
            ('serie_id', '=', serie.id)
        ], limit=1)
        if tipologia:
            tipologia.write(vals)
        else:
            vals.update({
                'name': tipologia_name,
                'serie_id': serie.id,
            })
            env['product.tipologia'].sudo().create(vals)

    # 4. CLASIFICACIÓN AUTOMÁTICA DE LOS 126 SKUs Y 11 CATEGORÍAS DE INNOVA PRO ENTERPRISE
    classify_existing_catalog_products(env)
    _logger.info("[Innova Fields] Matriz de Tipologías y Clasificación de SKUs completada con éxito.")
