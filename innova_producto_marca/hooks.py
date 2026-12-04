# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova - M.Sc. Ing. Hector Di Stasi
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html)

import logging

_logger = logging.getLogger(__name__)


def pre_init_hook(env):
    # Normaliza nombres y codigos duplicados en innova_product_brand antes de constraints unicos
    cr = env.cr
    try:
        cr.execute("SELECT to_regclass('public.innova_product_brand');")
        if not cr.fetchone()[0]:
            return

        # 1. Resolver nombres duplicados de forma no destructiva
        cr.execute(
            "WITH dups AS ("
            "  SELECT id, name, "
            "         ROW_NUMBER() OVER (PARTITION BY LOWER(TRIM(name)) ORDER BY id) AS rn "
            "  FROM innova_product_brand "
            "  WHERE name IS NOT NULL"
            ") "
            "UPDATE innova_product_brand b "
            "SET name = d.name || ' (' || d.rn || ')' "
            "FROM dups d "
            "WHERE b.id = d.id AND d.rn > 1;"
        )

        # 2. Resolver codigos duplicados de forma no destructiva
        cr.execute(
            "WITH dups AS ("
            "  SELECT id, code, "
            "         ROW_NUMBER() OVER (PARTITION BY UPPER(TRIM(code)) ORDER BY id) AS rn "
            "  FROM innova_product_brand "
            "  WHERE code IS NOT NULL AND TRIM(code) <> ''"
            ") "
            "UPDATE innova_product_brand b "
            "SET code = d.code || '-' || d.rn "
            "FROM dups d "
            "WHERE b.id = d.id AND d.rn > 1;"
        )
    except Exception as exc:
        _logger.warning("[innova_producto_marca] Aviso en pre_init_hook: %s", exc)


def post_init_hook(env):
    # Propagacion no destructiva de innova_brand_id en borradores contables con producto marcado
    try:
        draft_lines = env['account.move.line'].sudo().search([
            ('move_id.state', '=', 'draft'),
            ('product_id', '!=', False),
            ('innova_brand_id', '=', False),
        ])
        for line in draft_lines:
            brand = line.product_id.product_tmpl_id.innova_brand_id
            if brand:
                line.write({'innova_brand_id': brand.id})
    except Exception as exc:
        _logger.warning("[innova_producto_marca] Aviso en post_init_hook: %s", exc)
