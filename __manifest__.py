# -*- coding: utf-8 -*-
{
    'name': 'إدارة صيانة المعدات الصناعية',
    'version': '17.0.1.0.0',
    'summary': 'صيانة معدات صناعية: طلبات تصحيحية ووقائية، زمن توقف، تقارير Excel وPDF، واجهة ربط خارجي API',
    'description': """
موديول مخصص لإدارة صيانة المعدات في المنشآت الصناعية:
- سجل معدات وآلات مرقّم تلقائيًا (EQ/0001) مع الحالة والموقع والقسم
- دورة عمل كاملة لطلب الصيانة: مسودة ← مؤكد ← قيد التنفيذ ← منجز / ملغي
- أنواع صيانة: تصحيحية (أعطال) ووقائية مجدولة وفحص دوري، مع حساب زمن التوقف تلقائيًا
- تعيين الفنيين والمواعيد المستهدفة مع تنبيه تلقائي للطلبات المتأخرة (Cron)
- بنود قطع غيار وحساب تلقائي للتكلفة الإجمالية
- معالجات (Wizards): تعيين جماعي للفنيين، وتصدير تقارير Excel (XLSX) بمرشحات
- تقرير أمر عمل PDF جاهز للطباعة والتوقيع
- واجهة ربط خارجي REST/JSON مؤمّنة بمفتاح API لربط الأنظمة والخدمات الخارجية
- صلاحيات وقواعد وصول: مستخدم / مدير
- الكود منظم في مستودع Git جاهز للرفع على GitHub والنشر عبر Odoo.sh
""",
    'author': 'Hashim Gadkareem',
    'category': 'Manufacturing',
    'depends': ['base', 'mail'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'data/cron.xml',
        'data/api_config.xml',
        'wizard/assign_wizard_views.xml',
        'wizard/report_wizard_views.xml',
        'views/equipment_views.xml',
        'views/service_request_views.xml',
        'views/menus.xml',
        'report/work_order_report.xml',
    ],
    'demo': [
        'demo/demo.xml',
    ],
    'application': True,
    'installable': True,
    'license': 'LGPL-3',
}
