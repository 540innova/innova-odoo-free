# -*- coding: utf-8 -*-
import logging
from datetime import timedelta
from odoo import fields, _

_logger = logging.getLogger(__name__)


def run_innova_demo_population(env):
    """Poblador maestro idempotente para Ventas, Compras, Inventario por Color,
    Manufactura (OP + Órdenes de Trabajo con PDF) y Contabilidad Boliviana."""
    company = env.company.sudo()
    summary_lines = [
        "======================================================================",
        " RESUMEN DE POBLACIÓN DEMO INDUSTRIAL Y CONTABLE (540 INNOVA PRO)",
        f" Compañía: {company.name} | Fecha: {fields.Datetime.now()}",
        "======================================================================",
    ]

    # 1. Asegurar configuración contable de Bolivia (l10n_bo)
    if "l10n_bo.fiscal.parameter" in env:
        try:
            env["l10n_bo.fiscal.parameter"].sudo().action_l10n_bo_setup()
            summary_lines.append("[OK] Parámetros Fiscales Bolivia 2026 y Diarios (VBO, CBO, RBO, IBO, AJO) sincronizados.")
        except Exception as e:
            _logger.warning("[Innova Demo] Aviso en setup l10n_bo: %s", e)

    # 2. Poblar 30 días de TCO BCB (USD y EUR) e Índices UFV
    today = fields.Date.today()
    if "l10n_bo.ufv.index" in env:
        Ufv = env["l10n_bo.ufv.index"].sudo()
        ufv_created = 0
        for d_offset in range(30):
            dt = today - timedelta(days=d_offset)
            if not Ufv.search([("name", "=", dt)], limit=1):
                Ufv.create({
                    "name": dt,
                    "value": round(3.1520 - (d_offset * 0.0002), 5),
                    "source": "bcb",
                    "company_id": company.id,
                })
                ufv_created += 1
        summary_lines.append(f"[OK] Índices UFV (30 días): {ufv_created} nuevos registros verificados.")

    if "l10n_bo.exchange_rate" in env:
        ExRate = env["l10n_bo.exchange_rate"].sudo()
        usd = env.ref("base.USD", raise_if_not_found=False)
        eur = env.ref("base.EUR", raise_if_not_found=False)
        fx_created = 0
        for d_offset in range(30):
            dt = today - timedelta(days=d_offset)
            if usd and not ExRate.search([("name", "=", dt), ("currency_id", "=", usd.id)], limit=1):
                ExRate.create({
                    "name": dt, "currency_id": usd.id, "rate": 6.96,
                    "source": "bcb", "company_id": company.id,
                })
                fx_created += 1
            if eur and not ExRate.search([("name", "=", dt), ("currency_id", "=", eur.id)], limit=1):
                ExRate.create({
                    "name": dt, "currency_id": eur.id, "rate": round(7.54 + (d_offset % 5) * 0.005, 4),
                    "source": "bcb", "company_id": company.id,
                })
                fx_created += 1
        summary_lines.append(f"[OK] Tasas Oficiales BCB USD/EUR (30 días): {fx_created} nuevos registros verificados.")

    # 3. Asegurar Colores y Series en innova_pro_enterprise
    colors_map = {}
    if "innova.color" in env:
        Color = env["innova.color"].sudo()
        color_specs = [
            ("BLANCO", "Blanco Brillante", "#F8FAFC"),
            ("NEGRO", "Negro Mate Anodizado", "#0F172A"),
            ("BRONCE", "Bronce Colonial", "#78350F"),
            ("NATURAL", "Anodizado Natural Mate", "#94A3B8"),
            ("ROBLE", "Foliado Roble Dorado", "#B45309"),
            ("CHAMP", "Champagne Metálico", "#D6D3D1"),
        ]
        for code, cname, hex_col in color_specs:
            col = Color.search([("name", "ilike", cname)], limit=1)
            if not col:
                vals = {"name": cname}
                if "code" in Color._fields:
                    vals["code"] = code
                if "color_hex" in Color._fields:
                    vals["color_hex"] = hex_col
                col = Color.create(vals)
            colors_map[code] = col
        summary_lines.append(f"[OK] Catálogo de Colores / Acabados 540 Innova: {len(colors_map)} colores activos.")

    # 4. Asignar impuestos bolivianos a los productos demo y activar seguimiento por color
    Tax = env["account.tax"].sudo()
    tax_iva_sale = Tax.search([("name", "ilike", "IVA Débito Fiscal"), ("type_tax_use", "=", "sale"), ("company_id", "=", company.id)], limit=1)
    tax_it_sale = Tax.search([("name", "ilike", "IT (3%)"), ("type_tax_use", "=", "sale"), ("company_id", "=", company.id)], limit=1)
    tax_iva_purch = Tax.search([("name", "ilike", "IVA Crédito Fiscal (13%)"), ("type_tax_use", "=", "purchase"), ("company_id", "=", company.id)], limit=1)
    tax_fuel_purch = Tax.search([("name", "ilike", "Combustible"), ("type_tax_use", "=", "purchase"), ("company_id", "=", company.id)], limit=1) or tax_iva_purch
    tax_ret_serv_iue = Tax.search([("name", "ilike", "Retención Servicios IUE"), ("company_id", "=", company.id)], limit=1)
    tax_ret_serv_it = Tax.search([("name", "ilike", "Retención Servicios IT"), ("company_id", "=", company.id)], limit=1)

    ProductTmpl = env["product.template"].sudo()
    all_demo_tmpls = ProductTmpl.search([("default_code", "!=", False)])
    for tmpl in all_demo_tmpls:
        code = tmpl.default_code or ""
        if not any(code.startswith(p) for p in ("ALU-", "PVC-", "VID-", "HER-", "INS-", "PT-540-", "SRV-540-", "COMB-540-")):
            continue
        up_vals = {}
        if "innova_tracks_color" in tmpl._fields and code.startswith(("ALU-", "PVC-", "PT-540-")):
            up_vals["innova_tracks_color"] = True
        if (tax_iva_sale or tax_it_sale) and code.startswith(("PT-540-", "SRV-540-")):
            s_ids = [t.id for t in (tax_iva_sale, tax_it_sale) if t]
            up_vals["taxes_id"] = [(6, 0, s_ids)]
        if code.startswith("COMB-540-") and tax_fuel_purch:
            up_vals["supplier_taxes_id"] = [(6, 0, [tax_fuel_purch.id])]
        elif tax_iva_purch:
            up_vals["supplier_taxes_id"] = [(6, 0, [tax_iva_purch.id])]
        if up_vals:
            try:
                tmpl.write(up_vals)
            except Exception:
                pass

    # 5. Cargar Stock Inicial Valorizado por Color en stock.quant
    Quant = env["stock.quant"].sudo()
    Warehouse = env["stock.warehouse"].sudo()
    wh = Warehouse.search([("company_id", "=", company.id)], limit=1)
    stock_loc = wh.lot_stock_id if wh else env["stock.location"].sudo().search([("usage", "=", "internal"), ("company_id", "=", company.id)], limit=1)

    quants_created = 0
    if stock_loc:
        raw_codes = [
            ("ALU-L25-RSUP", 180.0), ("ALU-L25-RINF", 180.0), ("ALU-L25-JAMB", 220.0),
            ("ALU-L25-ZOC", 240.0), ("ALU-L20-MARC", 160.0), ("ALU-A85-COL", 120.0),
            ("PVC-M60-MARC", 140.0), ("PVC-M60-HOJA", 140.0), ("PVC-M60-JUNQ", 200.0),
            ("PVC-REF-GALV", 180.0), ("VID-LAM-44-INC", 320.0), ("VID-LAM-33-INC", 250.0),
            ("VID-TMP-10-INC", 190.0), ("VID-TMP-08-INC", 210.0), ("VID-FLT-06-BR", 180.0),
            ("VID-DVH-24MM", 95.0), ("HER-ROD-L25", 450.0), ("HER-CIER-LAT", 420.0),
            ("HER-BRAZ-40", 200.0), ("HER-KIT-BOX", 85.0), ("INS-SIL-300", 600.0),
            ("INS-BURL-100", 90.0),
        ]
        color_list = list(colors_map.values())
        for dcode, base_qty in raw_codes:
            prod = env["product.product"].sudo().search([("default_code", "=", dcode)], limit=1)
            if not prod or prod.type != "product":
                continue
            existing_q = Quant.search([("product_id", "=", prod.id), ("location_id", "=", stock_loc.id)], limit=1)
            if existing_q:
                continue
            if "innova_color_id" in Quant._fields and color_list and dcode.startswith(("ALU-", "PVC-")):
                for idx_c, col_rec in enumerate(color_list[:4]):
                    q_vals = {
                        "product_id": prod.id,
                        "location_id": stock_loc.id,
                        "quantity": round(base_qty / (idx_c + 1), 2),
                        "innova_color_id": col_rec.id,
                    }
                    try:
                        Quant.with_context(inventory_mode=True).create(q_vals)
                        quants_created += 1
                    except Exception:
                        pass
            else:
                try:
                    Quant.with_context(inventory_mode=True).create({
                        "product_id": prod.id,
                        "location_id": stock_loc.id,
                        "quantity": base_qty,
                    })
                    quants_created += 1
                except Exception:
                    pass
    summary_lines.append(f"[OK] Lotes de Inventario Inicial por Color (stock.quant): {quants_created} registros.")

    # 6. Crear Listas de Materiales (mrp.bom) con las 4 Operaciones de Taller para los 8 Cerramientos Terminados
    Bom = env["mrp.bom"].sudo()
    bom_created = 0
    wcs = []
    if hasattr(env["sale.order"], "_innova_ensure_workcenters"):
        wcs = env["sale.order"].sudo()._innova_ensure_workcenters(company)

    bom_recipes = [
        ("PT-540-VC-L25", [("ALU-L25-RSUP", 1.0), ("ALU-L25-RINF", 1.0), ("ALU-L25-JAMB", 1.0), ("ALU-L25-ZOC", 2.0), ("VID-LAM-44-INC", 1.8), ("HER-ROD-L25", 2.0), ("HER-CIER-LAT", 2.0)]),
        ("PT-540-PF-L25", [("ALU-L25-JAMB", 2.0), ("VID-LAM-44-INC", 2.1), ("INS-SIL-300", 1.0)]),
        ("PT-540-VP-M60", [("PVC-M60-MARC", 1.0), ("PVC-M60-HOJA", 1.0), ("PVC-REF-GALV", 1.0), ("VID-DVH-24MM", 1.5), ("HER-BRAZ-40", 1.0)]),
        ("PT-540-PBAT-10", [("ALU-A85-COL", 1.0), ("VID-TMP-10-INC", 2.2), ("HER-CIER-LAT", 1.0), ("INS-SIL-300", 2.0)]),
        ("PT-540-BOX-08", [("ALU-L20-MARC", 1.0), ("VID-TMP-08-INC", 1.9), ("HER-KIT-BOX", 1.0), ("INS-SIL-300", 1.0)]),
        ("PT-540-BAR-A85", [("ALU-A85-COL", 1.5), ("VID-LAM-44-INC", 1.6), ("INS-SIL-300", 1.0)]),
        ("PT-540-MAMP-OF", [("ALU-A85-COL", 1.5), ("VID-LAM-33-INC", 2.4), ("INS-BURL-100", 0.1)]),
        ("PT-540-PIEL-VID", [("ALU-A85-COL", 2.0), ("VID-DVH-24MM", 2.5), ("INS-SIL-300", 3.0)]),
    ]
    for fin_code, comp_list in bom_recipes:
        fin_tmpl = ProductTmpl.search([("default_code", "=", fin_code)], limit=1)
        if not fin_tmpl:
            continue
        existing_bom = Bom.search([("product_tmpl_id", "=", fin_tmpl.id), ("company_id", "in", [company.id, False])], limit=1)
        if not existing_bom:
            b_lines = []
            for c_code, c_qty in comp_list:
                c_prod = env["product.product"].sudo().search([("default_code", "=", c_code)], limit=1)
                if c_prod:
                    b_lines.append((0, 0, {"product_id": c_prod.id, "product_qty": c_qty}))
            existing_bom = Bom.create({
                "product_tmpl_id": fin_tmpl.id,
                "product_qty": 1.0,
                "type": "normal",
                "company_id": company.id,
                "bom_line_ids": b_lines,
            })
            bom_created += 1
        if existing_bom and wcs and hasattr(env["sale.order"], "_innova_ensure_bom_operations"):
            env["sale.order"].sudo()._innova_ensure_bom_operations(existing_bom, wcs)
    summary_lines.append(f"[OK] Listas de Materiales (BoM) + 4 Operaciones de Taller: {bom_created} creadas/sincronizadas.")

    # 7. Crear Órdenes de Compra (purchase.order) y Facturas de Proveedor (incluyendo Retenciones y RND-12)
    po_created = 0
    if "purchase.order" in env:
        Purchase = env["purchase.order"].sudo()
        po_specs = [
            ("ipd_partner_prov_01", "OC-DEMO-ALU-001", [("ALU-L25-RSUP", 120, 138.0), ("ALU-L25-RINF", 120, 148.0), ("ALU-A85-COL", 80, 255.0)]),
            ("ipd_partner_prov_02", "OC-DEMO-VID-002", [("VID-LAM-44-INC", 150, 175.0), ("VID-TMP-10-INC", 90, 235.0), ("VID-TMP-08-INC", 110, 195.0)]),
            ("ipd_partner_prov_03", "OC-DEMO-PVC-003", [("PVC-M60-MARC", 100, 168.0), ("PVC-M60-HOJA", 100, 178.0), ("PVC-REF-GALV", 100, 88.0)]),
            ("ipd_partner_prov_04", "OC-DEMO-HER-004", [("HER-ROD-L25", 300, 29.0), ("HER-CIER-LAT", 300, 25.0), ("HER-KIT-BOX", 40, 265.0)]),
            ("ipd_partner_prov_05", "OC-DEMO-SIL-005", [("INS-SIL-300", 400, 24.0), ("INS-BURL-100", 50, 145.0)]),
            ("ipd_partner_prov_06", "OC-DEMO-COMB-006", [("COMB-540-DIESEL", 1200, 3.72), ("COMB-540-GAS", 800, 3.74)]),
            ("ipd_partner_prov_08", "OC-DEMO-RET-SERV-007", [("SRV-540-INST", 15, 210.0)]),
            ("ipd_partner_prov_09", "OC-DEMO-RET-MONT-008", [("SRV-540-INST", 25, 210.0)]),
        ]
        for prov_xmlid, origin_ref, lines_spec in po_specs:
            partner = env.ref(f"innova_pro_demo_data.{prov_xmlid}", raise_if_not_found=False)
            if not partner or Purchase.search([("partner_ref", "=", origin_ref), ("company_id", "=", company.id)], limit=1):
                continue
            po_lines = []
            for pcode, qty, price in lines_spec:
                prod = env["product.product"].sudo().search([("default_code", "=", pcode)], limit=1)
                if prod:
                    line_taxes = prod.supplier_taxes_id.filtered(lambda t: t.company_id == company)
                    if partner.l10n_bo_subject_to_withholding and partner.l10n_bo_withholding_type == "servicios" and (tax_ret_serv_iue or tax_ret_serv_it):
                        line_taxes = (tax_ret_serv_iue + tax_ret_serv_it)
                    po_lines.append((0, 0, {
                        "product_id": prod.id,
                        "name": prod.display_name,
                        "product_qty": qty,
                        "product_uom": prod.uom_po_id.id or prod.uom_id.id,
                        "price_unit": price,
                        "date_planned": fields.Datetime.now(),
                        "taxes_id": [(6, 0, line_taxes.ids)],
                    }))
            if po_lines:
                try:
                    po = Purchase.create({
                        "partner_id": partner.id,
                        "partner_ref": origin_ref,
                        "company_id": company.id,
                        "order_line": po_lines,
                    })
                    po.button_confirm()
                    for pick in po.picking_ids.filtered(lambda p: p.state not in ("done", "cancel")):
                        for mv in pick.move_ids:
                            mv.quantity = mv.product_uom_qty
                        pick.with_context(skip_backorder=True).button_validate()
                    po.action_create_invoice()
                    for inv in po.invoice_ids.filtered(lambda i: i.state == "draft"):
                        inv.invoice_date = today - timedelta(days=5)
                        inv.numero_autorizacion = f"CUF-PURCH-{po.id}2026"
                        inv.action_post()
                    po_created += 1
                except Exception as e:
                    _logger.warning("[Innova Demo] Aviso creando OC %s: %s", origin_ref, e)
    summary_lines.append(f"[OK] Órdenes de Compra recepcionadas y facturadas: {po_created} creadas.")

    # 8. Crear Proyectos / Pedidos de Venta (sale.order) con OT, OP, Órdenes de Trabajo e Instrucciones PDF
    so_created = 0
    if "sale.order" in env:
        Sale = env["sale.order"].sudo()
        pterm_6 = env.ref("innova_pro_demo_data.demo_pterm_6_cuotas_ot", raise_if_not_found=False)
        pterm_3 = env.ref("innova_pro_demo_data.demo_pterm_3_hitos_ot", raise_if_not_found=False)
        col_negro = colors_map.get("NEGRO")
        col_blanco = colors_map.get("BLANCO")
        col_bronce = colors_map.get("BRONCE")

        projects_specs = [
            ("ipd_partner_cli_01", "OT-244", "EDIFICIO DXN", "Calle Arenales esq. Campero", 265000.0, pterm_6, col_negro, [
                ("PT-540-VC-L25", 18, 2450.0, 2240.0, 2100.0, "FACHADA PRINCIPAL P1-P6"),
                ("PT-540-PF-L25", 24, 1850.0, 1500.0, 2100.0, "LATERAL ESTE Y OESTE"),
                ("PT-540-BOX-08", 32, 2150.0, 1400.0, 1900.0, "DEPARTAMENTOS P1-P8"),
                ("PT-540-BAR-A85", 28, 3450.0, 2800.0, 1100.0, "BALCONES FRONTALES"),
            ]),
            ("ipd_partner_cli_02", "OT-245", "TORRE EMPRESARIAL EQUIPETROL NORTE", "Av. San Martín 4to Anillo", 184000.0, pterm_6, col_negro, [
                ("PT-540-PIEL-VID", 20, 5600.0, 2400.0, 3000.0, "MURO CORTINA FRONTAL"),
                ("PT-540-MAMP-OF", 15, 3890.0, 3200.0, 2600.0, "OFICINAS EJECUTIVAS PISO 4"),
                ("PT-540-PBAT-10", 4, 4200.0, 1800.0, 2200.0, "INGRESO LOBBY PRINCIPAL"),
            ]),
            ("ipd_partner_cli_03", "OT-246", "CONDOMINIO LAS PALMAS GOLF RESIDENCIA 14", "Av. Doble Vía La Guardia Km 3.5", 92500.0, pterm_3, col_blanco, [
                ("PT-540-VP-M60", 14, 2980.0, 1600.0, 1400.0, "DORMITORIOS SUITE"),
                ("PT-540-VC-L25", 12, 2450.0, 2400.0, 2200.0, "GALERÍA Y JARDÍN"),
                ("PT-540-BOX-08", 8, 2150.0, 1500.0, 1900.0, "BAÑOS PLANTA ALTA"),
            ]),
            ("ipd_partner_cli_04", "OT-247", "CLÍNICA METROPOLITANA AMPLIACIÓN", "Av. Irala Nro. 468", 128000.0, pterm_3, col_blanco, [
                ("PT-540-MAMP-OF", 18, 3890.0, 2800.0, 2400.0, "CONSULTORIOS MÉDICOS"),
                ("PT-540-PBAT-10", 10, 4200.0, 1200.0, 2150.0, "ACCESOS QUIRÓFANOS"),
                ("PT-540-PF-L25", 12, 1850.0, 1800.0, 1500.0, "SALA DE ESPERA"),
            ]),
            ("ipd_partner_cli_05", "OT-248", "HOTEL CORPORATIVO URUBÓ SUITES", "Colinas del Urubó Sector II", 156000.0, pterm_6, col_bronce, [
                ("PT-540-VC-L25", 30, 2450.0, 2000.0, 2100.0, "SUITES VISTA LAGUNA"),
                ("PT-540-BAR-A85", 22, 3450.0, 2500.0, 1100.0, "TERRAZAS PANORÁMICAS"),
            ]),
            ("ipd_partner_cli_06", "OT-249", "EDIFICIO ILLIMANI CALACOTO", "Av. Ballivián Nro. 1240, La Paz", 142000.0, pterm_6, col_negro, [
                ("PT-540-VP-M60", 35, 2980.0, 1500.0, 1500.0, "TORRE A - PISOS 1 AL 10"),
                ("PT-540-PF-L25", 20, 1850.0, 1500.0, 2100.0, "TORRE A - HALL"),
            ]),
            ("ipd_partner_cli_08", "OT-250", "TUNARI TOWER COCHABAMBA", "Av. América Este Nro. 890", 98000.0, pterm_3, col_negro, [
                ("PT-540-VC-L25", 22, 2450.0, 1800.0, 1600.0, "DEPARTAMENTOS TIPO A"),
                ("PT-540-BOX-08", 22, 2150.0, 1300.0, 1900.0, "BAÑOS PRINCIPALES"),
            ]),
            ("ipd_partner_cli_10", "OT-251", "PLANTA AGROINDUSTRIAL PAMPA GRANDE", "Parque Industrial Mz. 24", 74500.0, pterm_3, col_blanco, [
                ("PT-540-MAMP-OF", 12, 3890.0, 3000.0, 2500.0, "LABORATORIO Y GERENCIA"),
                ("PT-540-PBAT-10", 6, 4200.0, 1600.0, 2200.0, "INGRESO ADMINISTRACIÓN"),
            ]),
        ]

        for cli_xmlid, ot_num, proj_name, addr, contract_price, pterm, col_rec, lines_spec in projects_specs:
            partner = env.ref(f"innova_pro_demo_data.{cli_xmlid}", raise_if_not_found=False)
            if not partner or Sale.search([("client_order_ref", "=", ot_num), ("company_id", "=", company.id)], limit=1):
                continue

            so_lines = []
            for idx_l, (pcode, qty, price, w_mm, h_mm, loc_txt) in enumerate(lines_spec, start=1):
                prod = env["product.product"].sudo().search([("default_code", "=", pcode)], limit=1)
                if not prod:
                    continue
                l_vals = {
                    "product_id": prod.id,
                    "name": f"{prod.display_name} - {loc_txt} ({int(w_mm)}x{int(h_mm)} mm)",
                    "product_uom_qty": qty,
                    "price_unit": price,
                }
                if "innova_width" in env["sale.order.line"]._fields:
                    l_vals["innova_width"] = w_mm
                if "innova_height" in env["sale.order.line"]._fields:
                    l_vals["innova_height"] = h_mm
                if "innova_location" in env["sale.order.line"]._fields:
                    l_vals["innova_location"] = loc_txt
                if "innova_ot_item_number" in env["sale.order.line"]._fields:
                    l_vals["innova_ot_item_number"] = idx_l
                if col_rec and "innova_color_id" in env["sale.order.line"]._fields:
                    l_vals["innova_color_id"] = col_rec.id
                so_lines.append((0, 0, l_vals))

            if so_lines:
                so_vals = {
                    "partner_id": partner.id,
                    "client_order_ref": ot_num,
                    "company_id": company.id,
                    "payment_term_id": pterm.id if pterm else False,
                    "order_line": so_lines,
                }
                if "innova_ot_number" in Sale._fields:
                    so_vals["innova_ot_number"] = ot_num
                    so_vals["innova_ot_project_name"] = proj_name
                    so_vals["innova_ot_location_address"] = addr
                    so_vals["innova_ot_contract_price"] = contract_price
                    so_vals["innova_ot_site_contact"] = partner.name
                    so_vals["innova_ot_authorized_supervisor"] = "Ing. Residente de Obra"
                    so_vals["innova_ot_date_start"] = today
                    so_vals["innova_ot_date_delivery"] = today + timedelta(days=50)
                if "innova_cotizacion_obra" in Sale._fields:
                    so_vals["innova_cotizacion_obra"] = proj_name
                if col_rec and "innova_color_id" in Sale._fields:
                    so_vals["innova_color_id"] = col_rec.id

                try:
                    so = Sale.create(so_vals)
                    so.action_confirm()
                    if hasattr(so, "_innova_ensure_workorders_for_order"):
                        so._innova_ensure_workorders_for_order()
                    if so_created < 4:
                        inv = so._create_invoices()
                        if inv:
                            inv.invoice_date = today - timedelta(days=2)
                            inv.numero_autorizacion = f"CUF-SALE-{so.id}2026"
                            inv.codigo_control = f"A1-B2-C3-{so.id:02d}"
                            inv.action_post()
                    so_created += 1
                except Exception as e:
                    _logger.warning("[Innova Demo] Aviso creando Proyecto Venta %s: %s", ot_num, e)

    summary_lines.append(f"[OK] Proyectos de Venta (OT), Órdenes de Producción y Órdenes de Trabajo con PDF: {so_created} nuevos proyectos confirmados.")
    summary_lines.append("======================================================================")
    return "\n".join(summary_lines)


