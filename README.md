# Complaint System — Sprint 5: معالجة الشكوى

هذا الفرع (`complaint-handling`) مبني فوق فرع Sprint 4 (`automatic-analysis`)، ويحمل كود
Sprint 1 إلى Sprint 5 من المشروع الكامل. المعمارية كما هي: كل مجلد وكل ملف باقٍ في مكانه، وما يخص الـ Sprints التالية بقي
ملفًا يحمل سطرًا واحدًا يذكر الـ Sprint الذي يعود فيه، بلا منطق. مخطط قاعدة البيانات كامل (كل الـ migrations وكل ملفات
`*_tables.py`).

التخطيط يتبع `docs/architecture/SOURCE_CODE_LAYOUT.md`، والأسماء تتبع `docs/architecture/CODE_ORGANIZATION_AND_NAMING.md`.

## ما يشمله الفرع

| المتطلب | ما يعمل |
|---|---|
| **Sprint 5** | |
| FR-15 | المسار الزمني للطاقم: كل انتقال بمن نفّذه وسببه (`GET /complaints/{complaint_id}/status-transitions`) |
| FR-16 | تتبع الحالة: جديدة ← قيد المعالجة ← محلولة ← مغلقة، بالانتقالات المسموحة وحدها، وسبب مكتوب حيث تشترطه القواعد |
| FR-17 | الإسناد: يسند مدير الجهة الشكوى إلى موظف نشط، فتظهر في قائمة ذلك الموظف وحده |
| FR-18 | التعليقات الداخلية للطاقم: الكتابة والتعديل والحذف خلال مهلة التعديل، ولا يراها العميل |
| FR-19 | توثيق الحل: لا تصبح الشكوى «محلولة» دون نص الحل، ويراه العميل |
| FR-29 | إعادة الفتح: شكوى مغلقة تعود إلى «قيد المعالجة» بسبب مكتوب؛ وإن كان موظفها معطّلًا عادت بلا إسناد |
| FR-34 | موعد الاستحقاق: من أيام مستوى الأولوية بتقويم الجهة، أو يحدّده الطاقم يدويًا؛ وشارة «متأخرة» في القائمة واللوحة |
| FR-39 | التصعيد: يصعّد الموظف شكواه إلى مدير الجهة بسبب مكتوب، ويظهر في لوحة الشكوى |
| FR-06 | تعطيل الموظف يُرفض ما دامت له شكوى مسندة غير مغلقة، ويذكر عددها؛ ولوحة الشكوى المغلقة تبقى تسمّيه |
| **Sprint 4** | |
| FR-11 | التحليل الآلي: تذهب كل شكوى جديدة عبر RabbitMQ إلى `ai_microservice`، فيصنّفها على أقسام جهتها وحدها، وتعود النتيجة إلى Core Service |
| FR-12 | التوجيه إلى القسم: آليًا إذا بلغت ثقة التصنيف حدّ الجهة، وإلا بقيت للمراجعة اليدوية؛ ويوجّهها مدير الجهة بيده من لوحة الشكوى |
| FR-13 | الأولوية الآلية: من درجة الاستعجال وكلمات كل مستوى؛ وإن لم تعد نتيجة التحليل خلال 10 دقائق أخذت الشكوى المستوى الاحتياطي مع المراجعة اليدوية (`overdue_analysis_recovery_entrypoint`) |
| FR-14 | تحديد الأولوية يدويًا من لوحة الشكوى، وتفويضه لموظفين يختارهم مدير الجهة وسحبه (`/permission-delegations`) |
| FR-36 | إعدادات التحليل: حدّ الثقة للتصنيف لكل جهة |
| FR-35 | الشكاوى المتشابهة: أقرب 3 شكاوى في نطاق ما يراه الحساب (pgvector) |
| FR-40 | التفاصيل المستخرجة من نص الشكوى: التواريخ والمبالغ والأرقام، للطاقم وحده |
| — | الشكوى المكررة المحتملة: شكوى سابقة للعميل نفسه بتشابه 0.90 فأكثر، تظهر شارةً في القائمة وفي اللوحة |
| — | صفحة مستويات الأولوية (2 إلى 5 مستويات) |
| — | صفحة شكاوى الطاقم: القائمة بالقسم والأولوية، ولوحة الشكوى بنصها وإجاباتها وملفاتها وتصنيفها وما سبق |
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

ما يحتاجه الفرع من Sprint 6 بقي بالقدر الذي يستعمله فقط: صندوق البريد الصادر ومُرحِّله؛ وتسجيل أحداث حسابات الموظفين وملف
الجهة وهويتها ومرفقات الشكاوى وتوجيهها وأولويتها في سجل التدقيق وسجل المنصة (صفحتا السجلين في Sprint 6).

## ما أُجّل

| Sprint | المحور |
|---|---|
| 6 | الإشعارات والتقييم والتقارير: بريد الشكاوى (التأكيد للعميل، وشكوى جديدة لمدير الجهة، وبلوغ الحد الشهري، وتغيير الحالة، والإسناد، والتصعيد)، تقييم الحل، البحث والتصفية ومنها «المتأخرة فقط»، التقارير، التصدير، سجل تدقيق الشكوى وصفحتا سجل التدقيق وسجل المنصة |

