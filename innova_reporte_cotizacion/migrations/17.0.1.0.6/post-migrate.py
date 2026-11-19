# -*- coding: utf-8 -*-
import logging
from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    _logger.info("[Innova Cotizacion] Ejecutando post-migrate 17.0.1.0.6 (Auto-saneamiento QWeb, Config y Paperformat)...")
    env = api.Environment(cr, SUPERUSER_ID, {})
    from odoo.addons.innova_reporte_cotizacion.hooks import post_init_hook
    post_init_hook(env)