def post_init_hook(env):
    try:
        res = run_innova_demo_population(env)
        _logger.info("innova_pro_demo_data v17.0.1.0.1 ejecutado:\n%s", res)
    except Exception as e:
        _logger.warning("Aviso en post_init_hook de innova_pro_demo_data: %s", e)


# === SINCRONIZADOR ADITIVO CON DATOS POR DEFECTO DE INNOVA_PRO_ENTERPRISE ===
COMPOUND_DEMO_SPECS = [
    ("boceto_3sup_3inf_doble", "Cerramiento Compuesto L25 - Banderola Superior 3 Paños + Inferior 3 Módulos (Central 2H)", "L25", 2400.0, 1800.0),
    ("banderola_sup_2h", "Ventana Compuesta L25 - Banderola Superior Fija + Corrediza Inferior 2 Hojas", "L25", 2000.0, 1600.0),
    ("corrediza_2h_antepecho_inf", "Cerramiento Compuesto L25 - Corrediza Superior 2 Hojas + Antepecho Fijo Inferior 2 Paños", "L25", 2200.0, 1800.0),
    ("portal_fijos_laterales", "Portal Compuesto M60 - Puerta Batiente Central + Fijos Laterales y Dintel Superior", "M60", 2400.0, 2200.0),
    ("muro_cortina_3x2", "Fachada Muro Cortina M85 - Retícula Estructural 3 Columnas x 2 Niveles (6 Paños)", "M85", 3600.0, 2800.0),
    ("mampara_oficina_puerta", "Mampara Corporativa M60 - Puerta Batiente Lateral + Paños Fijos y Banderola Superior", "M60", 3000.0, 2400.0),
    ("ventana_fijos_lat_central_2h", "Ventana Panorámica L25 - Fijos Laterales + Cuerpo Central Corredizo 2 Hojas", "L25", 2800.0, 1500.0),
    ("balconera_4h_banderola_4p", "Balconera Monumental A85 - Banderola Superior 4 Paños + Corrediza Inferior 4 Hojas", "A85", 3600.0, 2200.0),
]


