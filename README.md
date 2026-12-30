# Complaint System — Sprint 3: تقديم الشكوى

هذا الفرع (`sprint-3-complaint-submission`) مبني فوق فرع Sprint 2 (`sprint-2-platform-and-tenant-setup`)، ويحمل كود
Sprint 1 وSprint 2 وSprint 3 من المشروع الكامل. المعمارية كما هي: كل مجلد وكل ملف باقٍ في مكانه، وما يخص الـ Sprints التالية بقي
ملفًا يحمل سطرًا واحدًا يذكر الـ Sprint الذي يعود فيه، بلا منطق. مخطط قاعدة البيانات كامل (كل الـ migrations وكل ملفات
`*_tables.py`).

التخطيط يتبع `docs/architecture/SOURCE_CODE_LAYOUT.md`، والأسماء تتبع `docs/architecture/CODE_ORGANIZATION_AND_NAMING.md`.

## ما يشمله الفرع

| المتطلب | ما يعمل |
|---|---|
| **Sprint 3** | |
| FR-09 | نموذج الشكوى الديناميكي: يضيف مدير الجهة الحقول (نص، رقم، تاريخ…) وينشرها، وتُحفظ نسخ النموذج والإجابات في MongoDB |
| FR-10 | تقديم الشكوى: العنوان والتفاصيل والتصنيف الاختياري وحقول النموذج المنشور، ورقم مرجعي للعميل |
| FR-30 | المرفقات: JPG وPNG وPDF وDOCX وXLSX، حتى 5 ملفات بحجم 10MB لكل منها، يحذفها رافعها وحده قبل الإغلاق |
| FR-37 | شكاواي: قائمة العميل بالحالة وتاريخ التقديم، والشكوى في مكانها من القائمة بنصها وإجاباتها وملفاتها ومسارها الزمني |
| FR-02 | حد الشكاوى الشهري في الخطة: تُرفض الشكوى بعده، بحسب شهر الجهة في منطقتها الزمنية |
| **Sprint 2** | |
| FR-03 | لوحة المنصة: عدد الجهات المسجلة والنشطة، وشكاوى كل جهة نشطة |
| FR-02 | خطط الاشتراك: التعريف والتعديل والحذف والخطة الافتراضية، وحدّا الموظفين النشطين والشكاوى الشهرية (حد الشكاوى يُطبَّق من Sprint 3) |
| FR-08 | ملف الجهة: الاسمان وبيانات التواصل والعنوان وساعات العمل والمنطقة الزمنية |
| FR-04 | الهوية البصرية: اللون الرئيسي والشعار، وظهورهما في صفحات الدخول والبريد |
| FR-05 | الأقسام: الإضافة والتعديل والإيقاف والبحث |
| FR-31 | تصنيفات الشكاوى: الإضافة والتعديل والإيقاف، لكل تصنيف قسمه ومستوى أولويته |
| **Sprint 1** | |
| FR-25 | الدخول: صفحات دخول كل جهة برابطها (`/login/<slug>` للعملاء والموظفين، `/login/<slug>/admin` لمدير الجهة)، ودخول مدير المنصة (`/platform/login`) |
| FR-38 | تسجيل العميل لنفسه |
| FR-26 | ملفي: الاسم ورقم الهاتف ولغة الواجهة |
| FR-27 | تغيير كلمة المرور، واستعادتها برابط في البريد |
| FR-28 | الواجهة بالعربية والإنجليزية |
| FR-06 | حسابات الموظفين: الإضافة برابط "عيّن كلمة مرورك"، والتعديل، والتعطيل وإعادة التفعيل |
| FR-07 | الأدوار والصلاحيات |
| FR-01 | حسابات الجهات لدى مدير المنصة: التهيئة الأولى، والإنشاء، والموافقة على طلبات التسجيل ورفضها، والتعليق وإعادة التفعيل |

ما يحتاجه الفرع من الـ Sprints التالية بقي بالقدر الذي يستعمله فقط: أول سطر في المسار الزمني لكل شكوى (`null → new`) من
تتبع الحالة (Sprint 5)، وقراءة العميل لهذا المسار؛ ومستويات الأولوية الافتراضية التي تُزرع عند إنشاء الجهة وتُقرأ في نموذج
التصنيف (صفحة إدارة المستويات في Sprint 4)؛ وصندوق البريد الصادر ومُرحِّله؛ وتسجيل أحداث حسابات الموظفين وملف الجهة
وهويتها ومرفقات الشكاوى في سجل التدقيق وسجل المنصة (صفحتا السجلين في Sprint 6).

