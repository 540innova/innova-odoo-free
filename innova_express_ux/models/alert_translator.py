# -*- coding: utf-8 -*-
from odoo import api, models


class InnovaExpressAlertTranslator(models.AbstractModel):
    _name = 'innova.express.alert.translator'
    _description = 'Traductor de Alertas Técnicas (Ix / Ee) a Lenguaje Comercial'

    @api.model
    def translate_technical_alerts(self, payload):
        """
        Recibe métricas técnicas de ingeniería y devuelve alertas claras para ventas en obra.
        payload: dict con provided_ix_cm4, required_ix_cm4, glass_thickness_mm,
                 glazing_channel_width_mm, width_mm, height_mm.
        """
        data = payload or {}
        alerts = []

        # 1. Validación Estructural de Viento (Ix)
        req_ix = float(data.get('required_ix_cm4') or 0.0)
        prov_ix = float(data.get('provided_ix_cm4') or 0.0)
        if req_ix > 0 and prov_ix > 0 and prov_ix < req_ix:
            ratio = round((prov_ix / req_ix) * 100.0, 1)
            alerts.append({
                'code': 'wind_ix_insufficient',
                'level': 'danger',
                'title': 'Refuerzo por Viento Requerido',
                'commercial_message': (
                    f'Esta abertura es muy alta o grande para la serie elegida '
                    f'(cubre solo el {ratio}% de la resistencia requerida al viento).'
                ),
                'recommended_action': 'Cambia a una serie más robusta (ej. Serie 25 / Línea Pesada) o agrega montante de refuerzo.',
            })

        # 2. Compatibilidad Vidrio vs. Canaleta (Ee)
        glass_mm = float(data.get('glass_thickness_mm') or 0.0)
        channel_mm = float(data.get('glazing_channel_width_mm') or 0.0)
        if glass_mm > 0 and channel_mm > 0 and glass_mm > channel_mm:
            alerts.append({
                'code': 'glazing_channel_incompatible',
                'level': 'danger',
                'title': 'Vidrio Demasiado Grueso para esta Serie',
                'commercial_message': (
                    f'El vidrio seleccionado ({glass_mm:g} mm) no entra en la canaleta '
                    f'máxima de este perfil ({channel_mm:g} mm).'
                ),
                'recommended_action': 'Elige un vidrio de menor espesor o cambia a una serie compatible con DVH.',
            })

        # 3. Advertencia de Dimensiones Extremas en Obra
        width_mm = float(data.get('width_mm') or 0.0)
        height_mm = float(data.get('height_mm') or 0.0)
        if width_mm >= 3000 or height_mm >= 2400:
            alerts.append({
                'code': 'oversized_opening',
                'level': 'warning',
                'title': 'Abertura de Gran Formato',
                'commercial_message': (
                    f'Medidas de gran tamaño ({int(width_mm)} × {int(height_mm)} mm): '
                    f'verifica acceso de transporte e instalación en obra.'
                ),
                'recommended_action': 'Considera dividir con paños fijos o confirmar maniobra de izaje.',
            })

        if not alerts:
            return {
                'status': 'ok',
                'summary': 'Diseño validado: cumple resistencia al viento y compatibilidad de vidrio.',
                'alerts': [{
                    'code': 'all_ok',
                    'level': 'success',
                    'title': 'Ingeniería Aprobada',
                    'commercial_message': 'La serie y el vidrio seleccionados son 100% compatibles para estas medidas.',
                    'recommended_action': 'Listo para cotizar y enviar al cliente.',
                }],
            }

        has_danger = any(a['level'] == 'danger' for a in alerts)
        return {
            'status': 'danger' if has_danger else 'warning',
            'summary': alerts[0]['commercial_message'],
            'alerts': alerts,
        }