def _innova_demo_link_enterprise_defaults(env):
    """Vincula innova_pro_demo_data con los esquemas, recetas, colores y políticas por defecto de innova_pro_enterprise."""
    if "product.scheme.design" not in env:
        return
    Scheme = env["product.scheme.design"].sudo()
    ProductTmpl = env["product.template"].sudo()

    # 1. Asegurar que las 8 plantillas compuestas y los 5 diseños maestros de innova_pro_enterprise estén inicializados
    if hasattr(Scheme, "_init_master_catalog_post_load"):
        try:
            Scheme._init_master_catalog_post_load()
        except Exception:
            pass
    if hasattr(Scheme, "_innova_ensure_default_compound_boceto"):
        try:
            Scheme._innova_ensure_default_compound_boceto()
        except Exception:
            pass

    # 2. Aplicar políticas full_bar (Símil Madera) y unit_ceil (Poliuretano PU40) en productos y colores demo
    for fname in ("innova_bar_policy", "bar_billing_policy", "rounding_policy", "consumption_policy"):
        if fname in ProductTmpl._fields:
            pu_prods = ProductTmpl.search(["|", ("name", "ilike", "PU40"), ("name", "ilike", "Poliuretano")])
            if pu_prods:
                pu_prods.write({fname: "unit_ceil"})
            mad_prods = ProductTmpl.search(["|", ("name", "ilike", "Simil Madera"), ("name", "ilike", "Símil Madera")])
            if mad_prods:
                mad_prods.write({fname: "full_bar"})

    if "innova.stock.color" in env:
        Color = env["innova.stock.color"].sudo()
        mad_color = Color.search(["|", ("name", "ilike", "Madera"), ("code", "ilike", "MAD")], limit=1)
        if not mad_color:
            c_vals = {k: v for k, v in {"name": "Símil Madera", "code": "MAD", "active": True}.items() if k in Color._fields}
            mad_color = Color.create(c_vals)
        for c_field in ("force_full_bar", "full_bar_only", "bar_policy", "innova_bar_policy"):
            if c_field in Color._fields:
                val = True if Color._fields[c_field].type == "boolean" else "full_bar"
                mad_color.write({c_field: val})

    # 3. Vincular líneas de cotización demo existentes a los productos/esquemas oficiales de innova_pro_enterprise
    if "sale.order.line" in env:
        SaleLine = env["sale.order.line"].sudo()
        official_schemes = Scheme.search([("product_id", "!=", False)])
        by_name = {s.name: s for s in official_schemes}
        for sl in SaleLine.search([]):
            if "scheme_id" in SaleLine._fields and not getattr(sl, "scheme_id", False):
                matched = by_name.get(sl.name) or Scheme.search([("product_id", "=", sl.product_id.id)], limit=1)
                if matched:
                    sl.write({"scheme_id": matched.id})



