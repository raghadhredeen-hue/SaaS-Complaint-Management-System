# الفحوص الحية — Complaint System

تفحص هذه الفحوص النظام وهو يعمل، كما يستعمله الشخص: متصفح حقيقي (Playwright) على الواجهة `http://localhost:5173`، والواجهة تمرّر `/api` إلى Core Service على المنفذ 8000. أمر واحد يعيد تهيئة بيانات العرض، ثم يشغّل الخدمات، ثم ينفّذ الفحوص كلها، ثم يوقف ما شغّله.

## المحتوى

| الملف | عمله |
|---|---|
| `setup_live_checks.bat` | يُشغَّل مرة واحدة: يثبّت `playwright` و`mongomock` ومتصفح Chromium في Python المشروع (`.venv`). فيه تنزيل |
| `run_live_checks.bat` | يقرأ `local_env.bat` ثم يشغّل `run_live_checks.py` |
| `run_live_checks.py` | ينسّق التشغيل كله ويطبع الخلاصة |
| `reset_demo_data.py` | يحذف قواعد العرض ويعيد زرع `north-telecom` و`south-bank`، بعد كتابة `RESET` |
| `launch_core_service.py` | يشغّل Core Service مع MongoDB في الذاكرة، والذكاء الاصطناعي في العملية نفسها أو عبر RabbitMQ |
| `smtp_sink.py` | صندوق بريد تجريبي على المنفذ 1026 يحفظ كل رسالة ملفًا `N.eml` |
| `live_check_common.py` | المسارات والمنافذ ودوال الطلبات وتسجيل الدخول المشتركة |
| `check_rehearsal.py` | بروفة فيديو العرض: المشاهد 0–16 والتحقق من الحقول والشعار (22 فحصًا) |
| `check_search.py` | البحث في صفحات الموظفين والأقسام والجهات، والواجهة الإنجليزية |
| `check_initial_logo.py` | ردود الخادم على الشعار الخاطئ عند إنشاء الجهة وتسجيلها، وعدم بقاء قاعدة بيانات |
| `check_employee_activation.py` | تعطيل الموظف وإعادة تفعيله FR-06 (12 فحصًا) |
| `check_message_broker.py` | مرور الشكاوى عبر RabbitMQ إلى خدمة الذكاء الاصطناعي ورجوع النتيجة (اختياري) |
| `work/` | يُنشأ عند التشغيل: `logs` و`screenshots` و`mail` و`tenant-files`. لا يدخل في git |

## المتطلبات على جهازك

1. PostgreSQL يعمل بالقيم الموجودة في `local_env.bat` (المنفذ 5433).
2. Node.js، وقد شغّلت `npm ci` داخل `web_application`.
3. بيئة Python المشروع `.venv` في جذر المشروع، وفيها حزم المشروع.
4. مرة واحدة فقط: شغّل `system-tests\live_checks\setup_live_checks.bat`.
5. المنافذ 8000 و5173 و1026 فارغة: أوقف خادم Core Service والواجهة إن كانا يعملان. Mailpit على 1025 يمكن أن يبقى.

MongoDB لا يُمَسّ: الفحوص تحفظ النماذج في الذاكرة.

## التشغيل

من أي مكان:

```bat
system-tests\live_checks\run_live_checks.bat
```

قبل الحذف يعرض قائمة قواعد البيانات التي ستُحذف، ولا يتابع إلا إذا كتبت `RESET`. أي إدخال آخر يلغي التشغيل دون تغيير شيء.

**ما يُحذف:** قاعدة الدليل (`demo_directory`)، وكل قاعدة جهة مسجلة فيها، وقواعد الجهات التي تنشئها الفحوص (`tenant_amal_bank` و`tenant_alnoor_telecom` و`tenant_logo_check_*`)، ومحتوى `work/`. بيانات العرض الحالية على جهازك تضيع، ثم تُزرع من جديد كما في القسم 2 من دليل التسجيل.

في النهاية تظهر خلاصة بحالة كل مجموعة فحوص: `PASS` أو `FAIL` أو `SKIP`. رمز الخروج 0 إذا لم يفشل شيء.

## فحص RabbitMQ (اختياري)

يُتخطّى (`SKIP`) إذا لم يكن `MESSAGE_BROKER_URL` مضبوطًا أو لم يجب RabbitMQ. لتشغيله، شغّل RabbitMQ ثم:

```bat
set MESSAGE_BROKER_URL=amqp://guest:guest@localhost:5672/
system-tests\live_checks\run_live_checks.bat
```

يوقف عندها Core Service ويعيد تشغيله في وضع الوسيط، ويشغّل خدمة الذكاء الاصطناعي ومستهلك النتائج، ثم يفحص.

## عند الفشل

- سطر `FAIL` يذكر الفحص والسبب.
- سجلات الخدمات والفحوص في `work\logs`.
- لقطات الشاشة في `work\screenshots`، ومنها لقطات `FAIL-*` عند فشل فحص.
