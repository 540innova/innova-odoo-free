#!/bin/bash
set -e
MOD="innova_reporte_cotizacion"
DEST="/opt/odoo/modulos"
DB="${1:-PARSIB}"
VENV="/opt/odoo/odoo-venv/bin/python"
ODOO="/opt/odoo/odoo/odoo-bin"
CONF="/etc/odoo/odoo.conf"
SRC="$(cd "$(dirname "$0")" && pwd)"

echo "[1/7] Origen: $SRC"
test -f "$SRC/__manifest__.py" || { echo "ERROR: sin manifiesto"; exit 1; }

echo "[2/7] Limpieza y copia"
rm -rf "$DEST/$MOD"
cp -r "$SRC" "$DEST/"
chown -R odoo:odoo "$DEST/$MOD"
chmod -R u+rwX "$DEST/$MOD"
find "$DEST/$MOD" -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null || true

echo "[3/7] Saneado preventivo de vistas en BD (sale.order + sale.order.line)"
sudo -u odoo "$VENV" "$ODOO" shell -c "$CONF" -d "$DB" --no-http <<'PY' || true
import re
View = env['ir.ui.view']
SOL = env['sale.order.line']
SO = env['sale.order']

# Campos fantasma en sale.order
ghost_so = ('innova_ubicacion_resumen',)
# Campos fantasma en sale.order.line
ghost_sol = ('innova_ubicacion_id', 'innova_ubicacion_tipo', 'innova_ubicacion_caracts')

missing_so = [f for f in ghost_so if f not in SO._fields]
missing_sol = [f for f in ghost_sol if f not in SOL._fields]
all_missing = missing_so + missing_sol

fixed = 0
if all_missing:
    print('  Campos GHOST a sanear:')
    if missing_so: print('    sale.order:', missing_so)
    if missing_sol: print('    sale.order.line:', missing_sol)
    for v in View.with_context(active_test=False).search([('inherit_id', '!=', False)]):
        try:
            arch = v.arch or ''
        except Exception:
            continue
        new = arch
        for fname in all_missing:
            new = re.sub(r'<field[^>]*\bname="%s"[^>]*(?:/>|>.*?</field>)' % fname,
                         '', new, flags=re.S)
        new = re.sub(r'<button[^>]*\bname="action_open_ubicacion_wizard"[^>]*(?:/>|>.*?</button>)',
                     '', new, flags=re.S)
        if new != arch:
            try:
                v.write({'arch': new})
                fixed += 1
                print('    saneada:', v.name, v.id)
            except Exception as e:
                print('    aviso:', v.name, e)
    env.cr.commit()
else:
    print('  Todos los campos existen (modulos proveedores OK)')
print('Total vistas saneadas:', fixed)
PY

echo "[4/7] Reinicio y upgrade"
systemctl restart odoo
sleep 2
sudo -u odoo "$VENV" "$ODOO" -c "$CONF" -d "$DB" \
    -u "$MOD" --stop-after-init || \
sudo -u odoo "$VENV" "$ODOO" -c "$CONF" -d "$DB" \
    -i "$MOD" --stop-after-init

echo "[5/7] Verificacion post-instalacion"
sudo -u odoo "$VENV" "$ODOO" shell -c "$CONF" -d "$DB" --no-http <<'PY'
m = env['ir.module.module'].search([('name', '=', 'innova_reporte_cotizacion')], limit=1)
print('innova_reporte_cotizacion:', m.state if m else 'No instalado',
      '| version:', m.latest_version if m else '-')
ub_mod = env['ir.module.module'].search([('name', '=', 'innova_pro_ubicacion')], limit=1)
print('innova_pro_ubicacion:', ub_mod.state if ub_mod else 'No instalado',
      '| version:', ub_mod.latest_version if ub_mod else '-')
SO = env['sale.order']
SOL = env['sale.order.line']
print('innova_ubicacion_resumen en sale.order:',
      'innova_ubicacion_resumen' in SO._fields)
print('innova_ubicacion_id en sale.order.line:',
      'innova_ubicacion_id' in SOL._fields)
v = env.ref('innova_reporte_cotizacion.view_order_form_inherit_cotizacion',
            raise_if_not_found=False)
print('Vista propia instalada:', bool(v))
if v:
    arch = v.arch or ''
    has_ghost = any(f in arch for f in [
        'innova_ubicacion_resumen', 'innova_ubicacion_id',
        'innova_ubicacion_tipo', 'innova_ubicacion_caracts'])
    print('Vista limpia (sin campos fantasma):', not has_ghost)
PY

echo "[6/7] Verificacion de vistas heredadas residuales"
sudo -u odoo "$VENV" "$ODOO" shell -c "$CONF" -d "$DB" --no-http <<'PY'
ghost = ('innova_ubicacion_resumen', 'innova_ubicacion_id',
         'innova_ubicacion_tipo', 'innova_ubicacion_caracts')
View = env['ir.ui.view']
residual = []
for v in View.with_context(active_test=False).search([]):
    try:
        arch = v.arch or ''
    except:
        continue
    for f in ghost:
        if f in arch:
            residual.append((v.id, v.name, f))
            break
if residual:
    print('ADVERTENCIA: vistas residuales con campos fantasma:')
    for vid, vname, fname in residual:
        print('  id=%s name=%s field=%s' % (vid, vname, fname))
else:
    print('OK: ninguna vista contiene campos fantasma')
PY

echo "[7/7] Inicio final"
systemctl start odoo 2>/dev/null || true
echo "Listo. Imprimir > Cotizacion Profesional Innova"