_orig_post_init_hook = post_init_hook
def post_init_hook(*args, **kwargs):
    from odoo import api, SUPERUSER_ID
    res = _orig_post_init_hook(*args, **kwargs)
    env = args[0] if len(args) == 1 and hasattr(args[0], 'cr') else api.Environment(args[0], SUPERUSER_ID, {})
    _innova_demo_link_enterprise_defaults(env)
    return res


# ==============================================================================
# MOTOR RELACIONAL COMPLETO: DISEÑOS DE INGENIERÍA + FINANZAS + BANCOS + REEMBOLSOS
# (Opera exclusivamente desde innova_pro_demo_data sin alterar innova_pro_enterprise)
# ==============================================================================
import datetime
import logging
from odoo import api, fields, SUPERUSER_ID

_demo_logger = logging.getLogger(__name__)


def _valid_vals(model_env, data_dict):
    return {k: v for k, v in data_dict.items() if k in model_env._fields}


def _ensure_enterprise_engineering_designs(env):
    """Garantiza que los 5 Diseños Simples y los 8 Diseños Compuestos de innova_pro_enterprise existan y tengan product_id."""
    if "product.scheme.design" not in env:
        return []
    Scheme = env["product.scheme.design"].sudo()
    if hasattr(Scheme, "_init_master_catalog_post_load"):
        try:
            Scheme._init_master_catalog_post_load()
        except Exception as e:
            _demo_logger.warning("Demo: aviso en _init_master_catalog_post_load: %s", e)

    if hasattr(Scheme, "_innova_ensure_default_compound_boceto"):
        try:
            Scheme._innova_ensure_default_compound_boceto()
        except Exception as e:
            _demo_logger.warning("Demo: aviso en _innova_ensure_default_compound_boceto: %s", e)

    # Asegurar que todos los diseños activos estén calculados y sincronizados con su product.product
    all_schemes = Scheme.search([])
    for sc in all_schemes:
        try:
            if not getattr(sc, "product_id", False) or not getattr(sc, "total_cost", 0.0):
                if hasattr(sc, "action_recalculate"):
                    sc.with_context(innova_preserve_multipliers=True).action_recalculate()
                if hasattr(sc, "_sync_product"):
                    sc._sync_product()
        except Exception:
            pass
    return Scheme.search([("product_id", "!=", False)])


