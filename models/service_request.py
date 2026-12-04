# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ServiceRequest(models.Model):
    _name = 'service.request'
    _description = 'طلب صيانة معدات'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_request desc, id desc'

    name = fields.Char(
        string='رقم الطلب', required=True, copy=False, readonly=True,
        default='جديد', tracking=True)
    partner_id = fields.Many2one(
        'res.partner', string='جهة الطلب', required=True, tracking=True,
        help='القسم أو الجهة صاحبة طلب الصيانة')
    partner_phone = fields.Char(
        string='هاتف جهة الطلب', related='partner_id.phone', store=True)
    request_type = fields.Selection([
        ('corrective', 'صيانة تصحيحية (عطل)'),
        ('preventive', 'صيانة وقائية مجدولة'),
        ('inspection', 'فحص دوري'),
    ], string='نوع الصيانة', required=True, default='corrective', tracking=True)
    equipment_id = fields.Many2one(
        'hm.equipment', string='المعدة', tracking=True, index=True,
        ondelete='restrict', help='المعدة أو الآلة موضوع طلب الصيانة')
    failure_datetime = fields.Datetime(
        string='وقت حدوث العطل', tracking=True,
        help='للصيانة التصحيحية: وقت توقف المعدة عن العمل')
    downtime_hours = fields.Float(
        string='زمن التوقف (ساعة)', compute='_compute_downtime', store=True,
        help='يُحسب تلقائيًا عند إنجاز عطل تصحيحي: من وقت العطل حتى الإنجاز')
    description = fields.Text(string='وصف المشكلة / الخدمة المطلوبة')
    priority = fields.Selection([
        ('0', 'عادية'),
        ('1', 'متوسطة'),
        ('2', 'عالية'),
        ('3', 'عاجلة'),
    ], string='الأولوية', default='1', tracking=True)
    state = fields.Selection([
        ('draft', 'مسودة'),
        ('confirmed', 'مؤكد'),
        ('in_progress', 'قيد التنفيذ'),
        ('done', 'منجز'),
        ('cancelled', 'ملغي'),
    ], string='الحالة', required=True, default='draft', tracking=True)
    technician_id = fields.Many2one(
        'res.users', string='الفني المسؤول', tracking=True)
    date_request = fields.Datetime(
        string='تاريخ الطلب', required=True,
        default=fields.Datetime.now, copy=False)
    date_deadline = fields.Datetime(string='الموعد المستهدف', tracking=True)
    date_done = fields.Datetime(string='تاريخ الإنجاز', readonly=True, copy=False)
    line_ids = fields.One2many(
        'service.request.line', 'request_id', string='قطع الغيار المستخدمة')
    labor_cost = fields.Float(string='تكلفة العمالة', default=0.0)
    parts_total = fields.Float(
        string='إجمالي قطع الغيار', compute='_compute_totals', store=True)
    total_cost = fields.Float(
        string='التكلفة الإجمالية', compute='_compute_totals', store=True)
    is_late = fields.Boolean(
        string='متأخر', compute='_compute_lateness', store=True)
    days_open = fields.Integer(
        string='أيام مفتوح', compute='_compute_lateness')
    rating = fields.Selection([
        ('1', 'ضعيف'),
        ('2', 'مقبول'),
        ('3', 'جيد'),
        ('4', 'جيد جدًا'),
        ('5', 'ممتاز'),
    ], string='تقييم العميل')
    notes = fields.Text(string='ملاحظات داخلية')
    company_id = fields.Many2one(
        'res.company', string='الشركة', required=True,
        default=lambda self: self.env.company)

    @api.depends('request_type', 'failure_datetime', 'date_done', 'state')
    def _compute_downtime(self):
        for rec in self:
            if rec.request_type == 'corrective' and rec.failure_datetime \
                    and rec.date_done:
                delta = rec.date_done - rec.failure_datetime
                rec.downtime_hours = round(
                    max(delta.total_seconds(), 0.0) / 3600.0, 2)
            else:
                rec.downtime_hours = 0.0

    @api.depends('line_ids.subtotal', 'labor_cost')
    def _compute_totals(self):
        for rec in self:
            rec.parts_total = sum(rec.line_ids.mapped('subtotal'))
            rec.total_cost = rec.parts_total + rec.labor_cost

    @api.depends('date_deadline', 'date_request', 'state')
    def _compute_lateness(self):
        now = fields.Datetime.now()
        for rec in self:
            open_state = rec.state not in ('done', 'cancelled')
            rec.is_late = bool(
                open_state and rec.date_deadline and rec.date_deadline < now)
            start = rec.date_done or now if open_state else rec.date_done or now
            base = rec.date_request or now
            rec.days_open = max((start - base).days, 0) if base else 0

    @api.constrains('date_deadline', 'date_request')
    def _check_deadline(self):
        for rec in self:
            if rec.date_deadline and rec.date_request \
                    and rec.date_deadline < rec.date_request:
                raise ValidationError(
                    'الموعد المستهدف لا يمكن أن يكون قبل تاريخ الطلب.')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'جديد') == 'جديد':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'service.request') or 'جديد'
        return super().create(vals_list)

    # ------------------------------------------------------------------
    # Workflow actions
    # ------------------------------------------------------------------
    def action_confirm(self):
        self.write({'state': 'confirmed'})

    def action_start(self):
        self.write({'state': 'in_progress'})

    def action_done(self):
        self.write({'state': 'done', 'date_done': fields.Datetime.now()})
        for rec in self:
            rec.message_post(
                body='تم إنجاز الطلب. التكلفة الإجمالية: %s' % rec.total_cost)

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reopen(self):
        self.write({'state': 'draft', 'date_done': False})

    # ------------------------------------------------------------------
    # Automation (scheduled action): escalate late requests
    # ------------------------------------------------------------------
    @api.model
    def _cron_escalate_late(self):
        """يُستدعى يوميًا من الإجراء المجدول: ينبّه على الطلبات المتأخرة
        وينشئ نشاط متابعة للفني المسؤول."""
        late = self.search([
            ('state', 'in', ('confirmed', 'in_progress')),
            ('date_deadline', '<', fields.Datetime.now()),
        ])
        for rec in late:
            rec.message_post(
                body='تنبيه تلقائي: هذا الطلب تجاوز الموعد المستهدف '
                     'ولم يُنجز بعد.')
            if rec.technician_id:
                rec.activity_schedule(
                    'mail.mail_activity_data_todo',
                    user_id=rec.technician_id.id,
                    summary='طلب متأخر: %s' % rec.name,
                    note='يرجى متابعة الطلب وإنجازه أو تحديث حالته.')
        return True


class ServiceRequestLine(models.Model):
    _name = 'service.request.line'
    _description = 'بند قطع غيار'
    _order = 'id'

    request_id = fields.Many2one(
        'service.request', string='الطلب', required=True, ondelete='cascade')
    name = fields.Char(string='اسم القطعة', required=True)
    qty = fields.Float(string='الكمية', required=True, default=1.0)
    unit_price = fields.Float(string='سعر الوحدة', default=0.0)
    subtotal = fields.Float(
        string='الإجمالي', compute='_compute_subtotal', store=True)

    @api.depends('qty', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.qty * line.unit_price

    @api.constrains('qty')
    def _check_qty(self):
        for line in self:
            if line.qty <= 0:
                raise ValidationError('كمية قطعة الغيار يجب أن تكون أكبر من صفر.')
