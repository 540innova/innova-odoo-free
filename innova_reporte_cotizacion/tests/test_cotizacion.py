# -*- coding: utf-8 -*-
import os
import re
from odoo.tests.common import TransactionCase

SVG_DIRTY = (
    '<svg viewBox="0 0 320 180" onclick="alert(1)">'
    '<script>var x=1;</script>'
    '<foreignObject><div>x</div></foreignObject>'
    '<rect stroke="currentColor" width="10" height="10"/>'
    '<text>A & B</text>'
    '</svg>'
)


class TestCotizacionConfig(TransactionCase):

    def setUp(self):
        super().setUp()
        self.Config = self.env["innova.cotizacion.config"]
        self.partner = self.env["res.partner"].create(
            {"name": "Cliente Cot"})
        self.order = self.env["sale.order"].create(
            {"partner_id": self.partner.id})

    def test_config_singleton_and_paperformat_sync(self):
        c1 = self.Config.get_config()
        c2 = self.Config.get_config()
        self.assertEqual(c1.id, c2.id)
        self.assertTrue(c1.show_svg)
        self.assertTrue(c1.show_qr)
        self.assertTrue(c1.group_by_location)
        self.assertEqual(c1.description_max_length, 80)
        c1.write({"paper_format": "Letter", "orientation": "portrait", "margin_top": 15.0})
        pf = self.env.ref("innova_reporte_cotizacion.paperformat_cotizacion_innova")
        self.assertEqual(pf.format, "Letter")
        self.assertEqual(pf.orientation, "Portrait")
        self.assertEqual(pf.margin_top, 15.0)

    def test_doc_title_by_state(self):
        self.assertEqual(self.order.get_innova_cotizacion_doc_title(),
                         "COTIZACION")
        self.order.state = "cancel"
        self.assertEqual(self.order.get_innova_cotizacion_doc_title(),
                         "COTIZACION ANULADA")

    def test_conditions_defensive(self):
        conds = self.order._get_cotizacion_conditions()
        self.assertTrue(any(c[0] == "Validez de la oferta" for c in conds))

    def test_amount_words_and_qr_modes(self):
        self.assertTrue(self.order.get_innova_cotizacion_amount_words())
        self.assertTrue(self.order.innova_cotizacion_trace_hash.startswith("INV-"))
        self.assertTrue(self.order._get_innova_cotizacion_qr_url().startswith("data:image/png;base64,"))

    def test_total_m2_and_op21_summary(self):
        self.assertEqual(self.order.get_innova_cotizacion_total_m2(), 0.0)
        summary = self.order.get_innova_cotizacion_op21_summary()
        self.assertIn("total_glass_kg", summary)

    def test_svg_hardening(self):
        line = self.env["sale.order.line"].new({})
        svg = line._harden_svg_for_pdf(
            line._sanitize_svg_for_pdf(SVG_DIRTY, "t1"), "t1")
        self.assertNotIn("<script>", svg.lower())
        self.assertNotIn("onclick", svg.lower())
        self.assertNotIn("currentColor", svg)
        self.assertIn("xmlns=", svg)
        self.assertTrue(line._svg_is_wellformed(svg))

    def test_wellformed_detection(self):
        line = self.env["sale.order.line"].new({})
        self.assertTrue(line._svg_is_wellformed(
            "<svg xmlns='http://www.w3.org/2000/svg'></svg>"))
        self.assertFalse(line._svg_is_wellformed("<svg><rect></svg>"))

    def test_render_minimal_order(self):
        report = self.env.ref(
            "innova_reporte_cotizacion.action_report_cotizacion_innova")
        html = report._render_qweb_html(
            report.report_name, self.order.ids)[0]
        self.assertIn(b"COTIZACION", html)

    def test_location_fallback_default(self):
        line = self.env["sale.order.line"].new({})
        self.assertEqual(line._get_cotizacion_location_name(), "S/U")

    def test_description_shortening(self):
        line = self.env["sale.order.line"].new({})
        line.name = "A" * 200 + "\nSegunda linea"
        result = line._format_description_short(80)
        self.assertLessEqual(len(result), 80)
        self.assertTrue(result.endswith("..."))

    def test_grouping_returns_list(self):
        self.assertIsInstance(
            self.order.get_order_lines_grouped_by_location(), list)

    def test_no_ghost_field_in_module_views(self):
        import odoo.addons.innova_reporte_cotizacion as mod
        root = os.path.dirname(mod.__file__)
        bad_fields = [
            'innova_ubicacion_id',
            'innova_ubicacion_tipo',
            'innova_ubicacion_caracts',
            'innova_ubicacion_resumen',
        ]
        views_dir = os.path.join(root, "views")
        if os.path.exists(views_dir):
            for fn in os.listdir(views_dir):
                if fn.endswith(".xml"):
                    with open(os.path.join(views_dir, fn),
                              encoding="utf-8") as fh:
                        content = fh.read()
                    for field in bad_fields:
                        pattern = (r'<field[^>]*name=["\']%s["\']'
                                   % re.escape(field))
                        self.assertFalse(
                            re.search(pattern, content),
                            "Campo fantasma %s en vista: %s" % (field, fn))

    def test_manifest_free_and_version_17_0_1_0_7(self):
        import ast
        import odoo.addons.innova_reporte_cotizacion as mod
        root = os.path.dirname(mod.__file__)
        with open(os.path.join(root, "__manifest__.py"), encoding="utf-8") as fh:
            manifest = ast.literal_eval(fh.read())
        self.assertEqual(manifest.get("version"), "17.0.1.0.7")
        self.assertEqual(float(manifest.get("price", -1)), 0.0)
        self.assertEqual(manifest.get("currency"), "USD")
        self.assertEqual(manifest.get("license"), "OPL-1")

    def test_compound_and_color_defensive_empty(self):
        line = self.env["sale.order.line"].new({"order_id": self.order.id, "name": "Abertura simple"})
        self.assertFalse(line._is_compound_line())
        cinfo = line._get_compound_info()
        self.assertFalse(cinfo["is_compound"])
        self.assertEqual(cinfo["panes"], 0)
        self.assertEqual(cinfo["glass_m2"], 0.0)
        col = line._get_cotizacion_color_info()
        self.assertEqual(col["name"], "")
        self.assertEqual(col["hex"], "")
        self.assertTrue(str(line._get_tc_clean_svg()).startswith("<svg"))
        summary = self.order.get_innova_cotizacion_op21_summary()
        self.assertIn("compound_total_panes", summary)
        self.assertIn("compound_total_glass_m2", summary)
        self.assertFalse(summary["has_compound_lines"])

    def test_compound_line_rendering_and_summary(self):
        product = self.env["product.product"].create({"name": "Ventana Compuesta Test", "type": "consu"})
        line_vals = {
            "order_id": self.order.id,
            "product_id": product.id,
            "name": "Ventana Compuesta Modular",
            "product_uom_qty": 1.0,
            "price_unit": 1500.0,
        }
        if "innova_is_compound" in self.env["sale.order.line"]._fields:
            line_vals["innova_is_compound"] = True
        if "innova_compound_summary" in self.env["sale.order.line"]._fields:
            line_vals["innova_compound_summary"] = "2 Fijos + 1 Corrediza"
        line = self.env["sale.order.line"].create(line_vals)

        if "innova_is_compound" in line._fields:
            self.assertTrue(line._is_compound_line())
            obs = line._get_tc_observation()
            if "innova_compound_summary" in line._fields:
                self.assertIn("2 Fijos + 1 Corrediza", obs)

        report_tab = self.env.ref("innova_reporte_cotizacion.action_report_cotizacion_innova")
        html_tab = report_tab._render_qweb_html(report_tab.report_name, self.order.ids)[0]
        self.assertIn(b"COTIZACION", html_tab)

        report_tc = self.env.ref("innova_reporte_cotizacion.action_report_cotizacion_tecnica_comercial")
        html_tc = report_tc._render_qweb_html(report_tc.report_name, self.order.ids)[0]
        self.assertTrue(len(html_tc) > 0)
