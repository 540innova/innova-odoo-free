# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

from markupsafe import Markup
from odoo import api, fields, models, _

# Canonical 8-Step End-to-End Operational Pipeline Definitions
PIPELINE_CHAPTERS_BLUEPRINT = [
    {
        'sequence': 10,
        'step_code': 'STEP-01',
        'name': 'PASO 1 — Catálogos, Series y Extrusoras',
        'stage_group': 'comercial',
        'native_modules_badge': 'product / stock',
        'icon_fa': 'fa-industry',
        'summary_html': '<p>Precarga e instalación selectiva por país/marca de extrusoras oficiales (<b>Aluar, Hydro, Tecnoperfiles, Rehau y Andina/Bolivia</b>) con códigos de matriz, pesos lineales (kg/m), perímetros de pintura e inercias estructurales (I<sub>x</sub>, I<sub>y</sub>).</p>',
        'topics': [
            {
                'sequence': 10,
                'module_tech_name': 'innova_extruders_library',
                'title': 'Instalación Selectiva de Extrusoras por País y Marca',
                'target_role': 'engineering',
                'action_xmlid': 'innova_extruders_library.action_innova_extruder_install_wizard',
                'menu_path': '540 Innova Pro → Configuración → Librería de Extrusoras (Instalar por País/Marca)',
                'formula_notes': 'Costo/m = Peso Lineal (kg/m) × Precio Base por kg | Largo comercial estándar = 6000 mm (Aluminio) / 5800 mm (PVC)',
                'how_to_steps_html': '<ol><li>Abra <b>Librería de Extrusoras</b> y seleccione el país objetivo (BO, AR, CL, PE, PY, UY o Global).</li><li>Marque las extrusoras requeridas (Aluar, Hydro, Tecnoperfiles, Rehau, Andina) y ajuste el costo base por kg.</li><li>Pulse <b>Instalar Extrusoras, Series y Perfiles</b>: el sistema crea de forma idempotente las series (<code>product.serie</code>), productos con inercia I<sub>x</sub>/I<sub>y</sub> y diseños maestros listos para cotizar.</li></ol>',
                'native_integration_html': '<ul><li><b>product:</b> Crea <code>product.template</code> con <code>default_code</code> de matriz, <code>weight</code> (kg/m) y seguimiento por color.</li><li><b>stock:</b> Habilita control de inventario por unidad de medida lineal (m) y acabado.</li></ul>',
            },
            {
                'sequence': 20,
                'module_tech_name': 'innova_extruders_library',
                'title': 'Consulta de Matrices Técnicas de Perfiles (Ix, Iy, Wx)',
                'target_role': 'engineering',
                'action_xmlid': 'innova_extruders_library.action_innova_extruder_profile_spec',
                'menu_path': '540 Innova Pro → Configuración → Catálogo de Matrices de Perfiles (Ix, Iy, kg/m)',
                'formula_notes': 'Ix, Iy en cm⁴ · Wx en cm³ · Perímetro exterior en mm para anodizado/pintura',
                'how_to_steps_html': '<ol><li>Filtre por extrusora, serie o perfiles estructurales.</li><li>Verifique el momento de inercia I<sub>x</sub> de montantes, columnas de piel de vidrio y parantes centrales.</li></ol>',
                'native_integration_html': '<ul><li><b>innova_structural_wind:</b> Consume directamente <code>moment_of_inertia_ix_cm4</code> para verificar resistencia al viento.</li></ul>',
            },
        ],
    },
    {
        'sequence': 20,
        'step_code': 'STEP-02',
        'name': 'PASO 2 — Relevamiento y Medición en Obra',
        'stage_group': 'comercial',
        'native_modules_badge': 'crm / sale_management',
        'icon_fa': 'fa-map-marker',
        'summary_html': '<p>Captura de medidas reales en vanos de obra (ancho superior/medio/inferior, alto izquierdo/derecho, niveles NPT y falsas escuadras) antes de liberar órdenes de fabricación a planta.</p>',
        'topics': [
            {
                'sequence': 10,
                'module_tech_name': 'innova_site_measurement',
                'title': 'Relevamiento Técnico de Vanos y Rectificación en Sitio',
                'target_role': 'site',
                'action_xmlid': 'innova_site_measurement.action_innova_site_measurement',
                'menu_path': '540 Innova Pro → Operaciones de Obra → Mediciones en Sitio',
                'formula_notes': 'W_fabricación = min(W_sup, W_med, W_inf) - Holgura_Montaje | H_fabricación = min(H_izq, H_der) - Holgura_NPT',
                'how_to_steps_html': '<ol><li>Cree una orden de medición vinculada al cliente u oportunidad/cotización.</li><li>Registre las 3 lecturas de ancho y 2 de alto por cada vano de obra y marque el estado como <b>Rectificado</b>.</li><li>Transfiera las cotas definitivas a los diseños de ingeniería del pedido.</li></ol>',
                'native_integration_html': '<ul><li><b>crm / sale_management:</b> Vincula cada vano medido con la línea de pedido de venta correspondiente.</li></ul>',
            },
        ],
    },
    {
        'sequence': 30,
        'step_code': 'STEP-03',
        'name': 'PASO 3 — Ingeniería, Cascada y Diseño 2D/3D',
        'stage_group': 'ingenieria',
        'native_modules_badge': 'product / web',
        'icon_fa': 'fa-cubes',
        'summary_html': '<p>Diseño paramétrico en pantalla única de 3 paneles (<b>Workbench 540</b>), visualización <b>WebGL 3D interactiva 360°</b> con apertura cinemática y cortes de sección, cascada automática de perfiles y verificación estructural de viento (I<sub>x</sub>, I<sub>y</sub>).</p>',
        'topics': [
            {
                'sequence': 10,
                'module_tech_name': 'innova_engineering_workbench',
                'title': 'Workbench de Ingeniería 540 (Interfaz Unificada 3 Paneles)',
                'target_role': 'engineering',
                'action_xmlid': 'innova_engineering_workbench.action_innova_engineering_workbench',
                'menu_path': '540 Innova Pro → Diseños y Copilot IA → Workbench de Ingeniería 540 (3 Paneles)',
                'formula_notes': 'Sincronización RPC en tiempo real: Geometría (Izq) ↔ Visor 2D/3D + Acristalamiento (Centro) ↔ Propiedades en Cascada (Der)',
                'how_to_steps_html': '<ol><li>Configure serie, material, color, tipo/sentido de apertura y medidas W×H en el <b>Panel Izquierdo</b>.</li><li>Alterne entre <b>Plano 2D</b> y <b>Visor 3D CAD</b> en el <b>Panel Central</b> mientras elige vidrio simple o termopanel DVH.</li><li>Active propiedades en el <b>Panel Derecho</b> y observe el semáforo de viento y precio sugerido en la barra superior.</li></ol>',
                'native_integration_html': '<ul><li><b>web (OWL):</b> Widget nativo reactivo sin recargas de página.</li><li><b>product:</b> Sincroniza automáticamente el producto comercial y su lista de materiales.</li></ul>',
            },
            {
                'sequence': 20,
                'module_tech_name': 'innova_interactive_3d_viewer',
                'title': 'Visor CAD 3D Interactivo, Apertura de Hojas y Cortes Seccionales',
                'target_role': 'sales',
                'action_xmlid': 'innova_pro_enterprise.action_product_scheme_design',
                'menu_path': '540 Innova Pro → Diseños y Copilot IA → Diseños de Ingeniería (Pestaña Visor 3D)',
                'formula_notes': 'Proyección WebGL 3D offline · Clipping Planes: Corte Planta Z y Corte Longitudinal X',
                'how_to_steps_html': '<ol><li>Abra la pestaña <b>Visor 3D Interactivo y Cortes de Sección</b> o el icono 3D en la cotización.</li><li>Arrastre con el ratón para rotar 360°, pulse <b>Abrir Hojas</b> para animar corredizas/batientes/proyectantes y seleccione <b>Corte Transversal</b> para inspeccionar el encastre marco-hoja-DVH.</li><li>Pulse <b>Capturar PNG</b> para guardar el render en el registro.</li></ol>',
                'native_integration_html': '<ul><li><b>sale_management:</b> Accesible directamente desde cada línea de cotización para demostración al cliente.</li></ul>',
            },
            {
                'sequence': 30,
                'module_tech_name': 'innova_cascade_property_matrix',
                'title': 'Matriz de Cascada Jerárquica y Doble Condicionamiento',
                'target_role': 'engineering',
                'action_xmlid': 'innova_cascade_property_matrix.action_innova_property_cascade_rule',
                'menu_path': '540 Innova Pro → Configuración → Matriz de Cascada de Propiedades (OP 2.1)',
                'formula_notes': 'Disparador (Parante Maestro / Modo DVH / Umbral Puerta) → Reasignación automática de Cabezal, Zócalo, Junquillo y Cerradura',
                'how_to_steps_html': '<ol><li>Al cambiar de Vidrio Simple a Termopanel DVH o desmarcar <b>Tiene Umbral</b> (Puerta), la cascada actualiza automáticamente zócalos, junquillos y herrajes.</li><li>Personalice reglas adicionales por serie y apertura en la Matriz de Cascada.</li></ol>',
                'native_integration_html': '<ul><li><b>product:</b> Actualiza las líneas de receta (<code>product.scheme.line</code>) manteniendo fórmulas y cantidades.</li></ul>',
            },
            {
                'sequence': 40,
                'module_tech_name': 'innova_structural_wind',
                'title': 'Cálculo Estructural de Carga de Viento e Inercia (Ix, Iy)',
                'target_role': 'engineering',
                'action_xmlid': 'innova_pro_enterprise.action_product_scheme_design',
                'menu_path': '540 Innova Pro → Diseños y Copilot IA → Diseños de Ingeniería (Pestaña Cálculo Estructural)',
                'formula_notes': 'q = 0.613 × V² × Ce (Pa) | Flecha admisible f_adm = L/200 (simple) o L/300 (DVH) | Ix_req = (5 × w × L⁴) / (384 × E × f_adm)',
                'how_to_steps_html': '<ol><li>Ingrese la velocidad de viento regional y altura de instalación en el edificio.</li><li>Verifique que el semáforo indique <b>CUMPLE (Verde)</b>; si está en <b>Rojo</b>, acepte el perfil reforzado sugerido por el sistema.</li></ol>',
                'native_integration_html': '<ul><li><b>innova_extruders_library:</b> Lee los momentos de inercia reales en cm⁴ de cada perfil extruido.</li></ul>',
            },
        ],
    },
    {
        'sequence': 40,
        'step_code': 'STEP-04',
        'name': 'PASO 4 — Acristalamiento Compuesto DVH y Complementos',
        'stage_group': 'ingenieria',
        'native_modules_badge': 'product / mrp',
        'icon_fa': 'fa-clone',
        'summary_html': '<p>Configuración de <b>Termopaneles DVH de 3 Capas</b> con explosión independiente en MRP (Cristal Exterior + Separador/Desecante/Sellado + Cristal Interior), selección automática de junquillos/burletes U y Cuña, tapajuntas, premarcos, mosquiteros y tipologías trapezoidales.</p>',
        'topics': [
            {
                'sequence': 10,
                'module_tech_name': 'innova_dvh_thermo_mrp',
                'title': 'Termopaneles DVH: Explosión Automática de 3 Capas en MRP',
                'target_role': 'engineering',
                'action_xmlid': 'innova_dvh_thermo_mrp.action_innova_dvh_composition',
                'menu_path': '540 Innova Pro → Configuración → Composiciones Termopanel DVH (3 Capas)',
                'formula_notes': 'Capa 1: Cristal Ext (m²) | Capa 2: Separador + Desecante + Sellado = 2×(W+H)/1000 (m) | Capa 3: Cristal Int (m²)',
                'how_to_steps_html': '<ol><li>Seleccione o cree una composición DVH (ej. <i>Templado 6mm + Cámara 12mm + Laminado 3+3</i>).</li><li>Asigne la composición en la celda multicelda o en el Workbench y pulse <b>Explosionar Termopaneles DVH (3 Capas)</b>.</li><li>Al confirmar venta, Odoo reserva y descuenta los 3 insumos por separado en la Orden de Fabricación.</li></ol>',
                'native_integration_html': '<ul><li><b>mrp / stock:</b> Genera 3 líneas independientes en <code>mrp.bom</code> y <code>mrp.production</code> (<code>move_raw_ids</code>).</li></ul>',
            },
            {
                'sequence': 20,
                'module_tech_name': 'innova_op_complements_glazing',
                'title': 'Junquillos/Burletes Auto, Tapajuntas, Premarcos, Mosquiteros y Trapecios',
                'target_role': 'engineering',
                'action_xmlid': 'innova_op_complements_glazing.action_innova_glazing_bead_rule',
                'menu_path': '540 Innova Pro → Configuración → Contravidrios y Burletes (U / Cuña 1–7 mm)',
                'formula_notes': 'Cuña Interna (mm) = Canaleta Ee - Espesor Vidrio/DVH - Burlete Ext | Dintel Trapecio = √(W² + (H1 - H2)²)',
                'how_to_steps_html': '<ol><li>Active <b>Selección Automática Junquillo y Burlete</b> para que el sistema elija el contravidrio y burlete cuña exacto según el espesor del paño.</li><li>Configure Tapajuntas (Entero, Arco o Corte Invertido E), Premarco (excluyente con anclajes directos) o Mosquitero.</li></ol>',
                'native_integration_html': '<ul><li><b>product:</b> Inyecta perfiles complementarios, clips, tela mosquitera y burletes en la receta.</li></ul>',
            },
        ],
    },
    {
        'sequence': 50,
        'step_code': 'STEP-05',
        'name': 'PASO 5 — Costeo Avanzado y Cotización Multi-Divisa',
        'stage_group': 'comercial',
        'native_modules_badge': 'sale_management / account',
        'icon_fa': 'fa-file-text-o',
        'summary_html': '<p>Cálculo de mano de obra paramétrica (<b>Porcentaje</b>, <b>Fijo + m²</b> o <b>Por Tareas P1–P10 en minutos</b>), conjuntos acoplados con coordenadas (MI, PD) y generación de presupuestos PDF en 3 formatos visuales con conversión multi-divisa simultánea.</p>',
        'topics': [
            {
                'sequence': 10,
                'module_tech_name': 'innova_op_advanced_costing',
                'title': 'Mano de Obra Paramétrica (Fijo+m² / Tareas P1–P10) y Conjuntos Acoplados',
                'target_role': 'sales',
                'action_xmlid': 'innova_op_advanced_costing.action_innova_coupled_assembly',
                'menu_path': '540 Innova Pro → Diseños y Copilot IA → Conjuntos Acoplados (Grupos MI, PD)',
                'formula_notes': 'MO Fijo+m² = (MO_fija + MO_m² × Área) × Cant | MO Tareas = Σ(Minutos_P1..P10 × Tarifa_Min)',
                'how_to_steps_html': '<ol><li>Elija la modalidad de mano de obra en el diseño o configure tarifas en minutos P1–P10.</li><li>Para unir varias aberturas en un mismo vano, cree un <b>Conjunto Acoplado</b> indicando Margen Izquierdo (MI), Piso/Dintel (PD) y perfil de acople.</li></ol>',
                'native_integration_html': '<ul><li><b>sale_management:</b> Consolida todo el conjunto en un ítem comercial cotizable.</li></ul>',
            },
            {
                'sequence': 20,
                'module_tech_name': 'innova_reporte_cotizacion_pro',
                'title': 'Cotizaciones PDF Multi-Diseño y Equivalencia Multi-Divisa en Pie',
                'target_role': 'sales',
                'action_xmlid': 'sale.action_quotations_with_onboarding',
                'menu_path': 'Ventas → Cotizaciones → Pestaña Diseño Cotización y Multi-Divisa',
                'formula_notes': 'Total Equivalente = Total Moneda Pedido / Tasa de Cambio (Oficial res.currency o Pactada)',
                'how_to_steps_html': '<ol><li>En la cotización (<code>sale.order</code>), abra <b>Diseño Cotización y Multi-Divisa</b> y elija entre <i>Moderna Ejecutiva</i>, <i>Formal Licitación</i> o <i>Tradicional OP 2.1</i>.</li><li>Active planos 2D/3D y seleccione hasta 2 divisas secundarias (ej. USD / EUR) para el pie del PDF.</li><li>Pulse <b>Imprimir Cotización (OP / 540)</b>.</li></ol>',
                'native_integration_html': '<ul><li><b>sale_management / account:</b> Lee impuestos, moneda base y tasas de cambio de Odoo.</li></ul>',
            },
        ],
    },
    {
        'sequence': 60,
        'step_code': 'STEP-06',
        'name': 'PASO 6 — Optimización 1D/2D y Consolidación de Compras',
        'stage_group': 'planta',
        'native_modules_badge': 'stock / purchase',
        'icon_fa': 'fa-scissors',
        'summary_html': '<p>Optimización lineal 1D de barras (FFD) con consumo prioritario de retazos físicos, división automática de cortes sobremedida (&gt;6000 mm), nesting 2D de planchas de vidrio y consolidación de órdenes de compra por proveedor y unidad de embalaje.</p>',
        'topics': [
            {
                'sequence': 10,
                'module_tech_name': 'innova_offcut_mrp_bridge',
                'title': 'Optimización Lineal 1D FFD, Cortes Sobremedida y Compras por Embalaje',
                'target_role': 'workshop',
                'action_xmlid': 'sale.action_orders',
                'menu_path': 'Ventas → Pedidos → Botón Consolidar Compras (Embalajes / kg)',
                'formula_notes': 'Largo Útil Barra = Largo Comercial - 2×Despunte | Embalajes a Pedir = ceil(Faltante_Neto / Factor_Embalaje)',
                'how_to_steps_html': '<ol><li>El optimizador 1D consulta primero los lotes disponibles en <code>WH/Stock/Retazos</code> del mismo color y divide automáticamente piezas mayores al largo comercial.</li><li>Pulse <b>Consolidar Compras (Embalajes / kg)</b> en el pedido para agrupar faltantes por proveedor, calcular kilogramos totales y generar borradores de <code>purchase.order</code>.</li></ol>',
                'native_integration_html': '<ul><li><b>stock:</b> Verifica saldos reales en <code>stock.quant</code> y lotes de retazos.</li><li><b>purchase:</b> Crea solicitudes de cotización agrupadas por proveedor.</li></ul>',
            },
        ],
    },
    {
        'sequence': 70,
        'step_code': 'STEP-07',
        'name': 'PASO 7 — Manufactura, CNC y Mecanizados Acotados',
        'stage_group': 'planta',
        'native_modules_badge': 'mrp / stock',
        'icon_fa': 'fa-cogs',
        'summary_html': '<p>Generación de Órdenes de Fabricación y Centros de Trabajo (Corte, Mecanizado, Armado, Acristalamiento), exportación CNC multi-fabricante, planos PDF acotados en mm para <code>WC-MECANIZADO</code> y etiquetas térmicas con QR.</p>',
        'topics': [
            {
                'sequence': 10,
                'module_tech_name': 'innova_parametric_machining',
                'title': 'Reglas Paramétricas de Mecanizado y PDF Acotado (WC-MECANIZADO)',
                'target_role': 'workshop',
                'action_xmlid': 'innova_parametric_machining.action_innova_machining_rule',
                'menu_path': '540 Innova Pro → Configuración → Reglas Paramétricas de Mecanizado (Fresado / Destajes)',
                'formula_notes': 'Cerradura: X = 1050 mm | Desagües: X = 100 mm y L - 100 mm | Bisagras: X = 150 mm y L - 150 mm',
                'how_to_steps_html': '<ol><li>Al confirmar el pedido, se crean las Órdenes de Trabajo en <code>mrp.workorder</code>.</li><li>En <b>WC-MECANIZADO</b>, abra <b>Instrucciones de trabajo</b> para visualizar los diagramas longitudinales acotados en mm y el PDF A4 horizontal listo para pantógrafo o CNC.</li></ol>',
                'native_integration_html': '<ul><li><b>mrp:</b> Adjunta el PDF técnico y la lista de coordenadas a cada <code>mrp.workorder</code>.</li></ul>',
            },
            {
                'sequence': 20,
                'module_tech_name': 'innova_cnc_postprocessor',
                'title': 'Post-Procesador CNC Multi-Marca y Etiquetas Térmicas QR',
                'target_role': 'workshop',
                'action_xmlid': 'mrp.mrp_production_action',
                'menu_path': 'Fabricación → Operaciones → Órdenes de Producción (Exportar CNC / Etiquetas QR)',
                'formula_notes': 'Formatos nativos: Elumatec EluCad (.xml), Yilmaz (.csv), Emmegi (.txt), Fom Industrie, Haffner',
                'how_to_steps_html': '<ol><li>Desde la Orden de Fabricación o lote de corte, exporte el archivo de máquina para su tronzadora doble cabezal.</li><li>Imprima las etiquetas térmicas con código QR para identificar cada perfil, cara DVH y cerramiento terminado.</li></ol>',
                'native_integration_html': '<ul><li><b>mrp / stock:</b> Trazabilidad pieza por pieza vinculada al lote de producción.</li></ul>',
            },
        ],
    },
    {
        'sequence': 80,
        'step_code': 'STEP-08',
        'name': 'PASO 8 — Cierre OF, Retazos Físicos, Montaje y Facturación SIAT',
        'stage_group': 'obra',
        'native_modules_badge': 'mrp / stock / account',
        'icon_fa': 'fa-check-circle',
        'summary_html': '<p>Al finalizar la Orden de Fabricación (<code>button_mark_done()</code>), los sobrantes útiles ingresan físicamente como lotes en <code>WH/Stock/Retazos</code>; se programa la cuadrilla de instalación en obra y se emite la factura electrónica fiscal.</p>',
        'topics': [
            {
                'sequence': 10,
                'module_tech_name': 'innova_installation_orders',
                'title': 'Ingreso Físico de Retazos, Instalación en Obra y Facturación',
                'target_role': 'site',
                'action_xmlid': 'innova_installation_orders.action_innova_installation_order',
                'menu_path': '540 Innova Pro → Operaciones de Obra → Órdenes de Instalación',
                'formula_notes': 'Sobrante >= min_usable_scrap_mm → Lote RET-YYYY-XXXXX en WH/Stock/Retazos',
                'how_to_steps_html': '<ol><li>Marque la Orden de Fabricación como <b>Hecho</b>: el sistema registra automáticamente los retazos físicos con su color en inventario.</li><li>Programe la <b>Orden de Instalación en Obra</b> con cuadrilla, checklist de entrega y acta de conformidad.</li><li>Emita la factura comercial vinculada al pedido de venta.</li></ol>',
                'native_integration_html': '<ul><li><b>stock:</b> Crea <code>stock.lot</code> y movimientos de ingreso en <code>WH/Stock/Retazos</code>.</li><li><b>account:</b> Genera factura borrador/electrónica SIAT desde el pedido entregado.</li></ul>',
            },
        ],
    },
]


