# -*- coding: utf-8 -*-
from odoo import api, fields, models


class HmEquipment(models.Model):
    _name = 'hm.equipment'
    _description = 'معدة صناعية'
    _inherit = ['mail.thread']
    _order = 'code'

    name = fields.Char(string='اسم المعدة', required=True, tracking=True)
    code = fields.Char(
        string='كود المعدة', required=True, copy=False, readonly=True,
        default='جديد', tracking=True)
    category = fields.Selection([
        ('production', 'خط إنتاج'),
        ('packaging', 'تعبئة وتغليف'),
        ('utility', 'مرافق وخدمات'),
        ('transport', 'نقل ومناولة'),
        ('other', 'أخرى'),
    ], string='التصنيف', required=True, default='production', tracking=True)
    manufacturer = fields.Char(string='الشركة المصنعة')
    machine_model = fields.Char(string='الموديل')
    serial_no = fields.Char(string='الرقم التسلسلي')
    location = fields.Char(string='الموقع / القسم', tracking=True)
    purchase_date = fields.Date(string='تاريخ الشراء')
    state = fields.Selection([
        ('working', 'تعمل'),
        ('in_maintenance', 'في الصيانة'),
        ('stopped', 'متوقفة'),
    ], string='حالة المعدة', required=True, default='working', tracking=True)
    request_ids = fields.One2many(
        'service.request', 'equipment_id', string='طلبات الصيانة')
    request_count = fields.Integer(
        string='عدد الطلبات', compute='_compute_counts')
    open_request_count = fields.Integer(
        string='طلبات مفتوحة', compute='_compute_counts')
    active = fields.Boolean(default=True)

    @api.depends('request_ids', 'request_ids.state')
    def _compute_counts(self):
        for rec in self:
            rec.request_count = len(rec.request_ids)
            rec.open_request_count = len(rec.request_ids.filtered(
                lambda r: r.state not in ('done', 'cancelled')))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('code', 'جديد') == 'جديد':
                vals['code'] = self.env['ir.sequence'].next_by_code(
                    'hm.equipment') or 'جديد'
        return super().create(vals_list)

    def action_view_requests(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'طلبات صيانة: %s' % self.name,
            'res_model': 'service.request',
            'view_mode': 'kanban,tree,form,pivot',
            'domain': [('equipment_id', '=', self.id)],
            'context': {'default_equipment_id': self.id},
        }
