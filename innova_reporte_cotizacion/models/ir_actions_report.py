# -*- coding: utf-8 -*-
from odoo import models, api
import io
import os
import subprocess
import tempfile
import logging

_logger = logging.getLogger(__name__)


class IrActionsReportInnova(models.Model):
    _inherit = "ir.actions.report"

    def _innova_self_heal_before_pdf(self):
        try:
            empty_atts = self.env["ir.attachment"].sudo().search([
                ("res_model", "=", "sale.order"),
                ("mimetype", "=", "application/pdf"),
                ("file_size", "=", 0),
            ])
            if empty_atts:
                empty_atts.unlink()
        except Exception:
            pass
        try:
            configs = self.env["innova.cotizacion.config"].sudo().search([])
            for cfg in configs:
                vals = {}
                if cfg.paper_format not in ("A4", "Letter", "Legal"):
                    vals["paper_format"] = "A4"
                if cfg.orientation not in ("landscape", "portrait"):
                    vals["orientation"] = "landscape"
                if cfg.tc_paper_format not in ("A4", "Letter", "Legal"):
                    vals["tc_paper_format"] = "A4"
                if cfg.tc_orientation not in ("portrait", "landscape"):
                    vals["tc_orientation"] = "portrait"
                if not cfg.margin_top or cfg.margin_top <= 0:
                    vals["margin_top"] = 12.0
                if not cfg.margin_bottom or cfg.margin_bottom <= 0:
                    vals["margin_bottom"] = 18.0
                if not cfg.margin_left or cfg.margin_left <= 0:
                    vals["margin_left"] = 8.0
                if not cfg.margin_right or cfg.margin_right <= 0:
                    vals["margin_right"] = 8.0
                if not cfg.dpi or cfg.dpi < 72:
                    vals["dpi"] = 90
                if not cfg.qr_size_px or cfg.qr_size_px < 60:
                    vals["qr_size_px"] = 90
                if not cfg.qr_render_format:
                    vals["qr_render_format"] = "png_base64"
                if vals:
                    cfg.write(vals)
                else:
                    cfg._sync_paperformat()
        except Exception as e:
            _logger.warning("[Innova Cotizacion] Aviso en auto-saneamiento previo a PDF: %s", e)

    def _prepare_html(self, html, report_model=False):
        res = super()._prepare_html(html, report_model=report_model)
        if isinstance(res, tuple) and len(res) >= 5:
            bodies, res_ids, header, footer, specific_paperformat_args = res
            if not bodies and html:
                b_html = html.encode("utf-8") if isinstance(html, str) else html
                bodies = [b_html]
                return bodies, res_ids, header, footer, specific_paperformat_args
        return res

    def _innova_direct_wkhtmltopdf_fallback(self, html_bytes_list, landscape=True, page_size="A4"):
        if not html_bytes_list:
            return b""
        in_files = []
        out_path = None
        try:
            for b_content in html_bytes_list:
                raw = b_content.encode("utf-8") if isinstance(b_content, str) else b_content
                if b"<html" not in raw[:500].lower():
                    raw = (
                        b'<!DOCTYPE html><html><head><meta charset="utf-8"/></head><body>'
                        + raw
                        + b"</body></html>"
                    )
                f_in = tempfile.NamedTemporaryFile(suffix=".html", prefix="innova_cot_", delete=False)
                f_in.write(raw)
                f_in.close()
                in_files.append(f_in.name)

            f_out = tempfile.NamedTemporaryFile(suffix=".pdf", prefix="innova_out_", delete=False)
            f_out.close()
            out_path = f_out.name

            cmd = [
                "wkhtmltopdf",
                "--quiet",
                "--encoding", "utf-8",
                "--page-size", page_size if page_size in ("A4", "Letter", "Legal") else "A4",
                "--orientation", "Landscape" if landscape else "Portrait",
                "--margin-top", "10",
                "--margin-bottom", "12",
                "--margin-left", "10",
                "--margin-right", "10",
            ] + in_files + [out_path]
            subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=60)
            if os.path.exists(out_path) and os.path.getsize(out_path) > 100:
                with open(out_path, "rb") as fh:
                    return fh.read()
        except Exception as e:
            _logger.warning("[Innova Cotizacion] Fallback directo wkhtmltopdf aviso: %s", e)
        finally:
            for p in in_files:
                if p and os.path.exists(p):
                    try:
                        os.remove(p)
                    except Exception:
                        pass
            if out_path and os.path.exists(out_path):
                try:
                    os.remove(out_path)
                except Exception:
                    pass
        return b""

    @api.model
    def _run_wkhtmltopdf(
            self,
            bodies,
            report_ref=False,
            header=None,
            footer=None,
            landscape=False,
            specific_paperformat_args=None,
            set_viewport_size=False):
        pdf_content = b""
        try:
            pdf_content = super()._run_wkhtmltopdf(
                bodies,
                report_ref=report_ref,
                header=header,
                footer=footer,
                landscape=landscape,
                specific_paperformat_args=specific_paperformat_args,
                set_viewport_size=set_viewport_size,
            )
        except Exception as e:
            _logger.warning("[Innova Cotizacion] _run_wkhtmltopdf base lanzo excepcion, activando fallback: %s", e)
            pdf_content = b""

        if not pdf_content or len(pdf_content) < 100:
            _logger.info("[Innova Cotizacion] Activando motor directo wkhtmltopdf para evitar EmptyFileError")
            pdf_content = self._innova_direct_wkhtmltopdf_fallback(
                bodies, landscape=bool(landscape) if landscape is not None else False
            )
        return pdf_content

    def _render_qweb_pdf_prepare_streams(self, report_ref, data, res_ids=None):
        self._innova_self_heal_before_pdf()
        try:
            return super()._render_qweb_pdf_prepare_streams(report_ref, data, res_ids=res_ids)
        except Exception as e:
            if "EmptyFileError" in type(e).__name__ or "empty file" in str(e).lower():
                _logger.warning("[Innova Cotizacion] Interceptado EmptyFileError; regenerando PDF directo.")
                report = self._get_report(report_ref)
                if report.report_name in (
                    "innova_reporte_cotizacion.report_cotizacion_innova_doc",
                    "innova_reporte_cotizacion.report_cotizacion_tecnica_comercial_doc",
                ) or report.model == "sale.order":
                    html = self._render_qweb_html(report_ref, res_ids, data=data)[0]
                    raw_html = html.encode("utf-8") if isinstance(html, str) else html
                    cfg = self.env["innova.cotizacion.config"].get_config()
                    if report.report_name == "innova_reporte_cotizacion.report_cotizacion_tecnica_comercial_doc":
                        is_land = (cfg.tc_orientation == "landscape")
                        p_size = cfg.tc_paper_format or "A4"
                    else:
                        is_land = (cfg.orientation != "portrait")
                        p_size = cfg.paper_format or "A4"
                    pdf_bytes = self._innova_direct_wkhtmltopdf_fallback(
                        [raw_html], landscape=is_land, page_size=p_size
                    )
                    if pdf_bytes and res_ids:
                        return {
                            rid: {"stream": io.BytesIO(pdf_bytes), "attachment": None}
                            for rid in res_ids
                        }
            raise