class InnovaManualChapter(models.Model):
    _name = 'innova.manual.chapter'
    _description = 'Capítulo del Manual Interactivo 540 Innova Pro'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Secuencia', default=10)
    step_code = fields.Char(string='Código Paso / Capítulo', required=True, index=True)
    name = fields.Char(string='Título del Capítulo', required=True)
    stage_group = fields.Selection([
        ('comercial', 'Etapa Comercial y Relevamiento'),
        ('ingenieria', 'Etapa Ingeniería y Diseño CAD'),
        ('planta', 'Etapa Planta, Optimización y CNC'),
        ('obra', 'Etapa Cierre, Montaje y Facturación'),
        ('extensiones', 'Módulos Satélite Auto-Descubiertos'),
    ], string='Etapa del Flujo', default='ingenieria', required=True)
    native_modules_badge = fields.Char(string='Integración Nativa Odoo', default='product / sale_management')
    icon_fa = fields.Char(string='Icono FontAwesome', default='fa-book')
    summary_html = fields.Html(string='Resumen Ejecutivo', sanitize=False)

    topic_ids = fields.One2many('innova.manual.topic', 'chapter_id', string='Tópicos y Guías Paso a Paso')
    topic_count = fields.Integer(string='Total Guías', compute='_compute_topic_counts')
    installed_topic_count = fields.Integer(string='Guías Activas', compute='_compute_topic_counts')

    @api.depends('topic_ids', 'topic_ids.module_state')
    def _compute_topic_counts(self):
        for rec in self:
            rec.topic_count = len(rec.topic_ids)
            rec.installed_topic_count = len(rec.topic_ids.filtered(lambda t: t.module_state == 'installed'))

    def action_sync_ecosystem_manual(self):
        """Introspect all installed `innova_*` modules, menus, actions, and models in the live database
        and automatically populate/update chapters and topics while preserving custom user notes.
        """
        Module = self.env['ir.module.module'].sudo()
        Menu = self.env['ir.ui.menu'].sudo()
        ModelData = self.env['ir.model.data'].sudo()
        Topic = self.env['innova.manual.topic'].sudo()

        installed_mods = {
            m.name: m for m in Module.search([('name', '=like', 'innova_%'), ('state', '=', 'installed')])
        }
        documented_modules = set()

        # 1. Seed / refresh the 8 Canonical Pipeline Chapters & Topics
        for ch_bp in PIPELINE_CHAPTERS_BLUEPRINT:
            ch_rec = self.search([('step_code', '=', ch_bp['step_code'])], limit=1)
            ch_vals = {
                'sequence': ch_bp['sequence'],
                'step_code': ch_bp['step_code'],
                'name': ch_bp['name'],
                'stage_group': ch_bp['stage_group'],
                'native_modules_badge': ch_bp['native_modules_badge'],
                'icon_fa': ch_bp['icon_fa'],
                'summary_html': ch_bp['summary_html'],
            }
            if not ch_rec:
                ch_rec = self.create(ch_vals)
            else:
                ch_rec.write(ch_vals)

            for t_bp in ch_bp['topics']:
                m_tech = t_bp['module_tech_name']
                documented_modules.add(m_tech)
                is_inst = m_tech in installed_mods
                act_rec = self.env.ref(t_bp['action_xmlid'], raise_if_not_found=False)

                existing_t = Topic.search([
                    ('chapter_id', '=', ch_rec.id),
                    ('title', '=', t_bp['title']),
                    ('is_custom_note', '=', False),
                ], limit=1)
                t_vals = {
                    'chapter_id': ch_rec.id,
                    'sequence': t_bp['sequence'],
                    'module_tech_name': m_tech,
                    'module_state': 'installed' if is_inst else 'uninstalled',
                    'title': t_bp['title'],
                    'target_role': t_bp['target_role'],
                    'how_to_steps_html': t_bp['how_to_steps_html'],
                    'native_integration_html': t_bp['native_integration_html'],
                    'formula_notes': t_bp['formula_notes'],
                    'action_xmlid': t_bp['action_xmlid'],
                    'action_id': act_rec.id if (act_rec and act_rec._name == 'ir.actions.act_window') else False,
                    'menu_path': t_bp['menu_path'],
                    'is_custom_note': False,
                }
                if not existing_t:
                    Topic.create(t_vals)
                else:
                    existing_t.write(t_vals)

        # 2. Auto-discover any OTHER installed `innova_*` module added now or in the future
        extra_modules = sorted(set(installed_mods.keys()) - documented_modules - {'innova_interactive_user_manual'})
        if extra_modules:
            ext_ch = self.search([('step_code', '=', 'STEP-EXT')], limit=1)
            ext_vals = {
                'sequence': 90,
                'step_code': 'STEP-EXT',
                'name': 'EXTENSIÓN — Módulos Satélite Especializados Activos',
                'stage_group': 'extensiones',
                'native_modules_badge': 'sale / mrp / stock / account',
                'icon_fa': 'fa-puzzle-piece',
                'summary_html': '<p>Capítulos generados automáticamente por introspección al detectar nuevos módulos <code>innova_*</code> instalados en el servidor.</p>',
            }
            if not ext_ch:
                ext_ch = self.create(ext_vals)
            else:
                ext_ch.write(ext_vals)

            for idx, m_name in enumerate(extra_modules, start=1):
                mod_rec = installed_mods[m_name]
                # Find menus registered by this module
                mod_menus = ModelData.search([
                    ('module', '=', m_name),
                    ('model', '=', 'ir.ui.menu'),
                ])
                menu_paths = []
                first_action_id = False
                for md in mod_menus:
                    menu_obj = Menu.browse(md.res_id)
                    if menu_obj.exists():
                        menu_paths.append(menu_obj.complete_name)
                        if not first_action_id and menu_obj.action and menu_obj.action._name == 'ir.actions.act_window':
                            first_action_id = menu_obj.action.id

                if not first_action_id:
                    mod_acts = ModelData.search([
                        ('module', '=', m_name),
                        ('model', '=', 'ir.actions.act_window'),
                    ], limit=1)
                    if mod_acts:
                        first_action_id = mod_acts.res_id

                # Find models created by this module
                mod_models = ModelData.search([
                    ('module', '=', m_name),
                    ('model', '=', 'ir.model'),
                ])
                model_names = []
                for mm in mod_models:
                    m_obj = self.env['ir.model'].sudo().browse(mm.res_id)
                    if m_obj.exists():
                        model_names.append(f"<code>{m_obj.model}</code> ({m_obj.name})")

                m_title = mod_rec.shortdesc or m_name
                m_sum = mod_rec.summary or mod_rec.description or 'Módulo satélite integrado en 540 Innova Pro.'
                m_path_str = ' | '.join(menu_paths[:3]) if menu_paths else f"540 Innova Pro ({m_name})"
                models_html = f"<p><b>Modelos de datos activos:</b> {', '.join(model_names[:6])}</p>" if model_names else ''

                existing_ext = Topic.search([
                    ('chapter_id', '=', ext_ch.id),
                    ('module_tech_name', '=', m_name),
                    ('is_custom_note', '=', False),
                ], limit=1)
                t_ext_vals = {
                    'chapter_id': ext_ch.id,
                    'sequence': idx * 10,
                    'module_tech_name': m_name,
                    'module_state': 'installed',
                    'title': m_title,
                    'target_role': 'all',
                    'how_to_steps_html': f"<p>{m_sum}</p>{models_html}<p><b>Ruta de acceso:</b> {m_path_str}</p>",
                    'native_integration_html': f"<p>Integrado automáticamente con el núcleo <b>540 Innova Pro</b> (v{mod_rec.installed_version or '17.0'}).</p>",
                    'formula_notes': f"Módulo técnico: {m_name} · Versión: {mod_rec.installed_version or ''}",
                    'action_id': first_action_id,
                    'menu_path': m_path_str,
                    'is_custom_note': False,
                }
                if not existing_ext:
                    Topic.create(t_ext_vals)
                else:
                    existing_ext.write(t_ext_vals)

        return True

    @api.model
    def get_interactive_manual_payload(self):
        """Return full structured JSON payload for the responsive OWL Interactive User Manual."""
        if not self.search_count([]):
            self.sudo().action_sync_ecosystem_manual()

        Module = self.env['ir.module.module'].sudo()
        installed_count = Module.search_count([('name', '=like', 'innova_%'), ('state', '=', 'installed')])

        chapters = self.search([], order='sequence asc, id asc')
        ch_list = []
        for ch in chapters:
            topics_list = []
            for tp in ch.topic_ids.sorted(key=lambda x: (x.sequence, x.id)):
                topics_list.append({
                    'id': tp.id,
                    'title': tp.title,
                    'module_tech_name': tp.module_tech_name or '',
                    'module_state': tp.module_state or 'installed',
                    'target_role': tp.target_role or 'all',
                    'how_to_steps_html': str(tp.how_to_steps_html or ''),
                    'native_integration_html': str(tp.native_integration_html or ''),
                    'formula_notes': tp.formula_notes or '',
                    'action_id': tp.action_id.id if tp.action_id else False,
                    'menu_path': tp.menu_path or '',
                    'is_custom_note': bool(tp.is_custom_note),
                })
            ch_list.append({
                'id': ch.id,
                'step_code': ch.step_code,
                'name': ch.name,
                'stage_group': ch.stage_group,
                'native_modules_badge': ch.native_modules_badge or '',
                'icon_fa': ch.icon_fa or 'fa-book',
                'summary_html': str(ch.summary_html or ''),
                'topic_count': len(topics_list),
                'installed_topic_count': len([t for t in topics_list if t['module_state'] == 'installed']),
                'topics': topics_list,
            })

        return {
            'installed_modules_count': installed_count,
            'chapters': ch_list,
        }