def _setup_bolivian_banks_and_accounts(env):
    """Crea Bancos de Bolivia, Cuentas Bancarias de la empresa, clientes y proveedores, y Diarios de Banco."""
    Bank = env["res.bank"].sudo()
    PartnerBank = env["res.partner.bank"].sudo()
    Partner = env["res.partner"].sudo()
    Journal = env["account.journal"].sudo() if "account.journal" in env else False
    company = env.company

    banks_data = [
        ("Banco Nacional de Bolivia S.A. (BNB)", "BNBBO22"),
        ("Banco Mercantil Santa Cruz S.A. (BMSC)", "BMSCBOLX"),
        ("Banco Unión S.A.", "BAUNBOLP"),
        ("Banco Bisa S.A.", "BISABOLP"),
    ]
    bank_recs = {}
    for b_name, b_bic in banks_data:
        b = Bank.search([("name", "=", b_name)], limit=1)
        if not b:
            b = Bank.create(_valid_vals(Bank, {"name": b_name, "bic": b_bic}))
        bank_recs[b_bic] = b

    # Cuentas bancarias de la empresa principal
    comp_accounts = [
        ("100-0145892-BNB-BOB", bank_recs["BNBBO22"], company.partner_id, "Cuenta Corriente Corporativa BNB (BOB + QR)"),
        ("200-0984120-BMSC-USD", bank_recs["BMSCBOLX"], company.partner_id, "Cuenta Moneda Extranjera BMSC (USD)"),
    ]
    for acc_num, b_rec, owner, label in comp_accounts:
        pb = PartnerBank.search([("acc_number", "=", acc_num)], limit=1)
        if not pb and owner:
            pb = PartnerBank.create(_valid_vals(PartnerBank, {
                "acc_number": acc_num,
                "bank_id": b_rec.id,
                "partner_id": owner.id,
                "company_id": company.id,
                "acc_holder_name": label,
            }))
        if Journal and pb:
            j = Journal.search([("bank_account_id", "=", pb.id), ("company_id", "=", company.id)], limit=1)
            if not j:
                j_code = "BNBB" if "BNB" in acc_num else "BMSC"
                if not Journal.search([("code", "=", j_code), ("company_id", "=", company.id)], limit=1):
                    try:
                        Journal.create(_valid_vals(Journal, {
                            "name": label,
                            "code": j_code,
                            "type": "bank",
                            "bank_account_id": pb.id,
                            "company_id": company.id,
                        }))
                    except Exception:
                        pass

    # Cuentas bancarias de clientes y proveedores demo para reembolsos y transferencias
    demo_partners = Partner.search([("id", "!=", company.partner_id.id), ("is_company", "=", True)], limit=6)
    b_list = list(bank_recs.values())
    for idx, pt in enumerate(demo_partners, start=1):
        acc_no = f"4000-540-{idx:03d}-{pt.id:04d}"
        if not PartnerBank.search([("acc_number", "=", acc_no)], limit=1):
            PartnerBank.create(_valid_vals(PartnerBank, {
                "acc_number": acc_no,
                "bank_id": b_list[idx % len(b_list)].id,
                "partner_id": pt.id,
                "acc_holder_name": pt.name,
            }))


