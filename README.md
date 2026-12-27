# Complaint System — Sprint 1: إدارة الحسابات

هذا الفرع (`feature/sprint-1-account-management`) يحمل كود Sprint 1 وحده من المشروع الكامل. المعمارية كما هي: كل
مجلد وكل ملف باقٍ في مكانه، وما يخص الـ Sprints التالية بقي ملفًا يحمل سطرًا واحدًا يذكر الـ Sprint الذي يعود فيه، بلا
منطق. مخطط قاعدة البيانات كامل (كل الـ migrations وكل ملفات `*_tables.py`).

التخطيط يتبع `docs/architecture/SOURCE_CODE_LAYOUT.md`، والأسماء تتبع `docs/architecture/CODE_ORGANIZATION_AND_NAMING.md`.

## ما يشمله Sprint 1

| المتطلب | ما يعمل |
|---|---|
| FR-25 | الدخول: صفحات دخول كل جهة برابطها (`/login/<slug>` للعملاء والموظفين، `/login/<slug>/admin` لمدير الجهة)، ودخول مدير المنصة (`/platform/login`) |
| FR-38 | تسجيل العميل لنفسه |
| FR-26 | ملفي: الاسم ورقم الهاتف ولغة الواجهة |
| FR-27 | تغيير كلمة المرور، واستعادتها برابط في البريد |
| FR-28 | الواجهة بالعربية والإنجليزية |
| FR-06 | حسابات الموظفين: الإضافة برابط "عيّن كلمة مرورك"، والتعديل، والتعطيل وإعادة التفعيل |
| FR-07 | الأدوار والصلاحيات |
| FR-01 | حسابات الجهات لدى مدير المنصة: التهيئة الأولى، والإنشاء، والموافقة على طلبات التسجيل ورفضها، والتعليق وإعادة التفعيل |

ما يحتاجه Sprint 1 من غيره بقي بالقدر الذي يستعمله فقط: قراءة الأقسام (FR-05، من بيانات العرض)، وقراءة خطط الاشتراك
وحد الموظفين في الخطة (FR-02)، وصندوق البريد الصادر ومُرحِّله، وتسجيل أحداث حسابات الموظفين في سجل التدقيق (FR-23)،
وقراءة الهوية البصرية العامة وشعار الجهة عند إنشائها (FR-04).

## ما أُجّل

| Sprint | المحور |
|---|---|
| 2 | إدارة المنصة وإعداد الجهة: لوحة المنصة، خطط الاشتراك، ملف الجهة، الهوية البصرية، الأقسام، تصنيفات الشكاوى |
| 3 | تقديم الشكوى: النموذج الديناميكي (MongoDB)، المرفقات، متابعة الزبون لشكاواه، حد الشكاوى الشهري |
| 4 | التحليل الآلي: `ai_microservice` و`message_broker` (RabbitMQ) و`department-classifier-training`، الأولوية والتوجيه الآلي، تفويض الأولوية، الشكاوى المتشابهة |
| 5 | معالجة الشكوى: الإسناد وتغيير الحالة والحل، التعليقات الداخلية، المواعيد النهائية، التصعيد |
| 6 | الإشعارات والتقييم والتقارير: بريد الشكاوى، تقييم الحل، البحث والتصفية، التقارير، التصدير، صفحتا سجل التدقيق وسجل المنصة |

في Sprint 1 لا توجد شكاوى، فتعطيل الموظف يعدّ صفرًا من الشكاوى المسندة إليه غير المغلقة
(`NoUnclosedAssignedComplaintsUntilSprint5` في `core_service/authentication/authentication_dependencies.py`). القاعدة
نفسها ورفضها باقيان ومختبَران. `tenant_specific_services` نقطة توسعة مستقبلية.

## التشغيل محليًا

يحتاج Python 3.12 أو أحدث، وNode 20 أو أحدث، وPostgreSQL. لا يحتاج Sprint 1 إلى RabbitMQ ولا إلى MongoDB.

```bash
pip install -e message_broker -e connection_pooler -e database_middleware -e "core_service[test]"
cd web_application && npm install && cd ..

export DIRECTORY_DATABASE_URL="postgresql+psycopg://postgres@localhost/complaint_directory"
export TENANT_DATABASE_URL_TEMPLATE="postgresql+psycopg://postgres@localhost/{database_name}"
export POSTGRESQL_ADMIN_URL="postgresql+psycopg://postgres@localhost/postgres"
export ACCESS_TOKEN_SIGNING_KEY="a-local-key-of-at-least-32-characters"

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
| `GET` | `/departments` | departments |
| `GET` | `/public/tenant-branding` | tenant-branding |
| `GET` | `/public/tenants/{tenant_slug}/logos/{logo_id}` | tenant-branding |
| `GET` `POST` | `/platform/setup` | platform-setup |
| `GET` `POST` | `/platform/tenants` | platform-tenants |
| `PATCH` | `/platform/tenants/{tenant_id}` | platform-tenants |
| `POST` | `/platform/tenants/{tenant_id}/registration-rejection` | platform-tenants |
| `GET` | `/platform/subscription-plans` | subscription-plans |
| `POST` | `/tenant-registrations` | tenant-registrations |

## الاختبارات

```bash
make test-all
```

تُتخطّى اختبارات PostgreSQL ما لم يشر `TEST_POSTGRESQL_ADMIN_URL` إلى خادم يُسمح للاختبارات بإنشاء قواعد البيانات وحذفها
فيه، مثل `postgresql+psycopg://postgres@localhost/postgres`.

الفحوص الحية على النظام كله (المتصفح والخادم والبريد): `system-tests\live_checks\run_live_checks.bat` على Windows
(يقرأ `local_env.bat`)، بعد `setup_live_checks.bat` مرة واحدة. تبدأ ببيانات عرض جديدة بعد كتابة `RESET`.
