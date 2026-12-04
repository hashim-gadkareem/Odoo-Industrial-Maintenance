# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import fields, models


class HmReportWizard(models.TransientModel):
    _name = 'hm.report.wizard'
    _description = 'معالج تقرير الصيانة Excel'

    date_from = fields.Date(
        string='من تاريخ',
        default=lambda self: fields.Date.today().replace(day=1))
    date_to = fields.Date(
        string='إلى تاريخ', default=lambda self: fields.Date.today())
    state = fields.Selection([
        ('all', 'كل الحالات'),
        ('draft', 'مسودة'),
        ('confirmed', 'مؤكد'),
        ('in_progress', 'قيد التنفيذ'),
        ('done', 'منجز'),
        ('cancelled', 'ملغي'),
    ], string='الحالة', required=True, default='all')

    def action_export_xlsx(self):
        self.ensure_one()
        url = '/hm_industrial/report/xlsx?date_from=%s&date_to=%s&state=%s' % (
            self.date_from or '', self.date_to or '', self.state)
        return {'type': 'ir.actions.act_url', 'url': url, 'target': 'self'}
