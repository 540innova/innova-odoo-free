# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
from . import services
from . import models
from . import wizard
from . import controllers


def post_init_hook(env):
    env['innova.license.catalog'].sudo().sync_from_ir_module()
    if not env['innova.license.keypair'].sudo().search([], limit=1):
        env['innova.license.keypair'].sudo().action_create_new_keypair(name='Clave Maestra Ed25519 (Inicial)')