يقرأ الطاقم الشكاوى (`GET /complaints` و`GET /complaints/{complaint_id}`) بنطاق كل حساب: مدير الجهة يرى كل الشكاوى
ويسندها، والموظف يرى المسندة إليه فقط. استجابة الطاقم فيها الموظف المكلّف وموعد الاستحقاق والتأخر بتقويم الجهة، والقائمة
بالترتيب والصفحات دون بحث أو تصفية (Sprint 6). أحداث معالجة الشكوى (الإسناد، والتعليقات، والموعد، والتصعيد، وإلغاء
الإسناد عند إعادة الفتح) تُطلق في هذا الفرع، ويسجّلها سجل التدقيق ويرسل بريدها حين يعودان في Sprint 6.
مزوّد تحليل المشاعر الخارجي نقطة توسعة اختيارية (`SENTIMENT_PROVIDER_API_KEY`)؛ دونه تأتي الأولوية من كلمات الاستعجال
وحدها. `tenant_specific_services` نقطة توسعة مستقبلية.

## التشغيل محليًا

يحتاج Python 3.12 أو أحدث، وNode 20 أو أحدث، وPostgreSQL، وMongoDB لنموذج الشكوى. RabbitMQ لازم لمسار التحليل
وحده: دون `MESSAGE_BROKER_URL` تُحفظ الشكاوى ولا تُحلَّل.

```bash
pip install -e message_broker -e connection_pooler -e database_middleware -e "core_service[test]" -e "ai_microservice[test]"
cd web_application && npm install && cd ..

export DIRECTORY_DATABASE_URL="postgresql+psycopg://postgres@localhost/complaint_directory"
export TENANT_DATABASE_URL_TEMPLATE="postgresql+psycopg://postgres@localhost/{database_name}"
export POSTGRESQL_ADMIN_URL="postgresql+psycopg://postgres@localhost/postgres"
export ACCESS_TOKEN_SIGNING_KEY="a-local-key-of-at-least-32-characters"
export DOCUMENT_DATABASE_URL="mongodb://localhost:27017"   # نموذج الشكوى وإجاباته (FR-09)
export MESSAGE_BROKER_URL="amqp://guest:guest@localhost:5672/"   # اختياري: التحليل الآلي

make migrate-all-tenant-databases   # قاعدة الدليل ثم كل قاعدة جهة
make seed-demo-tenants              # جهات deployment/demo_tenants.yaml (يمكن إعادته بأمان)
make run-core-service               # http://127.0.0.1:8000/docs
make run-web-application            # http://localhost:5173 (يمرّر /api إلى Core Service)

# مع RabbitMQ، في نافذتين أخريين: خدمة التحليل، ومستهلك نتائجه في Core Service
python -m ai_microservice.microservice_entrypoint
python -m core_service.ai_analysis_result_consumer_entrypoint
# كل بضع دقائق (cron): المستوى الاحتياطي للشكاوى التي تأخر تحليلها أكثر من 10 دقائق
python -m core_service.overdue_analysis_recovery_entrypoint --minutes 10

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
| `GET` `POST` | `/priority-levels` | priority-levels |
| `PATCH` | `/priority-levels/{priority_level_id}` | priority-levels |
| `GET` `PUT` | `/ai-analysis-settings` | ai-analysis-settings |
| `GET` `POST` | `/permission-delegations` | permission-delegations |
| `DELETE` | `/permission-delegations/{permission_delegation_id}` | permission-delegations |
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
| `GET` | `/complaint-status-transition-rules` | complaint-status-transitions |
| `GET` `POST` | `/complaints/{complaint_id}/status-transitions` | complaint-status-transitions |
| `POST` | `/complaints/{complaint_id}/resolution` | complaint-resolution |
| `PUT` | `/complaints/{complaint_id}/assignment` | complaint-assignment |
| `GET` `POST` | `/complaints/{complaint_id}/internal-comments` | internal-comments |
| `PUT` `DELETE` | `/complaints/{complaint_id}/internal-comments/{internal_comment_id}` | internal-comments |
| `PUT` | `/complaints/{complaint_id}/due-date` | complaint-due-date |
| `GET` `POST` | `/complaints/{complaint_id}/escalations` | complaint-escalations |
| `PUT` | `/complaints/{complaint_id}/department` | complaint-department-routing |
| `PUT` | `/complaints/{complaint_id}/priority-level` | complaint-priority-assignment |
| `GET` | `/complaints/{complaint_id}/similar-complaints` | similar-complaints |

## الاختبارات

```bash
make test-all
```

تُتخطّى اختبارات PostgreSQL ما لم يشر `TEST_POSTGRESQL_ADMIN_URL` إلى خادم يُسمح للاختبارات بإنشاء قواعد البيانات وحذفها
فيه، مثل `postgresql+psycopg://postgres@localhost/postgres`.

الفحوص الحية على النظام كله (المتصفح والخادم والبريد): `system-tests\live_checks\run_live_checks.bat` على Windows
(يقرأ `local_env.bat`)، بعد `setup_live_checks.bat` مرة واحدة. تبدأ ببيانات عرض جديدة بعد كتابة `RESET`.
