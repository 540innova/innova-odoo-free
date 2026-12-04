# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request


class InnovaTourVideoUploadController(http.Controller):

    @http.route('/innova_tour_video/upload/<int:project_id>', type='http', auth='user', methods=['POST'], csrf=False)
    def upload_live_video_binary(self, project_id, **kwargs):
        video_file = request.httprequest.files.get('video')
        if not video_file:
            return request.make_json_response({'ok': False, 'error': 'No se recibió archivo de video.'}, status=400)

        raw_bytes = video_file.read()
        mime_type = video_file.mimetype or 'video/webm'
        res = request.env['innova.tour.video.project'].upload_live_recorded_video_fast(
            project_id, raw_bytes, mime_type
        )
        return request.make_json_response(res)
