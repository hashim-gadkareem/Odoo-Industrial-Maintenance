# -*- coding: utf-8 -*-
"""وحدات تحكم الموديول:
1) تصدير تقرير الصيانة Excel (XLSX) للمستخدمين المسجلين.
2) واجهة ربط خارجي REST/JSON مؤمّنة بمفتاح API لربط الأنظمة الخارجية.
"""
import io
import json

import xlsxwriter

from odoo import fields, http
from odoo.http import request

STATE_LABELS = dict([
    ('draft', 'مسودة'), ('confirmed', 'مؤكد'),
    ('in_progress', 'قيد التنفيذ'), ('done', 'منجز'),
    ('cancelled', 'ملغي'),
])
TYPE_LABELS = dict([
    ('corrective', 'تصحيحية'), ('preventive', 'وقائية'),
    ('inspection', 'فحص دوري'),
])


class HmReportController(http.Controller):

    @http.route('/hm_industrial/report/xlsx', type='http', auth='user',
                methods=['GET'])
    def report_xlsx(self, date_from=None, date_to=None, state='all', **kw):
        domain = []
        if date_from:
            domain.append(('date_request', '>=', date_from + ' 00:00:00'))
        if date_to:
            domain.append(('date_request', '<=', date_to + ' 23:59:59'))
        if state and state != 'all':
            domain.append(('state', '=', state))
        records = request.env['service.request'].search(
            domain, order='date_request')

        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('طلبات الصيانة')
        ws.right_to_left()
        title_fmt = wb.add_format(
            {'bold': True, 'font_size': 14, 'font_color': '1F3864'})
        head_fmt = wb.add_format({
            'bold': True, 'bg_color': '1F3864', 'font_color': 'FFFFFF',
            'border': 1, 'align': 'center'})
        cell_fmt = wb.add_format({'border': 1})
        num_fmt = wb.add_format({'border': 1, 'num_format': '#,##0.00'})
        total_fmt = wb.add_format(
            {'bold': True, 'border': 1, 'num_format': '#,##0.00',
             'bg_color': 'D9E2F3'})

        ws.merge_range('A1:K1', 'تقرير طلبات صيانة المعدات الصناعية',
                       title_fmt)
        headers = ['رقم الطلب', 'تاريخ الطلب', 'جهة الطلب', 'المعدة',
                   'نوع الصيانة', 'الفني المسؤول', 'الحالة',
                   'إجمالي قطع الغيار', 'تكلفة العمالة',
                   'التكلفة الإجمالية', 'زمن التوقف (ساعة)']
        for col, head in enumerate(headers):
            ws.write(2, col, head, head_fmt)
        row = 3
        sum_parts = sum_labor = sum_total = sum_down = 0.0
        for rec in records:
            ws.write(row, 0, rec.name, cell_fmt)
            ws.write(row, 1, fields.Datetime.to_string(rec.date_request),
                     cell_fmt)
            ws.write(row, 2, rec.partner_id.name or '', cell_fmt)
            ws.write(row, 3, rec.equipment_id.name or '', cell_fmt)
            ws.write(row, 4, TYPE_LABELS.get(rec.request_type, ''),
                     cell_fmt)
            ws.write(row, 5, rec.technician_id.name or '', cell_fmt)
            ws.write(row, 6, STATE_LABELS.get(rec.state, ''), cell_fmt)
            ws.write(row, 7, rec.parts_total, num_fmt)
            ws.write(row, 8, rec.labor_cost, num_fmt)
            ws.write(row, 9, rec.total_cost, num_fmt)
            ws.write(row, 10, rec.downtime_hours, num_fmt)
            sum_parts += rec.parts_total
            sum_labor += rec.labor_cost
            sum_total += rec.total_cost
            sum_down += rec.downtime_hours
            row += 1
        ws.write(row, 6, 'الإجمالي', total_fmt)
        ws.write(row, 7, sum_parts, total_fmt)
        ws.write(row, 8, sum_labor, total_fmt)
        ws.write(row, 9, sum_total, total_fmt)
        ws.write(row, 10, sum_down, total_fmt)
        for col, width in enumerate(
                [12, 19, 24, 26, 13, 20, 12, 15, 13, 15, 14]):
            ws.set_column(col, col, width)
        wb.close()
        data = output.getvalue()
        return request.make_response(data, headers=[
            ('Content-Type',
             'application/vnd.openxmlformats-officedocument.'
             'spreadsheetml.sheet'),
            ('Content-Disposition',
             'attachment; filename="maintenance_report.xlsx"'),
        ])


