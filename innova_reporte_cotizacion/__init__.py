# -*- coding: utf-8 -*-
import re
import logging
_logger = logging.getLogger(__name__)

# Campos fantasma que pueden quedar residuales en ir_ui_view de
# instalaciones previas. Se sanean en sale.order Y sale.order.line.
GHOST_FIELDS_SALE_ORDER = (
    "innova_ubicacion_resumen",
)
GHOST_FIELDS_SALE_ORDER_LINE = (
    "innova_ubicacion_id",
    "innova_ubicacion_tipo",
    "innova_ubicacion_caracts",
)


def _sanitize_arch(arch, ghost_fields):
    # Elimina tags <field name="X" .../> de campos fantasma.
    if not arch:
        return arch, False
    changed = False
    for fname in ghost_fields:
        p1 = (r'<field[^>]*\bname="%s"[^>]*(?:/>|>.*?</field>)'
              % re.escape(fname))
        new = re.sub(p1, '', arch, flags=re.S)
        p2 = (r'<button[^>]*\bname="action_open_ubicacion_wizard"[^>]*(?:/>|>'
              r'.*?</button>)')
        new = re.sub(p2, '', new, flags=re.S)
        p3 = (r"\b(domain|invisible|readonly|required)\s*=\s*\"[^\"]*\b"
              r"%s\b[^\"]*\"" % re.escape(fname))
        new = re.sub(p3, '', new, flags=re.S)
        if new != arch:
            arch = new
            changed = True
    return arch, changed


def sanitize_stale_views(env):
    # Sanea vistas heredadas que referencian campos fantasma tanto en
    # sale.order como en sale.order.line.
    View = env["ir.ui.view"]
    SOL = env["sale.order.line"]
    SO = env["sale.order"]

    missing_so = [f for f in GHOST_FIELDS_SALE_ORDER
                  if f not in SO._fields]
    missing_sol = [f for f in GHOST_FIELDS_SALE_ORDER_LINE
                   if f not in SOL._fields]
    all_missing = missing_so + missing_sol

    if not all_missing:
        _logger.info("[Innova Cotizacion] Todos los campos existen "
                     "(modulos proveedores instalados). Sin saneado.")
        return 0

    _logger.info("[Innova Cotizacion] Campos GHOST en sale.order: %s",
                 missing_so)
    _logger.info("[Innova Cotizacion] Campos GHOST en sale.order.line: %s",
                 missing_sol)

    fixed = 0
    try:
        views = View.with_context(active_test=False).search(
            [("inherit_id", "!=", False)])
    except Exception as error:
        _logger.warning("[Innova Cotizacion] No se pudo buscar vistas: %s",
                        error)
        return 0

    for view in views:
        try:
            arch = view.arch or ""
        except Exception:
            continue
        new_arch, changed = _sanitize_arch(arch, all_missing)
        if changed:
            try:
                view.write({"arch": new_arch})
                fixed += 1
                _logger.info("[Innova Cotizacion] Vista saneada: %s (id=%s)",
                             view.name, view.id)
            except Exception as error:
                _logger.warning("[Innova Cotizacion] No se pudo sanear "
                                "vista %s: %s", view.name, error)
    return fixed


def pre_init_hook(env):
    # Se ejecuta ANTES de cargar los datos del modulo.
    _logger.info("[Innova Cotizacion] pre_init_hook: saneado preventivo "
                 "(sale.order + sale.order.line)")
    fixed = sanitize_stale_views(env)
    _logger.info("[Innova Cotizacion] pre_init_hook: %d vistas saneadas",
                 fixed)


from . import models
from .hooks import post_init_hook