## ما أُجّل

| Sprint | المحور |
|---|---|
| 4 | التحليل الآلي: `ai_microservice` و`message_broker` (RabbitMQ) و`department-classifier-training`، صفحة مستويات الأولوية وإعدادات التحليل، الأولوية والتوجيه الآليان، تفويض الأولوية، الشكاوى المتشابهة |
| 5 | معالجة الشكوى: صفحة شكاوى الطاقم ولوحتها، الإسناد وتغيير الحالة والحل، التعليقات الداخلية، المواعيد النهائية، التصعيد |
| 6 | الإشعارات والتقييم والتقارير: بريد الشكاوى (التأكيد للعميل، وشكوى جديدة لمدير الجهة، وبلوغ الحد الشهري)، تقييم الحل، البحث والتصفية، التقارير، التصدير، صفحتا سجل التدقيق وسجل المنصة |

حتى Sprint 4 تبقى الشكوى «جديدة» وقسمها وأولويتها «بانتظار التحليل». قراءة الشكاوى في Sprint 3 للعميل وحده
(`GET /complaints` و`GET /complaints/{complaint_id}` و`GET /complaints/{complaint_id}/status-transitions`)، والطاقم
يتلقى 403 عليها حتى تعود قراءته مع صفحة الشكاوى في Sprint 5. مسارات المرفقات وإجابات النموذج كما في المشروع الكامل: يصل
إليها كل أطراف الشكوى (العميل صاحبها ومدير الجهة). لا شكوى مسندة إلى موظف قبل Sprint 5، فتعطيل الموظف يعدّ صفرًا من
الشكاوى المسندة إليه غير المغلقة (`NoUnclosedAssignedComplaintsUntilSprint5` في
`core_service/authentication/authentication_dependencies.py`)، والقاعدة نفسها ورفضها باقيان ومختبَران.
`tenant_specific_services` نقطة توسعة مستقبلية.

## التشغيل محليًا

يحتاج Python 3.12 أو أحدث، وNode 20 أو أحدث، وPostgreSQL، وMongoDB لنموذج الشكوى. لا يحتاج الفرع إلى RabbitMQ.

```bash
pip install -e message_broker -e connection_pooler -e database_middleware -e "core_service[test]"
cd web_application && npm install && cd ..

export DIRECTORY_DATABASE_URL="postgresql+psycopg://postgres@localhost/complaint_directory"
export TENANT_DATABASE_URL_TEMPLATE="postgresql+psycopg://postgres@localhost/{database_name}"
export POSTGRESQL_ADMIN_URL="postgresql+psycopg://postgres@localhost/postgres"
export ACCESS_TOKEN_SIGNING_KEY="a-local-key-of-at-least-32-characters"
export DOCUMENT_DATABASE_URL="mongodb://localhost:27017"   # نموذج الشكوى وإجاباته (FR-09)

make migrate-all-tenant-databases   # قاعدة الدليل ثم كل قاعدة جهة
make seed-demo-tenants              # جهات deployment/demo_tenants.yaml (يمكن إعادته بأمان)
make run-core-service               # http://127.0.0.1:8000/docs
make run-web-application            # http://localhost:5173 (يمرّر /api إلى Core Service)

# مُرحِّل البريد (يحتاج خادم SMTP؛ دونه تبقى الرسائل منتظرة):
SMTP_HOST=localhost SMTP_PORT=1025 python -m core_service.email_notification_delivery_entrypoint --repeat-every-seconds 15
```

على Windows في cmd: `set NAME=value` بدل `export`، ودون `make` شغّل الأوامر المكتوبة تحت كل هدف في `Makefile`.

مرة واحدة: افتح `http://localhost:5173/platform/setup` لإنشاء مدير المنصة، ثم ادخل من `http://localhost:5173/platform/login`.