def _setup_pricelists_for_engineering_designs(env, schemes):
    """Crea Listas de Precios corporativas y mayoristas vinculadas a los productos de los Diseños de Ingeniería."""
    if "product.pricelist" not in env:
        return []
    Pricelist = env["product.pricelist"].sudo()
    PricelistItem = env["product.pricelist.item"].sudo() if "product.pricelist.item" in env else False
    Partner = env["res.partner"].sudo()
    currency = env.company.currency_id

    pl_specs = [
        ("Tarifa Corporativa Constructoras (12% Dcto. Diseños Ingeniería)", 12.0),
        ("Tarifa Distribuidor Mayorista Carpintería (18% Dcto.)", 18.0),
        ("Tarifa Licitaciones y Proyectos Especiales (8% Dcto.)", 8.0),
        ("Tarifa Mostrador / Residencial Directo (Precio Lista)", 0.0),
    ]
    created_pls = []
    for pl_name, disc_pct in pl_specs:
        pl = Pricelist.search([("name", "=", pl_name)], limit=1)
        if not pl:
            pl = Pricelist.create(_valid_vals(Pricelist, {
                "name": pl_name,
                "currency_id": currency.id,
                "active": True,
            }))
        if PricelistItem and disc_pct > 0 and not pl.item_ids:
            # Regla global sobre todos los productos y reglas específicas sobre los Diseños de Ingeniería
            PricelistItem.create(_valid_vals(PricelistItem, {
                "pricelist_id": pl.id,
                "applied_on": "3_global",
                "compute_price": "percentage",
                "percent_price": disc_pct,
            }))
            for sc in schemes[:8]:
                if sc.product_id:
                    PricelistItem.create(_valid_vals(PricelistItem, {
                        "pricelist_id": pl.id,
                        "applied_on": "1_product",
                        "product_tmpl_id": sc.product_id.product_tmpl_id.id,
                        "compute_price": "percentage",
                        "percent_price": disc_pct,
                    }))
        created_pls.append(pl)

    # Asignar listas de precios a clientes demo
    if created_pls and "property_product_pricelist" in Partner._fields:
        customers = Partner.search([("is_company", "=", True)], limit=8)
        for idx, cust in enumerate(customers):
            try:
                cust.property_product_pricelist = created_pls[idx % len(created_pls)].id
            except Exception:
                pass
    return created_pls


