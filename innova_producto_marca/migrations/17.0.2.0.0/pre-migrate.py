# -*- coding: utf-8 -*-
import logging
from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    _logger.info("[innova_producto_marca] Ejecutando pre-migrate 17.0.2.0.0...")
    env = api.Environment(cr, SUPERUSER_ID, {})
    from odoo.addons.innova_producto_marca.hooks import pre_init_hook
    pre_init_hook(env)
