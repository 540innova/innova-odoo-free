# -*- coding: utf-8 -*-
from datetime import timedelta
import logging
from odoo import api, fields, models, Command

_logger = logging.getLogger(__name__)


class PharmacyDemoLoader(models.AbstractModel):
    _name = 'pharmacy.demo.loader'
    _description = 'Cargador Idempotente de Datos Demo para Farmacia Express'

    @api.model
    def action_load_full_pharmacy_demo(self):
        company = self.env.company
        today = fields.Date.context_today(self)
        now = fields.Datetime.now()

        uoms = self._ensure_pharmacy_uoms()
        categories = self._ensure_automated_categories(company)
        wh_central, wh_norte = self._ensure_pharmacy_branches(company)
        self._ensure_pharmacy_pos(company, wh_central)
        products_map = self._ensure_pharmaceutical_products(
            company, categories, uoms, wh_central, wh_norte, now
        )
        self._ensure_accounting_and_commercial_flows(
            company, products_map, wh_central, wh_norte, today
        )
        _logger.info('[innova_farmacia_datos_demo] Carga integral completada.')
        return True

    def _ensure_pharmacy_uoms(self):
        UomCat = self.env['uom.category'].sudo()
        Uom = self.env['uom.uom'].sudo()

        cat = UomCat.search([('name', 'ilike', 'Presentación Farmacéutica')], limit=1)
        if not cat:
            cat = UomCat.search([('name', 'ilike', 'Pharmacy Packaging')], limit=1)
        if not cat:
            cat = UomCat.create({'name': 'Presentación Farmacéutica'})

        def get_or_create_uom(name, uom_type, factor_inv=1.0, rounding=0.01):
            rec = Uom.search([('name', '=', name), ('category_id', '=', cat.id)], limit=1)
            if not rec:
                vals = {
                    'name': name,
                    'category_id': cat.id,
                    'uom_type': uom_type,
                    'rounding': rounding,
                }
                if uom_type == 'bigger':
                    vals['factor_inv'] = factor_inv
                elif uom_type == 'smaller':
                    vals['factor'] = factor_inv
                rec = Uom.create(vals)
            return rec

        uom_unit = Uom.search([('category_id', '=', cat.id), ('uom_type', '=', 'reference')], limit=1)
        if not uom_unit:
            uom_unit = get_or_create_uom('Unidad / Comprimido', 'reference', 1.0)

        return {
            'unit': uom_unit,
            'blister_10': get_or_create_uom('Blíster (10 Unidades)', 'bigger', 10.0),
            'box_20': get_or_create_uom('Caja (20 Unidades)', 'bigger', 20.0),
            'box_30': get_or_create_uom('Caja (30 Unidades)', 'bigger', 30.0),
            'box_100': get_or_create_uom('Caja Hospitalaria (100 Unidades)', 'bigger', 100.0),
            'bottle_120': get_or_create_uom('Frasco 120 mL', 'bigger', 1.0),
            'ampoule': get_or_create_uom('Ampolla / Vial', 'bigger', 1.0),
        }

    def _get_or_create_account(self, company, code, name, account_type):
        Account = self.env['account.account'].sudo()
        acc = Account.search([('code', '=', code), ('company_id', '=', company.id)], limit=1)
        if not acc:
            acc = Account.create({
                'code': code,
                'name': name,
                'account_type': account_type,
                'company_id': company.id,
            })
        return acc

    def _ensure_automated_categories(self, company):
        Category = self.env['product.category'].sudo()
        Journal = self.env['account.journal'].sudo()

        # Garantizar 3 cuentas DISTINTAS (Valoracion != Entrada != Salida)
        acc_val = self._get_or_create_account(company, '11401', 'Inventario de Mercaderías Farmacia', 'asset_current')
        acc_in = self._get_or_create_account(company, '21199', 'Provisión Recepción de Mercaderías (Entrada Puente)', 'liability_current')
        acc_out = self._get_or_create_account(company, '11499', 'Costo de Mercaderías Entregadas (Salida Puente)', 'asset_current')
        acc_inc = self._get_or_create_account(company, '41101', 'Ventas de Mercaderías Farmacia', 'income')
        acc_exp = self._get_or_create_account(company, '51101', 'Costo de Mercadería Vendida', 'expense_direct_cost')

        stj = Journal.search([('code', '=', 'STJ'), ('company_id', '=', company.id)], limit=1)
        if not stj:
            stj = Journal.create({
                'name': 'Valuación de Inventario Farmacia',
                'code': 'STJ',
                'type': 'general',
                'company_id': company.id,
                'show_on_dashboard': False,
            })

        cat_specs = [
            ('analgesicos', 'Analgésicos y Antiinflamatorios'),
            ('antibioticos', 'Antibióticos y Antiinfecciosos'),
            ('cardio_cronico', 'Cardiología y Crónicos'),
            ('cadena_frio', 'Cadena de Frío y Biológicos (2-8°C)'),
            ('controlados', 'Psicotrópicos y Sustancias Controladas'),
            ('dermocosmetica', 'Dermocosmética e Higiene'),
            ('insumos', 'Dispositivos Médicos e Insumos'),
        ]

        result = {}
        for key, name in cat_specs:
            cat = Category.search([('name', '=', name)], limit=1)
            vals = {
                'name': name,
                'property_cost_method': 'average',
                'property_valuation': 'real_time',
                'property_account_income_categ_id': acc_inc.id,
                'property_account_expense_categ_id': acc_exp.id,
            }
            if 'property_stock_valuation_account_id' in Category._fields:
                vals.update({
                    'property_stock_valuation_account_id': acc_val.id,
                    'property_stock_account_input_categ_id': acc_in.id,
                    'property_stock_account_output_categ_id': acc_out.id,
                    'property_stock_journal': stj.id,
                })
            if not cat:
                cat = Category.create(vals)
            else:
                cat.write(vals)
            result[key] = cat
        return result

    def _ensure_pharmacy_branches(self, company):
        Warehouse = self.env['stock.warehouse'].sudo()
        wh_central = Warehouse.search([('code', '=', 'FCH'), ('company_id', '=', company.id)], limit=1)
        if not wh_central:
            wh_central = Warehouse.search([('company_id', '=', company.id)], limit=1)
            if wh_central:
                wh_central.write({
                    'name': 'Farmacia Central Santa Cruz (Hub)',
                    'is_pharmacy_branch': True,
                    'is_central_distribution_hub': True,
                    'branch_sanitary_license': 'SEDES-SCZ-001-2026',
                    'authorized_controlled_substances': True,
                    'branch_fiscal_code': '0',
                })
        if wh_central:
            wh_central.action_configure_pharmacy_zones()

        wh_norte = Warehouse.search([('code', '=', 'FSN'), ('company_id', '=', company.id)], limit=1)
        if not wh_norte:
            wh_norte = Warehouse.create({
                'name': 'Farmacia Sucursal Equipetrol Norte',
                'code': 'FSN',
                'company_id': company.id,
                'is_pharmacy_branch': True,
                'is_central_distribution_hub': False,
                'branch_sanitary_license': 'SEDES-SCZ-002-2026',
                'authorized_controlled_substances': True,
                'branch_fiscal_code': '1',
            })
        wh_norte.action_configure_pharmacy_zones()
        return wh_central, wh_norte

    def _ensure_pharmacy_pos(self, company, wh_central):
        PosConfig = self.env['pos.config'].sudo()
        PosCategory = self.env['pos.category'].sudo()

        for cat_name in [
            'Analgésicos', 'Antibióticos', 'Crónicos',
            'Cadena de Frío', 'Controlados', 'Dermocosmética', 'Insumos'
        ]:
            if not PosCategory.search([('name', '=', cat_name)], limit=1):
                PosCategory.create({'name': cat_name})

        pos_cfg = PosConfig.search([('company_id', '=', company.id), ('has_active_session', '=', False)], limit=1)
        if not pos_cfg:
            pos_cfg = PosConfig.search([('name', '=', 'Farmacia Express POS (Demo)'), ('company_id', '=', company.id)], limit=1)
        if not pos_cfg:
            create_vals = {
                'name': 'Farmacia Express POS (Demo)',
                'company_id': company.id,
                'is_pharmacy_pos': True,
                'pos_fiscal_code': '001',
                'enforce_prescription_validation': True,
                'allow_cross_branch_lookup': True,
            }
            if wh_central and wh_central.pos_type_id:
                create_vals['picking_type_id'] = wh_central.pos_type_id.id
            pos_cfg = PosConfig.create(create_vals)
        elif not pos_cfg.has_active_session:
            vals = {
                'is_pharmacy_pos': True,
                'pos_fiscal_code': '001',
                'enforce_prescription_validation': True,
                'allow_cross_branch_lookup': True,
            }
            if wh_central and wh_central.pos_type_id:
                vals['picking_type_id'] = wh_central.pos_type_id.id
            pos_cfg.write(vals)
        return pos_cfg

    def _ensure_pharmaceutical_products(self, company, categories, uoms, wh_central, wh_norte, now):
        Product = self.env['product.product'].sudo()
        Lot = self.env['stock.lot'].sudo()
        Quant = self.env['stock.quant'].sudo()
        PosCategory = self.env['pos.category'].sudo()

        ref = lambda xmlid: self.env.ref(f'innova_farmacia_datos_demo.{xmlid}', raise_if_not_found=False)

        specs = [
            ('FAR-001', '7771000000011', 'Paracetamol 500mg (Comprimidos)', 'analgesicos', 'Analgésicos', 1.50, 0.65, uoms['unit'], ref('ing_paracetamol'), ref('lab_inti'), ref('form_comprimido'), '500 mg', 'NN-2026-1001', 'N02BE01', 'ambient', False, False, True, 1.50, 'essential_medicine', 500.0, 200.0, 540),
            ('FAR-002', '7771000000028', 'Ibuprofeno 400mg Forte', 'analgesicos', 'Analgésicos', 2.50, 1.10, uoms['unit'], ref('ing_ibuprofeno'), ref('lab_bago'), ref('form_comprimido'), '400 mg', 'NN-2026-1002', 'M01AE01', 'ambient', False, False, True, 2.50, 'essential_medicine', 400.0, 150.0, 480),
            ('FAR-003', '7771000000035', 'Dolorsan Compuesto Blíster x10', 'analgesicos', 'Analgésicos', 18.00, 9.50, uoms['blister_10'], ref('ing_paracetamol'), ref('lab_inti'), ref('form_comprimido'), '500 mg / 50 mg', 'NN-2026-1003', 'N02BE51', 'ambient', False, False, True, 2.00, 'standard_medicine', 120.0, 60.0, 365),
            ('FAR-004', '7771000000042', 'Amoxicilina 500mg Cápsulas', 'antibioticos', 'Antibióticos', 3.50, 1.60, uoms['unit'], ref('ing_amoxicilina'), ref('lab_cofar'), ref('form_capsula'), '500 mg', 'NN-2026-2001', 'J01CA04', 'ambient', True, False, True, 3.50, 'essential_medicine', 350.0, 120.0, 420),
            ('FAR-005', '7771000000059', 'Azitromicina 500mg', 'antibioticos', 'Antibióticos', 12.00, 5.80, uoms['unit'], ref('ing_azitromicina'), ref('lab_bago'), ref('form_comprimido'), '500 mg', 'NN-2026-2002', 'J01FA10', 'ambient', True, False, True, 12.00, 'essential_medicine', 180.0, 75.0, 390),
            ('FAR-006', '7771000000066', 'Amoxicilina Suspensión 250mg/5mL', 'antibioticos', 'Antibióticos', 38.00, 19.00, uoms['bottle_120'], ref('ing_amoxicilina'), ref('lab_inti'), ref('form_jarabe'), '250 mg / 5 mL', 'NN-2026-2003', 'J01CA04', 'ambient', True, False, False, 0.0, 'essential_medicine', 90.0, 40.0, 300),
            ('FAR-007', '7771000000073', 'Losartán Potásico 50mg', 'cardio_cronico', 'Crónicos', 2.80, 1.25, uoms['unit'], ref('ing_losartan'), ref('lab_roemmers'), ref('form_comprimido'), '50 mg', 'II-2026-3001', 'C09CA01', 'ambient', True, False, True, 2.80, 'essential_medicine', 450.0, 180.0, 600),
            ('FAR-008', '7771000000080', 'Metformina 850mg', 'cardio_cronico', 'Crónicos', 2.20, 0.95, uoms['unit'], ref('ing_metformina'), ref('lab_bago'), ref('form_comprimido'), '850 mg', 'NN-2026-3002', 'A10BA02', 'ambient', True, False, True, 2.20, 'essential_medicine', 400.0, 160.0, 550),
            ('FAR-009', '7771000000097', 'Omeprazol 20mg Gastro-Resistente', 'cardio_cronico', 'Crónicos', 2.00, 0.80, uoms['unit'], ref('ing_omeprazol'), ref('lab_cofar'), ref('form_capsula'), '20 mg', 'NN-2026-3003', 'A02BC01', 'ambient', False, False, True, 2.00, 'essential_medicine', 500.0, 220.0, 500),
            ('FAR-010', '7771000000103', 'Insulina Glargina 100 UI/mL Lapicera (Frío 2-8°C)', 'cadena_frio', 'Cadena de Frío', 245.00, 155.00, uoms['ampoule'], ref('ing_insulina_glargina'), ref('lab_sanofi'), ref('form_inyectable'), '100 UI / mL', 'II-2026-4001', 'A10AE04', 'refrigerated_2_8', True, False, False, 0.0, 'essential_medicine', 45.0, 18.0, 270),
            ('FAR-011', '7771000000110', 'Vacuna Antitetánica Adsorbida Vial (Frío 2-8°C)', 'cadena_frio', 'Cadena de Frío', 65.00, 34.00, uoms['ampoule'], False, ref('lab_sanofi'), ref('form_inyectable'), '40 UI / 0.5 mL', 'II-2026-4002', 'J07AM01', 'refrigerated_2_8', True, False, False, 0.0, 'essential_medicine', 60.0, 25.0, 320),
            ('FAR-012', '7771000000127', 'Clonazepam 2mg (Psicotrópico Controlado)', 'controlados', 'Controlados', 4.50, 1.90, uoms['unit'], ref('ing_clonazepam'), ref('lab_roemmers'), ref('form_comprimido'), '2 mg', 'II-2026-5001', 'N03AE01', 'ambient', True, True, True, 4.50, 'essential_medicine', 200.0, 60.0, 450),
            ('FAR-013', '7771000000134', 'Diazepam 10mg Ampolla Inyectable (Controlado)', 'controlados', 'Controlados', 14.00, 6.20, uoms['ampoule'], ref('ing_diazepam'), ref('lab_inti'), ref('form_inyectable'), '10 mg / 2 mL', 'NN-2026-5002', 'N05BA01', 'ambient', True, True, False, 0.0, 'essential_medicine', 100.0, 30.0, 410),
            ('FAR-014', '7771000000141', 'Protector Solar Dermatológico FPS 50+ 50mL', 'dermocosmetica', 'Dermocosmética', 165.00, 92.00, uoms['unit'], False, ref('lab_bago'), ref('form_crema'), 'FPS 50+ UVA/UVB', 'NSOC-2026-6001', 'D02BA', 'ambient', False, False, False, 0.0, 'cosmetic_hygiene', 55.0, 25.0, 720),
            ('FAR-015', '7771000000158', 'Crema Regeneradora Dexpantenol 5% 30g', 'dermocosmetica', 'Dermocosmética', 58.00, 29.00, uoms['unit'], False, ref('lab_roemmers'), ref('form_crema'), '5%', 'NN-2026-6002', 'D03AX03', 'ambient', False, False, False, 0.0, 'cosmetic_hygiene', 70.0, 30.0, 650),
            ('FAR-016', '7771000000165', 'Tensiómetro Digital de Brazo Clínico', 'insumos', 'Insumos', 320.00, 185.00, uoms['unit'], False, ref('lab_inti'), False, 'Automático Oscilométrico', 'DM-2026-7001', 'V07AB', 'ambient', False, False, False, 0.0, 'medical_device', 25.0, 10.0, 1800),
        ]

        products_map = {}
        for (code, barcode, name, cat_k, pos_cat_n, l_price, s_price, uom_r, ing, lab, form, conc, reg, atc, storage, rx, ctrl, frac, f_price, fiscal, qty_c, qty_n, exp_days) in specs:
            pos_cat = PosCategory.search([('name', '=', pos_cat_n)], limit=1)
            prod = Product.search([('default_code', '=', code)], limit=1)
            tmpl_vals = {
                'name': name,
                'default_code': code,
                'barcode': barcode,
                'type': 'product',
                'tracking': 'lot',
                'use_expiration_date': True,
                'categ_id': categories[cat_k].id,
                'uom_id': uom_r.id,
                'uom_po_id': uom_r.id,
                'list_price': l_price,
                'standard_price': s_price,
                'available_in_pos': True,
                'sale_ok': True,
                'purchase_ok': True,
                'is_pharmaceutical': True,
                'concentration': conc,
                'sanitary_registration': reg,
                'atc_code': atc,
                'storage_condition': storage,
                'requires_prescription': rx,
                'is_controlled_substance': ctrl,
                'allow_fractionation': frac,
                'fraction_unit_price': f_price,
                'fiscal_pharma_classification': fiscal,
            }
            if pos_cat and 'pos_categ_ids' in Product._fields:
                tmpl_vals['pos_categ_ids'] = [Command.set([pos_cat.id])]
            if ing:
                tmpl_vals['active_ingredient_ids'] = [Command.set([ing.id])]
            if lab:
                tmpl_vals['laboratory_id'] = lab.id
            if form:
                tmpl_vals['dosage_form_id'] = form.id

            if not prod:
                prod = Product.create(tmpl_vals)
            else:
                prod.product_tmpl_id.write(tmpl_vals)

            lot_main = Lot.search([('name', '=', f'L-{code}-2027'), ('product_id', '=', prod.id)], limit=1)
            if not lot_main:
                lot_main = Lot.create({
                    'name': f'L-{code}-2027',
                    'product_id': prod.id,
                    'company_id': company.id,
                    'expiration_date': now + timedelta(days=exp_days),
                    'alert_date': now + timedelta(days=max(30, exp_days - 90)),
                })

            lot_alert = Lot.search([('name', '=', f'L-{code}-ALERTA'), ('product_id', '=', prod.id)], limit=1)
            if not lot_alert:
                lot_alert = Lot.create({
                    'name': f'L-{code}-ALERTA',
                    'product_id': prod.id,
                    'company_id': company.id,
                    'expiration_date': now + timedelta(days=45),
                    'alert_date': now,
                })

            if wh_central:
                loc_c = (
                    wh_central.cold_storage_location_id
                    if storage == 'refrigerated_2_8' and wh_central.cold_storage_location_id
                    else (wh_central.controlled_vault_location_id if ctrl and wh_central.controlled_vault_location_id else wh_central.lot_stock_id)
                )
                if not Quant.search_count([('product_id', '=', prod.id), ('location_id', '=', loc_c.id)]):
                    Quant._update_available_quantity(prod, loc_c, qty_c, lot_id=lot_main)
                    Quant._update_available_quantity(prod, loc_c, 10.0, lot_id=lot_alert)

            if wh_norte:
                loc_n = (
                    wh_norte.cold_storage_location_id
                    if storage == 'refrigerated_2_8' and wh_norte.cold_storage_location_id
                    else (wh_norte.controlled_vault_location_id if ctrl and wh_norte.controlled_vault_location_id else wh_norte.lot_stock_id)
                )
                if not Quant.search_count([('product_id', '=', prod.id), ('location_id', '=', loc_n.id)]):
                    Quant._update_available_quantity(prod, loc_n, qty_n, lot_id=lot_main)

            products_map[code] = {'product': prod, 'lot_main': lot_main, 'lot_alert': lot_alert}

        return products_map

    def _ensure_accounting_and_commercial_flows(self, company, products_map, wh_central, wh_norte, today):
        Move = self.env['account.move'].sudo()
        Payment = self.env['account.payment'].sudo()
        Journal = self.env['account.journal'].sudo()
        Prescription = self.env['pharmacy.prescription'].sudo()
        Transfer = self.env['pharmacy.interbranch.transfer'].sudo()

        vendor_inti = self.env.ref('innova_farmacia_datos_demo.partner_vendor_inti', raise_if_not_found=False)
        vendor_bago = self.env.ref('innova_farmacia_datos_demo.partner_vendor_bago', raise_if_not_found=False)
        cust_clinica = self.env.ref('innova_farmacia_datos_demo.partner_customer_clinica', raise_if_not_found=False)
        cust_paciente = self.env.ref('innova_farmacia_datos_demo.partner_customer_paciente', raise_if_not_found=False)

        tax_sale = self.env['account.tax'].sudo().search([('type_tax_use', '=', 'sale'), ('amount', '=', 13.0), ('company_id', '=', company.id)], limit=1)
        tax_purch = self.env['account.tax'].sudo().search([('type_tax_use', '=', 'purchase'), ('amount', '=', 13.0), ('company_id', '=', company.id)], limit=1)

        sale_journal = Journal.search([('type', '=', 'sale'), ('company_id', '=', company.id)], limit=1)
        purch_journal = Journal.search([('type', '=', 'purchase'), ('company_id', '=', company.id)], limit=1)
        bank_journal = Journal.search([('type', '=', 'bank'), ('company_id', '=', company.id)], limit=1)
        cash_journal = Journal.search([('type', '=', 'cash'), ('company_id', '=', company.id)], limit=1)
        misc_journal = Journal.search([('type', '=', 'general'), ('company_id', '=', company.id)], limit=1)

        rx1 = Prescription.search([('external_prescription_number', '=', 'RX-SCZ-2026-001')], limit=1)
        if not rx1 and wh_central:
            rx1 = Prescription.create({
                'external_prescription_number': 'RX-SCZ-2026-001',
                'prescription_date': today - timedelta(days=2),
                'doctor_name': 'Dra. Valeria Fernández Suárez',
                'doctor_license': 'MP-CB-8841',
                'patient_name': 'Roberto Carlos Mamani Quispe',
                'patient_id_number': '5489210 SC',
                'diagnosis_notes': 'Tratamiento ambulatorio controlado: 1 comprimido cada 12 horas por 15 días.',
                'warehouse_id': wh_central.id,
                'company_id': company.id,
                'state': 'dispensed',
            })

        if vendor_inti and purch_journal and not Move.search([('ref', '=', 'FAC-COMP-INTI-001')], limit=1):
            p1 = products_map['FAR-001']['product']
            p6 = products_map['FAR-006']['product']
            bill_1 = Move.create({
                'move_type': 'in_invoice',
                'partner_id': vendor_inti.id,
                'journal_id': purch_journal.id,
                'invoice_date': today - timedelta(days=10),
                'date': today - timedelta(days=10),
                'ref': 'FAC-COMP-INTI-001',
                'invoice_line_ids': [
                    Command.create({'product_id': p1.id, 'quantity': 300.0, 'price_unit': 0.65, 'tax_ids': [Command.set(tax_purch.ids)] if tax_purch else []}),
                    Command.create({'product_id': p6.id, 'quantity': 50.0, 'price_unit': 19.00, 'tax_ids': [Command.set(tax_purch.ids)] if tax_purch else []}),
                ],
            })
            bill_1.action_post()
            if bank_journal:
                Payment.create({
                    'payment_type': 'outbound',
                    'partner_type': 'supplier',
                    'partner_id': vendor_inti.id,
                    'amount': bill_1.amount_total,
                    'date': today - timedelta(days=8),
                    'journal_id': bank_journal.id,
                    'ref': 'PAGO-PROV-INTI-001',
                }).action_post()

        if vendor_bago and purch_journal and not Move.search([('ref', '=', 'FAC-COMP-BAGO-002')], limit=1):
            p2 = products_map['FAR-002']['product']
            p5 = products_map['FAR-005']['product']
            Move.create({
                'move_type': 'in_invoice',
                'partner_id': vendor_bago.id,
                'journal_id': purch_journal.id,
                'invoice_date': today - timedelta(days=6),
                'date': today - timedelta(days=6),
                'ref': 'FAC-COMP-BAGO-002',
                'invoice_line_ids': [
                    Command.create({'product_id': p2.id, 'quantity': 250.0, 'price_unit': 1.10, 'tax_ids': [Command.set(tax_purch.ids)] if tax_purch else []}),
                    Command.create({'product_id': p5.id, 'quantity': 100.0, 'price_unit': 5.80, 'tax_ids': [Command.set(tax_purch.ids)] if tax_purch else []}),
                ],
            }).action_post()

        if cust_clinica and sale_journal and not Move.search([('ref', '=', 'VTA-CLINICA-2026-001')], limit=1):
            p10 = products_map['FAR-010']['product']
            p16 = products_map['FAR-016']['product']
            inv_vals = {
                'move_type': 'out_invoice',
                'partner_id': cust_clinica.id,
                'journal_id': sale_journal.id,
                'invoice_date': today - timedelta(days=4),
                'date': today - timedelta(days=4),
                'ref': 'VTA-CLINICA-2026-001',
                'pharmacy_branch_fiscal_code': '0',
                'pharmacy_pos_fiscal_code': '001',
                'invoice_line_ids': [
                    Command.create({'product_id': p10.id, 'quantity': 5.0, 'price_unit': 245.00, 'pharmacy_lot_number': products_map['FAR-010']['lot_main'].name, 'pharmacy_sanitary_reg': p10.sanitary_registration, 'tax_ids': [Command.set(tax_sale.ids)] if tax_sale else []}),
                    Command.create({'product_id': p16.id, 'quantity': 3.0, 'price_unit': 320.00, 'pharmacy_lot_number': products_map['FAR-016']['lot_main'].name, 'pharmacy_sanitary_reg': p16.sanitary_registration, 'tax_ids': [Command.set(tax_sale.ids)] if tax_sale else []}),
                ],
            }
            if 'tipo_factura_bo' in Move._fields:
                inv_vals['tipo_factura_bo'] = 'computarizada'
            inv_1 = Move.create(inv_vals)
            inv_1.action_post()
            if bank_journal:
                Payment.create({
                    'payment_type': 'inbound',
                    'partner_type': 'customer',
                    'partner_id': cust_clinica.id,
                    'amount': inv_1.amount_total,
                    'date': today - timedelta(days=3),
                    'journal_id': bank_journal.id,
                    'ref': 'COBRO-CLINICA-001',
                }).action_post()

        if cust_paciente and sale_journal and not Move.search([('ref', '=', 'VTA-PACIENTE-2026-002')], limit=1):
            p14 = products_map['FAR-014']['product']
            p15 = products_map['FAR-015']['product']
            inv_2_vals = {
                'move_type': 'out_invoice',
                'partner_id': cust_paciente.id,
                'journal_id': sale_journal.id,
                'invoice_date': today - timedelta(days=2),
                'date': today - timedelta(days=2),
                'ref': 'VTA-PACIENTE-2026-002',
                'pharmacy_branch_fiscal_code': '0',
                'pharmacy_pos_fiscal_code': '001',
                'pharmacy_prescription_id': rx1.id if rx1 else False,
                'invoice_line_ids': [
                    Command.create({'product_id': p14.id, 'quantity': 2.0, 'price_unit': 165.00, 'pharmacy_lot_number': products_map['FAR-014']['lot_main'].name, 'pharmacy_sanitary_reg': p14.sanitary_registration, 'tax_ids': [Command.set(tax_sale.ids)] if tax_sale else []}),
                    Command.create({'product_id': p15.id, 'quantity': 1.0, 'price_unit': 58.00, 'pharmacy_lot_number': products_map['FAR-015']['lot_main'].name, 'pharmacy_sanitary_reg': p15.sanitary_registration, 'tax_ids': [Command.set(tax_sale.ids)] if tax_sale else []}),
                ],
            }
            if 'tipo_factura_bo' in Move._fields:
                inv_2_vals['tipo_factura_bo'] = 'computarizada'
            Move.create(inv_2_vals).action_post()

            if not Move.search([('ref', '=', 'REEMB-PACIENTE-2026-001')], limit=1):
                refund_vals = {
                    'move_type': 'out_refund',
                    'partner_id': cust_paciente.id,
                    'journal_id': sale_journal.id,
                    'invoice_date': today - timedelta(days=1),
                    'date': today - timedelta(days=1),
                    'ref': 'REEMB-PACIENTE-2026-001',
                    'invoice_line_ids': [
                        Command.create({'product_id': p15.id, 'quantity': 1.0, 'price_unit': 58.00, 'tax_ids': [Command.set(tax_sale.ids)] if tax_sale else []}),
                    ],
                }
                if 'tipo_factura_bo' in Move._fields:
                    refund_vals['tipo_factura_bo'] = 'computarizada'
                refund_move = Move.create(refund_vals)
                refund_move.action_post()
                if cash_journal or bank_journal:
                    Payment.create({
                        'payment_type': 'outbound',
                        'partner_type': 'customer',
                        'partner_id': cust_paciente.id,
                        'amount': refund_move.amount_total,
                        'date': today - timedelta(days=1),
                        'journal_id': (cash_journal or bank_journal).id,
                        'ref': 'DEVOLUCION-EFECTIVO-001',
                    }).action_post()

        if misc_journal and not Move.search([('ref', '=', 'ASIENTO-APERTURA-FARMACIA-2026')], limit=1):
            acc_bank = self._get_or_create_account(company, '11104', 'Bancos Moneda Nacional', 'asset_cash')
            acc_cap = self._get_or_create_account(company, '31101', 'Capital Social', 'equity')
            Move.create({
                'move_type': 'entry',
                'journal_id': misc_journal.id,
                'date': today.replace(day=1),
                'ref': 'ASIENTO-APERTURA-FARMACIA-2026',
                'line_ids': [
                    Command.create({'account_id': acc_bank.id, 'name': 'Aporte Capital de Trabajo Cadena Farmacia Express', 'debit': 150000.00, 'credit': 0.0}),
                    Command.create({'account_id': acc_cap.id, 'name': 'Capital Social Suscrito y Pagado', 'debit': 0.0, 'credit': 150000.00}),
                ],
            }).action_post()

        if wh_central and wh_norte and not Transfer.search([('notes', 'ilike', 'DEMO-TRASPASO-INICIAL')], limit=1):
            p1 = products_map['FAR-001']
            tr = Transfer.create({
                'source_warehouse_id': wh_central.id,
                'dest_warehouse_id': wh_norte.id,
                'notes': 'DEMO-TRASPASO-INICIAL: Reposición estándar entre Sucursal Central y Sucursal Norte.',
                'line_ids': [
                    Command.create({'product_id': p1['product'].id, 'lot_id': p1['lot_main'].id, 'qty_requested': 25.0, 'product_uom_id': p1['product'].uom_id.id}),
                ],
            })
            tr.action_approve_and_create_pickings()
            tr.action_mark_in_transit()
            tr.action_confirm_receipt()