الحسابات التجريبية (محليًا فقط). الجهة `north-telecom` وكلمة المرور `demo-password-1`: `admin@north-telecom.test`،
`billing.employee@north-telecom.test`، `support.employee@north-telecom.test`، `customer@north-telecom.test`.
الجهة `south-bank` وكلمة المرور `demo-password-2`: `admin@south-bank.test`، `customer@south-bank.test`.

بعد تغيير مسار أو DTO أعد توليد عميل الواجهة: `make generate-api-client`.

## نقاط الاختبار (API)

كل المسارات تحت `/api/v1`. مسارات الجهة تحتاج الترويسة `X-Tenant-Slug` قبل الدخول، ثم رمز الدخول في `Authorization: Bearer`.

| الطريقة | المسار | المجموعة |
|---|---|---|
| `POST` | `/auth/login` | authentication |
| `POST` | `/platform/auth/login` | authentication |
| `GET` `PATCH` | `/me` | authentication |
| `PUT` | `/me/password` | authentication |
| `POST` | `/customer-registrations` | authentication |
| `POST` | `/auth/password-reset-requests` | authentication |
| `POST` | `/auth/password-resets` | authentication |
| `GET` `POST` | `/employees` | employees |
| `PATCH` | `/employees/{employee_account_id}` | employees |
| `POST` | `/employees/{employee_account_id}/deactivation` | employees |
| `POST` | `/employees/{employee_account_id}/reactivation` | employees |
| `GET` `POST` | `/roles` | roles |
| `PATCH` `DELETE` | `/roles/{role_id}` | roles |
| `GET` | `/permission-codes` | roles |
| `GET` | `/priority-levels` | priority-levels |
| `GET` `POST` | `/departments` | departments |
| `PATCH` | `/departments/{department_id}` | departments |
| `GET` `POST` | `/complaint-types` | complaint-types |
| `PATCH` | `/complaint-types/{complaint_type_id}` | complaint-types |
| `GET` `PUT` | `/tenant/profile` | tenant-profile |
| `PUT` | `/tenant/branding` | tenant-branding |
| `POST` `DELETE` | `/tenant/branding/logo` | tenant-branding |
| `GET` | `/public/tenant-branding` | tenant-branding |
| `GET` | `/public/tenants/{tenant_slug}/logos/{logo_id}` | tenant-branding |
| `GET` `POST` | `/platform/setup` | platform-setup |
| `GET` `POST` | `/platform/tenants` | platform-tenants |
| `PATCH` | `/platform/tenants/{tenant_id}` | platform-tenants |
| `POST` | `/platform/tenants/{tenant_id}/registration-rejection` | platform-tenants |
| `GET` | `/platform/dashboard` | platform-dashboard |
| `GET` `POST` | `/platform/subscription-plans` | subscription-plans |
| `PATCH` `DELETE` | `/platform/subscription-plans/{subscription_plan_id}` | subscription-plans |
| `POST` | `/tenant-registrations` | tenant-registrations |
| `GET` `POST` | `/complaints` | complaints |
| `GET` | `/complaints/{complaint_id}` | complaints |
| `GET` `PUT` | `/complaint-form` | complaint-form |
| `GET` | `/complaints/{complaint_id}/form-answers` | complaint-form |
| `GET` | `/complaint-attachment-rules` | complaint-attachments |
| `GET` `POST` | `/complaints/{complaint_id}/attachments` | complaint-attachments |
| `GET` `DELETE` | `/complaints/{complaint_id}/attachments/{complaint_attachment_id}` | complaint-attachments |
| `GET` | `/complaints/{complaint_id}/status-transitions` | complaint-status-transitions |

## الاختبارات

```bash
make test-all
```

تُتخطّى اختبارات PostgreSQL ما لم يشر `TEST_POSTGRESQL_ADMIN_URL` إلى خادم يُسمح للاختبارات بإنشاء قواعد البيانات وحذفها
فيه، مثل `postgresql+psycopg://postgres@localhost/postgres`.

الفحوص الحية على النظام كله (المتصفح والخادم والبريد): `system-tests\live_checks\run_live_checks.bat` على Windows
(يقرأ `local_env.bat`)، بعد `setup_live_checks.bat` مرة واحدة. تبدأ ببيانات عرض جديدة بعد كتابة `RESET`.