def _setup_sales_linked_to_engineering_designs(env, schemes, pricelists):
    """Crea Cotizaciones y Pedidos de Venta vinculados a los Diseños de Ingeniería simples y multicelda."""
    if "sale.order" not in env or not schemes:
        return []
    SaleOrder = env["sale.order"].sudo()
    SaleLine = env["sale.order.line"].sudo()
    Partner = env["res.partner"].sudo()
    PayTerm = env["account.payment.term"].sudo() if "account.payment.term" in env else False

    customers = Partner.search([("is_company", "=", True), ("id", "!=", env.company.partner_id.id)], limit=5)
    if not customers:
        customers = Partner.search([], limit=3)
    p_term = PayTerm.search([], limit=1) if PayTerm else False

    compound_schemes = [s for s in schemes if getattr(s, "is_compound_design", False)]
    simple_schemes = [s for s in schemes if not getattr(s, "is_compound_design", False)]
    ordered_pool = (compound_schemes + simple_schemes) or list(schemes)

    demo_orders_cfg = [
        ("DEMO-ING-540-001", "Edificio Torre Equipetrol - Cerramientos Multicelda L25 y M85", ordered_pool[:3], True),
        ("DEMO-ING-540-002", "Condominio Las Palmas - Portales M60 y Balconeras A85", ordered_pool[2:5] or ordered_pool[:2], True),
        ("DEMO-ING-540-003", "Centro Empresarial Urubó - Mamparas Corporativas y Ventanas L25", ordered_pool[4:7] or ordered_pool[:2], False),
    ]

    orders = []
    for idx, (client_ref, note_title, sc_subset, confirm_flag) in enumerate(demo_orders_cfg):
        so = SaleOrder.search([("client_order_ref", "=", client_ref)], limit=1)
        if not so and customers:
            partner = customers[idx % len(customers)]
            so_vals = {
                "partner_id": partner.id,
                "client_order_ref": client_ref,
                "note": note_title,
            }
            if pricelists:
                so_vals["pricelist_id"] = pricelists[idx % len(pricelists)].id
            if p_term:
                so_vals["payment_term_id"] = p_term.id
            so = SaleOrder.create(_valid_vals(SaleOrder, so_vals))

            for s_idx, sc in enumerate(sc_subset, start=1):
                if not sc.product_id:
                    continue
                w_val = float(getattr(sc, "width_mm", 0.0) or getattr(sc, "width", 0.0) or 2400.0)
                h_val = float(getattr(sc, "height_mm", 0.0) or getattr(sc, "height", 0.0) or 1800.0)
                price = float(getattr(sc, "suggested_price", 0.0) or sc.product_id.lst_price or 1850.0)
                line_vals = {
                    "order_id": so.id,
                    "product_id": sc.product_id.id,
                    "name": f"{sc.name} [{int(w_val)}x{int(h_val)} mm - Vano #{s_idx}]",
                    "product_uom_qty": 2.0 if s_idx == 1 else 1.0,
                    "price_unit": price if price > 0 else 1850.0,
                    "scheme_id": sc.id,
                    "design_id": sc.id,
                    "innova_scheme_id": sc.id,
                    "width_mm": w_val,
                    "height_mm": h_val,
                }
                SaleLine.create(_valid_vals(SaleLine, line_vals))

            if confirm_flag and so.state in ("draft", "sent"):
                try:
                    so.action_confirm()
                except Exception as e:
                    _demo_logger.warning("Demo: aviso confirmando pedido %s: %s", client_ref, e)
        if so:
            orders.append(so)
    return orders


