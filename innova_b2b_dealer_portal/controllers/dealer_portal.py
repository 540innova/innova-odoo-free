# -*- coding: utf-8 -*-
# Copyright 2024-2026 540 Innova
# License OPL-1 (Odoo Proprietary License v1.0)

import base64
from odoo import http, _
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager


class InnovaB2bDealerPortal(CustomerPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if 'carpentry_quote_count' in counters:
            partner = request.env.user.partner_id.commercial_partner_id
            values['carpentry_quote_count'] = request.env['innova.dealer.quote'].sudo().search_count([
                ('dealer_partner_id', '=', partner.id)
            ])
        return values

    def _get_dealer_quote_or_redirect(self, quote_id):
        partner = request.env.user.partner_id.commercial_partner_id
        quote = request.env['innova.dealer.quote'].sudo().browse(int(quote_id))
        if not quote.exists() or quote.dealer_partner_id != partner:
            return None
        return quote

    @http.route(['/my/carpentry-quotes', '/my/carpentry-quotes/page/<int:page>'], type='http', auth='user', website=True)
    def portal_my_carpentry_quotes(self, page=1, **kw):
        partner = request.env.user.partner_id.commercial_partner_id
        DealerQuote = request.env['innova.dealer.quote'].sudo()
        domain = [('dealer_partner_id', '=', partner.id)]
        total = DealerQuote.search_count(domain)
        pager = portal_pager(url='/my/carpentry-quotes', total=total, page=page, step=15)
        quotes = DealerQuote.search(domain, limit=15, offset=pager['offset'], order='id desc')

        values = self._prepare_portal_layout_values()
        values.update({
            'quotes': quotes,
            'pager': pager,
            'partner': partner,
            'page_name': 'carpentry_quotes',
        })
        return request.render('innova_b2b_dealer_portal.portal_my_carpentry_quotes_tpl', values)

    @http.route(['/my/carpentry-configurator', '/my/carpentry-configurator/<int:quote_id>'], type='http', auth='user', website=True)
    def portal_carpentry_configurator(self, quote_id=None, **kw):
        partner = request.env.user.partner_id.commercial_partner_id
        DealerQuote = request.env['innova.dealer.quote'].sudo()
        Scheme = request.env['product.scheme.design'].sudo()
        Serie = request.env['product.serie'].sudo()
        Color = request.env['innova.color'].sudo()

        if quote_id:
            quote = self._get_dealer_quote_or_redirect(quote_id)
            if not quote:
                return request.redirect('/my/carpentry-quotes')
        else:
            quote = DealerQuote.create({
                'dealer_partner_id': partner.id,
                'end_customer_name': kw.get('end_customer_name') or 'Cliente Final Proyecto',
                'project_reference': kw.get('project_reference') or 'Obra Residencial',
            })
            default_serie = Serie.search([], limit=1)
            scheme = Scheme.create({
                'name': 'Ventana Corrediza 2 Hojas V-01',
                'is_sale_variant': True,
                'serie_id': default_serie.id if default_serie else False,
                'opening_type': 'corrediza',
                'opening_dir': 'slide_right',
                'width_std': 1500.0,
                'height_std': 1200.0,
                'leaf_count': 2,
            })
            scheme.action_recalculate()
            request.env['innova.dealer.quote.line'].sudo().create({
                'dealer_quote_id': quote.id,
                'item_code': 'V-01',
                'scheme_design_id': scheme.id,
                'quantity': 1,
            })

        active_line_id = int(kw.get('line_id')) if kw.get('line_id') else (quote.line_ids[0].id if quote.line_ids else 0)
        active_line = quote.line_ids.filtered(lambda l: l.id == active_line_id)[:1]

        values = self._prepare_portal_layout_values()
        values.update({
            'quote': quote,
            'active_line': active_line,
            'partner': partner,
            'series_list': Serie.search([], order='id asc'),
            'colors_list': Color.search([], order='id asc'),
            'page_name': 'carpentry_configurator',
        })
        return request.render('innova_b2b_dealer_portal.portal_carpentry_configurator_tpl', values)

    @http.route('/my/carpentry-configurator/<int:quote_id>/update-header', type='http', auth='user', methods=['POST'], website=True)
    def portal_update_quote_header(self, quote_id, **post):
        quote = self._get_dealer_quote_or_redirect(quote_id)
        if quote and quote.state in ('draft', 'quoted'):
            quote.write({
                'end_customer_name': post.get('end_customer_name') or quote.end_customer_name,
                'end_customer_phone': post.get('end_customer_phone') or '',
                'project_reference': post.get('project_reference') or '',
                'notes': post.get('notes') or '',
            })
        return request.redirect(f'/my/carpentry-configurator/{quote.id}')

    @http.route('/my/carpentry-configurator/<int:quote_id>/add-line', type='http', auth='user', methods=['POST'], website=True)
    def portal_add_quote_line(self, quote_id, **post):
        quote = self._get_dealer_quote_or_redirect(quote_id)
        if not quote or quote.state not in ('draft', 'quoted'):
            return request.redirect('/my/carpentry-quotes')
        next_idx = len(quote.line_ids) + 1
        code = f"V-{next_idx:02d}"
        default_serie = request.env['product.serie'].sudo().search([], limit=1)
        scheme = request.env['product.scheme.design'].sudo().create({
            'name': f'Abertura {code}',
            'is_sale_variant': True,
            'serie_id': default_serie.id if default_serie else False,
            'opening_type': 'corrediza',
            'width_std': 1200.0,
            'height_std': 1200.0,
            'leaf_count': 2,
        })
        scheme.action_recalculate()
        new_line = request.env['innova.dealer.quote.line'].sudo().create({
            'dealer_quote_id': quote.id,
            'item_code': code,
            'scheme_design_id': scheme.id,
            'quantity': 1,
        })
        return request.redirect(f'/my/carpentry-configurator/{quote.id}?line_id={new_line.id}')

    @http.route('/my/carpentry-configurator/api/recalc_line', type='json', auth='user')
    def portal_api_recalc_line(self, line_id, payload):
        line = request.env['innova.dealer.quote.line'].sudo().browse(int(line_id))
        partner = request.env.user.partner_id.commercial_partner_id
        if not line.exists() or line.dealer_quote_id.dealer_partner_id != partner:
            return {'error': 'Acceso denegado'}

        quote = line.dealer_quote_id
        if quote.state not in ('draft', 'quoted'):
            return {'error': 'El presupuesto ya fue enviado a fábrica y está bloqueado.'}

        if 'item_code' in payload:
            line.item_code = payload['item_code']
        if 'quantity' in payload:
            line.quantity = max(1, int(payload['quantity'] or 1))

        scheme = line.scheme_design_id
        if scheme:
            scheme_vals = {}
            if 'name' in payload and payload['name']:
                scheme_vals['name'] = payload['name']
            if 'serie_id' in payload:
                scheme_vals['serie_id'] = int(payload['serie_id']) if payload['serie_id'] else False
            if 'innova_color_id' in payload:
                scheme_vals['innova_color_id'] = int(payload['innova_color_id']) if payload['innova_color_id'] else False
            if 'opening_type' in payload:
                scheme_vals['opening_type'] = payload['opening_type']
            if 'opening_dir' in payload:
                scheme_vals['opening_dir'] = payload['opening_dir']
            if 'width_std' in payload:
                scheme_vals['width_std'] = max(250.0, float(payload['width_std'] or 1200.0))
            if 'height_std' in payload:
                scheme_vals['height_std'] = max(250.0, float(payload['height_std'] or 1200.0))
            if 'leaf_count' in payload:
                scheme_vals['leaf_count'] = max(1, int(payload['leaf_count'] or 1))
            if 'glazing_spec_mode' in payload and 'glazing_spec_mode' in scheme._fields:
                scheme_vals['glazing_spec_mode'] = payload['glazing_spec_mode']
            if 'trim_mode' in payload and 'trim_mode' in scheme._fields:
                scheme_vals['trim_mode'] = payload['trim_mode']
            if 'mosquito_mode' in payload and 'mosquito_mode' in scheme._fields:
                scheme_vals['mosquito_mode'] = payload['mosquito_mode']

            if scheme_vals:
                scheme.write(scheme_vals)
            scheme.action_recalculate()

        line._compute_line_prices()
        quote._compute_totals()

        return {
            'ok': True,
            'svg': str(scheme.technical_svg or ''),
            'wind_status': getattr(scheme, 'wind_check_status', 'ok') or 'ok',
            'ix_provided': round(float(getattr(scheme, 'provided_ix_cm4', 0.0) or 0.0), 2),
            'ix_required': round(float(getattr(scheme, 'required_ix_cm4', 0.0) or 0.0), 2),
            'line_factory_unit': line.factory_net_unit_price,
            'line_factory_sub': line.factory_net_subtotal,
            'line_retail_unit': line.end_customer_unit_price,
            'line_retail_sub': line.end_customer_subtotal,
            'quote_factory_total': quote.factory_net_total,
            'quote_retail_total': quote.end_customer_total,
            'quote_margin_total': quote.dealer_margin_amount,
            'currency_symbol': quote.currency_id.symbol or 'Bs',
        }

    @http.route('/my/carpentry-configurator/<int:quote_id>/brand-pdf', type='http', auth='user')
    def portal_download_whitelabel_pdf(self, quote_id, **kw):
        quote = self._get_dealer_quote_or_redirect(quote_id)
        if not quote:
            return request.redirect('/my/carpentry-quotes')
        if quote.state == 'draft':
            quote.action_mark_quoted()

        pdf_bytes, _ = request.env['ir.actions.report'].sudo()._render_qweb_pdf(
            'innova_b2b_dealer_portal.action_report_dealer_whitelabel_quote',
            [quote.id],
        )
        filename = f"Cotizacion_{quote.name}_{quote.end_customer_name}.pdf".replace(' ', '_')
        headers = [
            ('Content-Type', 'application/pdf'),
            ('Content-Length', len(pdf_bytes)),
            ('Content-Disposition', f'attachment; filename="{filename}"'),
        ]
        return request.make_response(pdf_bytes, headers=headers)

    @http.route('/my/carpentry-configurator/<int:quote_id>/submit-order', type='http', auth='user', methods=['POST'], website=True)
    def portal_submit_factory_order(self, quote_id, **post):
        quote = self._get_dealer_quote_or_redirect(quote_id)
        if quote and quote.state in ('draft', 'quoted'):
            quote.action_submit_to_factory_order()
        return request.redirect(f'/my/carpentry-configurator/{quote.id}')

    @http.route('/my/carpentry-branding', type='http', auth='user', methods=['GET', 'POST'], website=True)
    def portal_carpentry_branding(self, **post):
        partner = request.env.user.partner_id.commercial_partner_id
        saved = False
        if request.httprequest.method == 'POST':
            vals = {
                'dealer_brand_name': post.get('dealer_brand_name') or partner.name,
                'dealer_brand_primary_color': post.get('dealer_brand_primary_color') or '#0f172a',
                'dealer_retail_markup_percent': float(post.get('dealer_retail_markup_percent') or 35.0),
                'dealer_terms_text': post.get('dealer_terms_text') or '',
            }
            logo_file = request.httprequest.files.get('dealer_brand_logo')
            if logo_file and logo_file.filename:
                vals['dealer_brand_logo'] = base64.b64encode(logo_file.read())
            partner.sudo().write(vals)
            saved = True

        values = self._prepare_portal_layout_values()
        values.update({
            'partner': partner,
            'saved': saved,
            'page_name': 'carpentry_branding',
        })
        return request.render('innova_b2b_dealer_portal.portal_carpentry_branding_tpl', values)
