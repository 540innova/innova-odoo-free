# -*- coding: utf-8 -*-
import logging
from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    _logger.info("[Innova Cotizacion] Ejecutando pre-migrate 17.0.1.0.6...")
    env = api.Environment(cr, SUPERUSER_ID, {})
    from odoo.addons.innova_reporte_cotizacion import sanitize_stale_views
    sanitize_stale_views(env)