def _setup_invoices_credit_notes_and_refunds(env, schemes):
    """Crea Facturas de Cliente, Notas de Crédito (out_refund), Facturas de Proveedor y Reembolsos (in_refund)."""
    if "account.move" not in env or not schemes:
        return
    Move = env["account.move"].sudo()
    Partner = env["res.partner"].sudo()
    Product = env["product.product"].sudo()

    customers = Partner.search([("is_company", "=", True), ("id", "!=", env.company.partner_id.id)], limit=4)
    if not customers:
        return

    sc_main = schemes[0]
    sc_sec = schemes[min(1, len(schemes) - 1)]
    prod_main = sc_main.product_id
    prod_sec = sc_sec.product_id or prod_main

    # 1. Factura de Cliente Validada (out_invoice) por Diseños de Ingeniería
    inv_ref = "FAC-DEMO-540-001"
    cust_inv = Move.search([("ref", "=", inv_ref), ("move_type", "=", "out_invoice")], limit=1)
    if not cust_inv and prod_main:
        try:
            cust_inv = Move.create(_valid_vals(Move, {
                "move_type": "out_invoice",
                "partner_id": customers[0].id,
                "ref": inv_ref,
                "invoice_date": fields.Date.today(),
                "invoice_line_ids": [
                    (0, 0, _valid_vals(env["account.move.line"], {
                        "product_id": prod_main.id,
                        "name": f"Suministro e Instalación: {sc_main.name} (2400x1800 mm)",
                        "quantity": 3.0,
                        "price_unit": float(getattr(sc_main, "suggested_price", 0.0) or 2450.0),
                    })),
                    (0, 0, _valid_vals(env["account.move.line"], {
                        "product_id": prod_sec.id,
                        "name": f"Cerramiento Adicional: {sc_sec.name}",
                        "quantity": 2.0,
                        "price_unit": float(getattr(sc_sec, "suggested_price", 0.0) or 1950.0),
                    })),
                ],
            }))
            cust_inv.action_post()
        except Exception as e:
            _demo_logger.warning("Demo: aviso creando factura cliente: %s", e)

    # 2. Nota de Crédito de Cliente (out_refund) vinculada al Diseño de Ingeniería
    cn_ref = "NC-CLI-540-001 (Descuento / Ajuste de Vano en Obra)"
    cust_cn = Move.search([("ref", "=", cn_ref), ("move_type", "=", "out_refund")], limit=1)
    if not cust_cn and prod_main:
        try:
            cn_vals = {
                "move_type": "out_refund",
                "partner_id": customers[0].id,
                "ref": cn_ref,
                "invoice_date": fields.Date.today(),
                "reversed_entry_id": cust_inv.id if cust_inv and cust_inv.state == "posted" else False,
                "invoice_line_ids": [
                    (0, 0, _valid_vals(env["account.move.line"], {
                        "product_id": prod_main.id,
                        "name": f"Nota de Crédito / Bonificación por Ajuste de Medida en Obra: {sc_main.name}",
                        "quantity": 1.0,
                        "price_unit": 480.0,
                    })),
                ],
            }
            cust_cn = Move.create(_valid_vals(Move, cn_vals))
            cust_cn.action_post()
        except Exception as e:
            _demo_logger.warning("Demo: aviso creando nota de crédito cliente: %s", e)

    # 3. Factura de Proveedor (in_invoice) y Reembolso de Proveedor (in_refund) sobre Perfiles y Vidrios de Receta
    alu_prod = Product.search([("default_code", "=ilike", "ALU-L25-%")], limit=1) or prod_main
    glass_prod = Product.search([("default_code", "=ilike", "VID-%")], limit=1) or prod_sec
    supplier = customers[-1]

    bill_ref = "COMPRA-PROV-ALU-540-001"
    sup_bill = Move.search([("ref", "=", bill_ref), ("move_type", "=", "in_invoice")], limit=1)
    if not sup_bill and alu_prod:
        try:
            sup_bill = Move.create(_valid_vals(Move, {
                "move_type": "in_invoice",
                "partner_id": supplier.id,
                "ref": bill_ref,
                "invoice_date": fields.Date.today(),
                "invoice_line_ids": [
                    (0, 0, _valid_vals(env["account.move.line"], {
                        "product_id": alu_prod.id,
                        "name": f"Lote Barras Aluminio 6m Serie L25 ({alu_prod.display_name})",
                        "quantity": 80.0,
                        "price_unit": 145.0,
                    })),
                    (0, 0, _valid_vals(env["account.move.line"], {
                        "product_id": glass_prod.id,
                        "name": f"Planchas de Vidrio 3600x2500 mm ({glass_prod.display_name})",
                        "quantity": 45.0,
                        "price_unit": 190.0,
                    })),
                ],
            }))
            sup_bill.action_post()
        except Exception as e:
            _demo_logger.warning("Demo: aviso creando factura proveedor: %s", e)

    refund_ref = "REEMBOLSO-PROV-540-001 (Devolución Barras con Defecto de Pintura)"
    sup_refund = Move.search([("ref", "=", refund_ref), ("move_type", "=", "in_refund")], limit=1)
    if not sup_refund and alu_prod:
        try:
            sup_refund = Move.create(_valid_vals(Move, {
                "move_type": "in_refund",
                "partner_id": supplier.id,
                "ref": refund_ref,
                "invoice_date": fields.Date.today(),
                "reversed_entry_id": sup_bill.id if sup_bill and sup_bill.state == "posted" else False,
                "invoice_line_ids": [
                    (0, 0, _valid_vals(env["account.move.line"], {
                        "product_id": alu_prod.id,
                        "name": f"Reembolso / Nota de Crédito de Proveedor por 4 Barras Dañadas ({alu_prod.display_name})",
                        "quantity": 4.0,
                        "price_unit": 145.0,
                    })),
                ],
            }))
            sup_refund.action_post()
        except Exception as e:
            _demo_logger.warning("Demo: aviso creando reembolso de proveedor: %s", e)


def _innova_demo_master_sync(env):
    """Punto de entrada maestro para instalar o actualizar todos los datos relacionados en innova_pro_demo_data."""
    schemes = _ensure_enterprise_engineering_designs(env)
    _setup_bolivian_banks_and_accounts(env)
    pricelists = _setup_pricelists_for_engineering_designs(env, schemes)
    _setup_sales_linked_to_engineering_designs(env, schemes, pricelists)
    _setup_invoices_credit_notes_and_refunds(env, schemes)
    return True



_prev_post_init_hook = post_init_hook
def post_init_hook(*args, **kwargs):
    res = _prev_post_init_hook(*args, **kwargs)
    env = args[0] if len(args) == 1 and hasattr(args[0], "cr") else api.Environment(args[0], SUPERUSER_ID, {})
    _innova_demo_master_sync(env)
    return res
