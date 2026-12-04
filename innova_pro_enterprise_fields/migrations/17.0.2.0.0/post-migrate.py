# -*- coding: utf-8 -*-
import logging
from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    _logger.info("[innova_pro_enterprise_fields] Ejecutando post-migrate 17.0.2.0.0...")
    env = api.Environment(cr, SUPERUSER_ID, {})
    from odoo.addons.innova_pro_enterprise_fields.hooks import post_init_hook
    post_init_hook(env)
