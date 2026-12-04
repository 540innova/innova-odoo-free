from odoo import api, fields, models, _
# -*- coding: utf-8 -*-
from odoo import fields, models, _
from ..hooks import run_innova_demo_population


class InnovaProDemoReloadWizard(models.TransientModel):
    _name = "innova.pro.demo.reload.wizard"
    _description = "Asistente de Carga y Restauración de Datos Demo Industriales 540"

    company_id = fields.Many2one(
        "res.company", string=_("Compañía"), required=True,
        default=lambda self: self.env.company)
    state = fields.Selection(
        selection=[("draft", _("Inicial")), ("done", _("Completado"))],
        default="draft", string=_("Estado"))
    notes = fields.Text(
        string=_("Alcance del Poblador Demo"), readonly=True,
        default=lambda self: _(
            "Verifica y genera de forma idempotente: 30 días de TCO BCB y UFV, Colores y Series 540, "
            "Inventario Inicial por Color, Listas de Materiales con 4 Centros de Trabajo, "
            "Órdenes de Compra con Retenciones y Proyectos de Venta (OT) con Órdenes de Producción y Trabajo."
        ))
    execution_log = fields.Text(
        string=_("Informe Detallado de Ejecución"), readonly=True)

    def action_run_demo_population(self):
        self.ensure_one()
        report_txt = run_innova_demo_population(self.env)
        self.write({
            "state": "done",
            "execution_log": report_txt,
        })
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
        }

    @api.model
    def action_sync_all_enterprise_demo_data(self):
        from ..hooks import _innova_demo_master_sync
        return _innova_demo_master_sync(self.env)