class HmApiController(http.Controller):
    """واجهة ربط خارجي: قراءة طلبات الصيانة وإنشاؤها من أنظمة خارجية.
    الحماية: مفتاح API في ترويسة X-Api-Key يقارن بقيمة الإعداد
    hm_industrial_maintenance.api_token — الواجهة معطلة إن لم يُضبط المفتاح."""

    def _json(self, payload, status=200):
        return request.make_response(
            json.dumps(payload, ensure_ascii=False), status=status,
            headers=[('Content-Type', 'application/json; charset=utf-8')])

    def _check_token(self):
        configured = request.env['ir.config_parameter'].sudo().get_param(
            'hm_industrial_maintenance.api_token')
        if not configured:
            return self._json(
                {'error': 'API disabled: no token configured'}, 503)
        provided = request.httprequest.headers.get('X-Api-Key', '')
        if provided != configured:
            return self._json({'error': 'invalid or missing API key'}, 401)
        return None

    def _serialize(self, rec):
        return {
            'id': rec.id,
            'code': rec.name,
            'department': rec.partner_id.name,
            'equipment': rec.equipment_id.name or None,
            'equipment_code': rec.equipment_id.code or None,
            'request_type': rec.request_type,
            'state': rec.state,
            'priority': rec.priority,
            'technician': rec.technician_id.name or None,
            'date_request': fields.Datetime.to_string(rec.date_request),
            'date_deadline': rec.date_deadline and
            fields.Datetime.to_string(rec.date_deadline) or None,
            'total_cost': rec.total_cost,
            'downtime_hours': rec.downtime_hours,
            'description': rec.description or '',
        }

    @http.route('/api/v1/maintenance/requests', type='http', auth='public',
                methods=['GET'], csrf=False)
    def api_list(self, state=None, limit=50, **kw):
        err = self._check_token()
        if err:
            return err
        domain = []
        if state:
            domain.append(('state', '=', state))
        try:
            limit = max(1, min(int(limit), 200))
        except (TypeError, ValueError):
            limit = 50
        records = request.env['service.request'].sudo().search(
            domain, order='date_request desc', limit=limit)
        return self._json({
            'count': len(records),
            'requests': [self._serialize(r) for r in records],
        })

    @http.route('/api/v1/maintenance/requests', type='http', auth='public',
                methods=['POST'], csrf=False)
    def api_create(self, **kw):
        err = self._check_token()
        if err:
            return err
        try:
            body = request.get_json_data()
        except Exception:
            body = None
        if not isinstance(body, dict):
            return self._json({'error': 'JSON body required'}, 400)
        title = (body.get('description') or '').strip()
        dept_name = (body.get('department') or '').strip()
        if not dept_name:
            return self._json(
                {'error': 'department is required'}, 400)
        env = request.env
        partner = env['res.partner'].sudo().search(
            [('name', '=', dept_name)], limit=1)
        if not partner:
            partner = env['res.partner'].sudo().create(
                {'name': dept_name, 'is_company': True})
        vals = {
            'partner_id': partner.id,
            'description': title or 'طلب وارد من نظام خارجي',
            'request_type': body.get('request_type') or 'corrective',
            'priority': str(body.get('priority', '1')),
        }
        eq_code = (body.get('equipment_code') or '').strip()
        if eq_code:
            equipment = env['hm.equipment'].sudo().search(
                [('code', '=', eq_code)], limit=1)
            if not equipment:
                return self._json(
                    {'error': 'equipment_code not found'}, 404)
            vals['equipment_id'] = equipment.id
        rec = env['service.request'].sudo().create(vals)
        return self._json(self._serialize(rec), 201)
