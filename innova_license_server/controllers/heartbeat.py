# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import json
from odoo import fields, http
from odoo.http import request


class InnovaLicenseHeartbeatController(http.Controller):

    def _json_response(self, data, status=200):
        return request.make_response(
            json.dumps(data),
            headers=[('Content-Type', 'application/json')],
            status=status,
        )

    @http.route('/api/v1/license/heartbeat', type='http', auth='public', methods=['POST'], csrf=False)
    def license_heartbeat(self, **kw):
        try:
            payload = json.loads(request.httprequest.get_data(as_text=True) or '{}')
        except Exception:
            return self._json_response({'status': 'error', 'message': 'Invalid JSON payload.'}, status=400)

        lic_id = (payload.get('lic_id') or '').strip()
        db_uuid = (payload.get('db_uuid') or '').strip()
        client_ver = int(payload.get('key_ver') or 0)
        reported_users = int(payload.get('active_users') or 0)
        reported_companies = int(payload.get('active_companies') or 0)
        remote_ip = request.httprequest.remote_addr or ''

        if not lic_id or not db_uuid:
            return self._json_response({'status': 'error', 'message': 'Missing lic_id or db_uuid.'}, status=400)

        Contract = request.env['innova.license.contract'].sudo()
        Audit = request.env['innova.license.audit'].sudo()

        contract = Contract.search([('name', '=', lic_id)], limit=1)
        if not contract:
            return self._json_response({'status': 'not_found', 'revoked': False}, status=404)

        if (contract.db_uuid or '').strip() != db_uuid:
            Audit.create({
                'contract_id': contract.id,
                'event_type': 'heartbeat_mismatch',
                'key_version': client_ver,
                'remote_ip': remote_ip,
                'reported_users': reported_users,
                'reported_companies': reported_companies,
                'notes': f'UUID mismatch: {db_uuid}',
            })
            return self._json_response({'status': 'mismatch', 'revoked': False}, status=403)

        if contract.state == 'revoked':
            Audit.create({
                'contract_id': contract.id,
                'event_type': 'heartbeat_ok',
                'key_version': client_ver,
                'remote_ip': remote_ip,
                'reported_users': reported_users,
                'reported_companies': reported_companies,
                'notes': 'Revocada notificada al cliente.',
            })
            return self._json_response({'status': 'revoked', 'revoked': True, 'key_ver': contract.key_version})

        today = fields.Date.context_today(contract)
        server_status = contract.state
        if contract.license_type != 'perpetual' and contract.expiry_date and today > contract.expiry_date:
            server_status = 'expired'

        Audit.create({
            'contract_id': contract.id,
            'event_type': 'heartbeat_ok',
            'key_version': client_ver,
            'remote_ip': remote_ip,
            'reported_users': reported_users,
            'reported_companies': reported_companies,
            'notes': f'Heartbeat OK (v{client_ver}/v{contract.key_version}).',
        })

        if contract.signed_key and contract.key_version > client_ver:
            return self._json_response({
                'status': 'renewed',
                'revoked': False,
                'key_ver': contract.key_version,
                'signed_key': contract.signed_key,
            })

        return self._json_response({'status': server_status, 'revoked': False, 'key_ver': contract.key_version})