class InnovaManualTopic(models.Model):
    _name = 'innova.manual.topic'
    _description = 'Guía / Tópico Operativo del Manual 540 Innova Pro'
    _order = 'chapter_id asc, sequence asc, id asc'

    chapter_id = fields.Many2one('innova.manual.chapter', string='Capítulo / Paso', required=True, ondelete='cascade')
    sequence = fields.Integer(string='Secuencia', default=10)
    module_tech_name = fields.Char(string='Módulo Técnico', index=True)
    module_state = fields.Selection([
        ('installed', 'Activo / Instalado'),
        ('uninstalled', 'Disponible (No Instalado)'),
    ], string='Estado Módulo', default='installed', required=True)

    title = fields.Char(string='Título de la Funcionalidad', required=True)
    target_role = fields.Selection([
        ('all', 'Todos los Roles'),
        ('sales', 'Vendedor / Cotizador'),
        ('engineering', 'Ingeniero / Oficina Técnica'),
        ('workshop', 'Jefe de Planta / CNC'),
        ('site', 'Instalador / Medidor en Obra'),
    ], string='Rol Objetivo', default='all', required=True)

    how_to_steps_html = fields.Html(string='Procedimiento Paso a Paso', sanitize=False)
    native_integration_html = fields.Html(string='Integración con Módulos Nativos Odoo', sanitize=False)
    formula_notes = fields.Char(string='Fórmulas / Reglas Técnicas')

    action_xmlid = fields.Char(string='XML ID Acción')
    action_id = fields.Many2one('ir.actions.act_window', string='Pantalla Odoo Directa', ondelete='set null')
    menu_path = fields.Char(string='Ruta de Menú')
    is_custom_note = fields.Boolean(
        string='Nota Personalizada de Empresa',
        default=False,
        help='Las notas marcadas como personalizadas se conservan intactas al sincronizar automáticamente el manual.',
    )


class IrModuleModuleManualAutoSync(models.Model):
    _inherit = 'ir.module.module'

    def button_immediate_install(self):
        has_innova = any((m.name or '').startswith('innova_') for m in self)
        res = super().button_immediate_install()
        if has_innova and 'innova.manual.chapter' in self.env:
            self.env['innova.manual.chapter'].sudo().action_sync_ecosystem_manual()
        return res

    def button_immediate_upgrade(self):
        has_innova = any((m.name or '').startswith('innova_') for m in self)
        res = super().button_immediate_upgrade()
        if has_innova and 'innova.manual.chapter' in self.env:
            self.env['innova.manual.chapter'].sudo().action_sync_ecosystem_manual()
        return res
