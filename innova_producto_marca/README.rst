Innova Pro - Marcas de Producto
================================
Version 17.0.1.0.1 - Odoo 17 (fase unica)
------------------------------------------
Capa de catalogacion por marca comercial sobre productos y variantes:
* Modelo innova.product.brand con logo, pais, garantia, certificaciones
  y soporte; codigos unicos y nombre unico.
* Campo innova_brand_id en product.template con tracking e indice.
* Propagacion a sale.order.line, stock.move, purchase.order.line
  (related) y account.move.line (computado almacenado para reportes).
* Filtros y agrupacion por marca en la busqueda de productos.
* Columnas opcionales de marca en pedidos, facturas y compras.
* Asignacion masiva por dominio con vista previa de afectados.
* Reportes: ficha de marca con inventario valorizado y ventas por marca
  con margen en periodo.
* Seguridad: lectura para usuarios, escritura para almacen, CRUD para
  gerencia de almacen; wizard de asignacion solo gerencia.
* Suite de 13 pruebas unitarias.
* Integracion sin codigo con innova_pro_whatsapp mediante placeholder
  punteado {{product_id.innova_brand_id.name}}.

Autor: 540 Innova - M.Sc. Ing. Hector Di Stasi
Website: https://www.540innova.com
Soporte: info@540innova.com
Licencia: LGPL-3
