# -*- coding: utf-8 -*-
import logging
_logger = logging.getLogger(__name__)


def post_init_hook(env):
    from . import sanitize_stale_views
    fixed = sanitize_stale_views(env)
    if fixed:
        _logger.info('[Innova Cotizacion] post_init: %d vistas saneadas', fixed)

    try:
        empty_atts = env['ir.attachment'].sudo().search([
            ('res_model', '=', 'sale.order'),
            ('mimetype', '=', 'application/pdf'),
            ('file_size', '=', 0),
        ])
        if empty_atts:
            _logger.info('[Innova Cotizacion] Eliminando %d adjuntos PDF vacios de 0 bytes', len(empty_atts))
            empty_atts.unlink()
    except Exception as e:
        _logger.warning('[Innova Cotizacion] Aviso limpiando adjuntos: %s', e)

    for xmlid in (
        'innova_reporte_cotizacion.action_report_cotizacion_innova',
        'innova_reporte_cotizacion.action_report_cotizacion_tecnica_comercial',
    ):
        try:
            rep = env.ref(xmlid, raise_if_not_found=False)
            if rep:
                rep.sudo().write({'attachment_use': False, 'attachment': False})
        except Exception:
            pass

    Config = env['innova.cotizacion.config'].sudo()
    for company in env['res.company'].sudo().search([]):
        cfg = Config.search([('company_id', '=', company.id)], limit=1)
        if not cfg:
            try:
                cfg = Config.create({'company_id': company.id})
                _logger.info('[Innova Cotizacion] Config creada para %s', company.name)
            except Exception as error:
                _logger.warning('[Innova Cotizacion] No se pudo crear config %s: %s', company.name, error)
        if cfg:
            cfg.write({
                'paper_format': cfg.paper_format if cfg.paper_format in ('A4', 'Letter', 'Legal') else 'A4',
                'orientation': cfg.orientation if cfg.orientation in ('landscape', 'portrait') else 'landscape',
                'tc_paper_format': cfg.tc_paper_format if cfg.tc_paper_format in ('A4', 'Letter', 'Legal') else 'A4',
                'tc_orientation': cfg.tc_orientation if cfg.tc_orientation in ('portrait', 'landscape') else 'portrait',
                'margin_top': 12.0 if not cfg.margin_top or cfg.margin_top <= 0 else cfg.margin_top,
                'margin_bottom': 18.0 if not cfg.margin_bottom or cfg.margin_bottom <= 0 else cfg.margin_bottom,
                'margin_left': 8.0 if not cfg.margin_left or cfg.margin_left <= 0 else cfg.margin_left,
                'margin_right': 8.0 if not cfg.margin_right or cfg.margin_right <= 0 else cfg.margin_right,
                'header_spacing': 0 if cfg.header_spacing is False or cfg.header_spacing < 0 else cfg.header_spacing,
                'dpi': 90 if not cfg.dpi or cfg.dpi < 72 else cfg.dpi,
                'qr_render_format': 'png_base64',
                'qr_size_px': 90 if not cfg.qr_size_px or cfg.qr_size_px < 60 else cfg.qr_size_px,
            })
