# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)
{
    'name': '540 Innova Pro - Visor CAD 3D Interactivo en Tiempo Real (WebGL Offline)',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Visor CAD 3D interactivo nativo en OWL con rotación orbital 360°, animación cinemática de apertura de hojas, cortes seccionales transversales/longitudinales y captura PNG sin CDNs.',
    'description': """
540 Innova Pro - Interactive Real-Time 3D CAD Viewer (Offline WebGL + OWL Widget for Odoo 17-20 CE & EE)
========================================================================================================
* 100% self-contained local WebGL 3D engine (`static/lib/three/innova_cad3d_engine.js`) with zero external CDN dependencies.
* Parametric 3D solid geometry serialization (`geometry_3d_json`) from `product.scheme.design`, `innova.scheme.cell` (multi-cell), `innova_dvh_thermo_mrp` (3-layer DVH glass units), and `innova_op_complements_glazing` (trims, subframes, glazing beads).
* Interactive OWL Field Widget (`innova_interactive_3d`):
  - Full 360° Orbital Rotation, Zoom, Pan, and 1-click camera presets (Exterior 3D, Interior, Front Elevation, Top Plan, Side Profile).
  - Kinematic Sash Opening Animation (`0%` to `100%` slider + Play/Pause) for sliding (`O-X`, `X-O`, `O-X-X-O`), casement/tilt-turn hinged, awning/projecting, and single/double-hung sashes.
  - Real-time WebGL Cross-Section Clipping Planes (Horizontal Plan Cut at adjustable height `Z mm` and Vertical Longitudinal Cut at adjustable position `X mm`) to inspect frame-sash-bead-DVH-gasket joints.
  - Realistic Material/Glass Rendering vs. CAD Technical Wireframe + Metric Grid (`mm`) and High-Resolution PNG Snapshot capture (`action_save_3d_snapshot`).
    """,
    'author': '540 Innova',
    'maintainer': '540 Innova',
    'website': 'https://www.540innova.com',
    'support': 'odoo@540innova.com',
    'license': 'OPL-1',
    'depends': [
        'base',
        'web',
        'mail',
        'product',
        'sale_management',
        'innova_pro_enterprise',
        'innova_dvh_thermo_mrp',
        'innova_op_complements_glazing',
    ],
    'data': [
        'views/scheme_3d_viewer_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'innova_interactive_3d_viewer/static/src/js/innova_cad3d_engine.js',
            'innova_interactive_3d_viewer/static/src/scss/innova_3d_viewer.scss',
            'innova_interactive_3d_viewer/static/src/xml/innova_3d_viewer.xml',
            'innova_interactive_3d_viewer/static/src/js/innova_3d_viewer.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
