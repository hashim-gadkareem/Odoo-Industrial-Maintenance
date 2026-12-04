# -*- coding: utf-8 -*-
from odoo import fields, models


class ServiceRequestAssignWizard(models.TransientModel):
    _name = 'service.request.assign.wizard'
    _description = 'معالج تعيين فني وموعد'

    technician_id = fields.Many2one(
        'res.users', string='الفني المسؤول', required=True)
    date_deadline = fields.Datetime(string='الموعد المستهدف')

    def action_assign(self):
        requests = self.env['service.request'].browse(
            self.env.context.get('active_ids', []))
        vals = {'technician_id': self.technician_id.id}
        if self.date_deadline:
            vals['date_deadline'] = self.date_deadline
        requests.write(vals)
        for rec in requests:
            rec.message_post(
                body='تم تعيين الفني: %s' % self.technician_id.name)
        return {'type': 'ir.actions.act_window_close'}
