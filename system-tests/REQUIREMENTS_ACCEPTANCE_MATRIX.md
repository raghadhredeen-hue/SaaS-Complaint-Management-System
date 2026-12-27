# مصفوفة قبول المتطلبات (الخطوة 21)

تربط كل متطلب من الـ 39 في `IN_SCOPE_CHECKLIST.md` بالاختبارات الآلية التي تغطيه، وبخطوة قبول يدوية تُجرى على الواجهة.
لا تعلّم هذه المصفوفة أي متطلب `[x]`: يُعلَّم في القائمة بعد اجتياز خطوته اليدوية.

**الاختصارات:** `core:` = `core_service/tests/`، و`ai:` = `ai_microservice/tests/`.
**البيئة اليدوية:** `docker compose -f docker-compose.yml -f docker-compose.development.yml up --build` من `deployment/`، ثم `http://localhost:8080`، والبريد في `http://localhost:8025`، والحسابات التجريبية في `README.md`.
**تشغيل الاختبارات الآلية:** `make test-all` (مع `TEST_POSTGRESQL_ADMIN_URL` لاختبارات PostgreSQL، و`MESSAGE_BROKER_URL` لاختبار RabbitMQ).

## Module 1: Platform & Subscription Management

| المتطلب | الاختبارات الآلية | خطوة القبول اليدوية |
|---|---|---|
| FR-01 Tenant Account Management | `core:platform_administration/test_tenant_account_management.py`، `test_platform_administration_routes.py`، `test_platform_on_postgresql.py`، `test_platform_setup_and_super_admin_login.py`، `core:notifications_and_audit/test_platform_emails.py`، `core:authentication/test_registration_limit.py` | مدير المنصة ينشئ جهة من `/platform/tenants`، ويوافق على جهة سجّلت من `/register-organization`، ويعلّقها ثم يعيدها. التسجيل الثالث لجهة من العنوان نفسه في ساعة يُرفض. |
| FR-02 Subscription Plan Management | `core:platform_administration/test_subscription_plan_management.py`، `test_subscription_plans_on_postgresql.py`، `core:subscription_limits/test_subscription_limit_enforcement.py`، `core:notifications_and_audit/test_plan_limit_email.py` | ينشئ خطة من `/platform/subscription-plans` ويربطها بجهة، وتجاوز حد الشكاوى يُرفض. |
| FR-03 Main Platform Dashboard | `core:platform_administration/test_platform_dashboard_query.py`، `test_platform_on_postgresql.py` | «لوحة المنصة» تعرض الجهات النشطة وعدد شكاوى كل منها. |

## Module 2: Organization Setup & Structure

| المتطلب | الاختبارات الآلية | خطوة القبول اليدوية |
|---|---|---|
| FR-04 Tenant Environment Customization | `core:tenant_setup/test_tenant_branding_management.py`، `test_tenant_branding_routes.py`، `test_tenant_branding_on_postgresql.py`، `test_public_tenant_branding.py` | مدير الجهة يرفع شعارًا ويختار لونًا من «الهوية البصرية»، فيظهران في صفحة الدخول والرأس والبريد. لون فاتح جدًا يُرفض. |
| FR-05 Dynamic Department Management | `core:tenant_setup/test_department_editor.py`، `test_department_routes.py`، `test_department_repository_contract.py` | يضيف قسمًا ويعدّله ويوقفه من «الأقسام». |
| FR-06 Employee Account Management | `core:authentication/test_employee_account_management.py`، `test_employee_account_routes.py`، `test_employee_accounts_on_postgresql.py`، `core:notifications_and_audit/test_employee_invitation_email.py` | ينشئ موظفًا، فيصله رابط «عيّن كلمة مرورك». **تعطيل الموظف مؤجل بقرار صاحب المشروع.** |
| FR-07 Role-Based Access Control | `core:authentication/test_role_management.py`، `test_role_routes.py`، `test_roles_on_postgresql.py`، `test_permission_catalog.py`، `test_account_permission_codes.py` | ينشئ دورًا بصلاحية واحدة من «الأدوار والصلاحيات» ويعطيه لموظف، فلا يرى الموظف إلا ما تسمح به. |
| FR-08 Organization & Structure Settings | `core:tenant_setup/test_tenant_profile_editor.py`، `test_tenant_profile_routes.py`، `test_tenant_profile_on_postgresql.py` | يحفظ ملف الجهة، فيظهر اسمها لكل حساب فيها. |
| FR-31 Complaint Category Management | مدمج في FR-05 (القرار D3): `core:tenant_setup/test_department_editor.py` | كما في FR-05. |

## Module 3: AI & Complaint Processing

| المتطلب | الاختبارات الآلية | خطوة القبول اليدوية |
|---|---|---|
| FR-09 Dynamic Complaint Form Builder | `core:dynamic_form_engine/test_complaint_form_publishing.py`، `test_complaint_form_routes.py`، `test_complaint_form_on_postgresql.py`، `test_form_answer_validation.py` | يضيف حقلًا إلزاميًا من «نموذج الشكوى» وينشر، فيظهر للزبون ويُرفض الإرسال دونه. |
| FR-10 Complaint Submission | `core:complaint_api/test_complaint_submission.py`، `core:end_to_end/test_complaint_journey_from_submission_to_resolution.py` | الزبون يقدّم شكوى من `/my-complaints/new` ويرى رقمها المرجعي. |
| FR-11 AI Text Preprocessing | `ai:text_preprocessing/test_arabic_text_normalizer.py` (والحالات المشتركة في `shared-test-cases/`) | لا خطوة واجهة: يظهر أثره في البحث وفي التصنيف. |
| FR-12 Automated Department Classification | `ai:classification/*`، `ai:pipeline/test_complaint_analysis_pipeline.py`، `core:complaint_lifecycle/analysis_results/test_complaint_department_routing.py` | شكوى عن فاتورة تصل إلى قسم الفوترة دون تدخل. **دقة ≥ 85% لنموذج AraBERT تنتظر الخطوة 16 (ملف البيانات).** |
| FR-13 Automated Priority Assessment | `ai:priority_assessment/*`، `ai:sentiment_analysis/test_google_natural_language_sentiment_client.py`، `ai:text_preprocessing/test_extracted_numbers_are_masked_before_external_call.py`، `core:event_publisher_consumer/test_overdue_analysis_falls_back_to_tenant_fallback_priority_level.py`، `core:complaint_lifecycle/analysis_results/test_priority_assignment_on_postgresql.py` | شكوى فيها كلمة مفروضة تأخذ مستواها. وإن توقف AI أكثر من 10 دقائق تأخذ الشكوى المستوى الاحتياطي. |
| FR-14 Manual Classification Override | `core:complaint_lifecycle/analysis_results/test_manual_department_routing_and_priority_assignment_routes.py`، `core:event_publisher_consumer/test_ai_analysis_result_does_not_replace_manual_override.py`، `core:complaint_lifecycle/analysis_results/test_manual_override_rejects_inactive_priority_level.py`، `core:authentication/test_permission_delegation.py` | المدير يغيّر القسم والأولوية، والموظف المفوَّض يغيّر الأولوية فقط. |
| FR-30 Complaint Attachment Management | `core:complaint_api/test_complaint_attachment_management.py`، `test_complaint_attachment_routes.py`، `test_complaint_attachment_file_types.py`، `test_complaint_attachments_on_postgresql.py` | الزبون يرفق PDF، والموظف المكلّف ينزّله. ملف بنوع غير مسموح يُرفض. |
| FR-35 Similar Complaint Detection | `core:complaint_lifecycle/analysis_results/test_similar_complaints.py`، `test_similar_complaints_on_postgresql.py`، `ai:pipeline/test_complaint_analysis_pipeline.py` | شكويان متشابهتان: تظهر الأولى في «شكاوى متشابهة» عند فتح الثانية. |
| FR-36 AI Settings Configuration | `core:tenant_setup/test_ai_analysis_settings_routes.py`، `core:event_publisher_consumer/test_complaint_created_carries_the_tenant_policy_snapshot.py` | يغيّر عتبة الثقة من «إعدادات التحليل»، فتحملها الشكاوى الجديدة. |

## Module 4: Complaint Handling & Lifecycle Tracking

| المتطلب | الاختبارات الآلية | خطوة القبول اليدوية |
|---|---|---|
| FR-15 Complaint Timeline View | `core:complaint_lifecycle/test_complaint_status_transition_routes.py`، `core:notifications_and_audit/test_audit_log_routes.py` | المدير يفتح شكوى فيرى انتقالاتها بمن نفّذها وسببها، وسجل تدقيقها. |
| FR-16 Complaint Status Tracking | `core:complaint_lifecycle/test_complaint_status_transition_rules.py`، `test_recorder_appends_one_transition_and_updates_current_status.py`، `test_concurrent_status_transitions_keep_one_chain.py`، `test_status_transitions_on_postgresql.py` | الموظف ينقل الشكوى إلى «قيد المعالجة»، وانتقال غير مسموح يُرفض. |
| FR-17 Complaint Assignment | `core:complaint_lifecycle/test_complaint_assignment.py`، `core:authentication/test_complaint_visibility_scope.py` | المدير يسند الشكوى لموظف، فتظهر في قائمته وحده. |
| FR-18 Comments & Notes Addition | `core:complaint_lifecycle/test_internal_comment_posting.py`، `test_internal_comments_due_date_and_escalation_routes.py`، `test_comments_due_dates_and_escalations_on_postgresql.py` | الموظف يكتب تعليقًا داخليًا لا يراه الزبون. |
| FR-19 Final Resolution Documentation | `core:complaint_lifecycle/test_complaint_cannot_be_resolved_without_resolution_summary.py`، `test_complaint_status_transition_routes.py` | الموظف يوثّق الحل، ولا تصبح الشكوى «محلولة» دونه. |
| FR-22 Automated Notification System | `core:notifications/*`، `core:email_delivery/test_smtp_email_sender.py` | تقديم شكوى وتغيير حالتها وإسنادها وتصعيدها يرسل كل منها بريده (يُقرأ في Mailpit). |
| FR-23 Audit Logs | `core:audit_log/*`، `core:platform_administration/test_platform_audit_log.py` | المدير يفتح «سجل التدقيق» ويصفّيه بنوع الإجراء. |
| FR-29 Complaint Reopening | `core:complaint_lifecycle/test_complaint_status_transition_rules.py`، `core:end_to_end/test_complaint_journey_from_submission_to_resolution.py` | شكوى مغلقة تُعاد إلى «قيد المعالجة» بسبب مكتوب فقط. |
| FR-32 Complaint Feedback & Rating | `core:complaint_lifecycle/test_resolution_rating_submission.py`، `test_resolution_rating_routes.py`، `test_resolution_ratings_on_postgresql.py` | الزبون يقيّم الحل بعد توثيقه، مرة واحدة لكل حل. |
| FR-34 Complaint Due Date Management | `core:complaint_lifecycle/test_complaint_due_date_management.py`، `core:tenant_setup/test_priority_level_routes.py` | يحدَّد تاريخ الاستحقاق من الأولوية ويغيّره المدير يدويًا، وتظهر المتأخرة في «المتأخرة فقط». |
| FR-37 Customer Complaint Tracking | `core:authentication/test_customer_sees_status_transitions_without_staff_identity_or_reason.py`، `core:complaint_search_and_reporting/test_complaint_listing.py` | الزبون يرى في `/my-complaints` حالة كل شكوى وتواريخها، دون أسماء الطاقم. |
| FR-39 Complaint Escalation | `core:complaint_lifecycle/test_complaint_escalation.py`، `core:notifications_and_audit/test_assignment_and_escalation_emails.py` | الموظف يصعّد الشكوى بسبب، فيصل المدير بريد. |

## Module 5: Search, Reporting & Export

| المتطلب | الاختبارات الآلية | خطوة القبول اليدوية |
|---|---|---|
| FR-20 Advanced Search | `core:complaint_search_and_reporting/test_complaint_listing.py`، `test_complaint_search_on_postgresql.py` | البحث بـ«الفاتوره» يجد «الفاتورة»، والبحث بالرقم المرجعي يجد الشكوى. |
| FR-21 Advanced Filtering | الملفان نفسهما | التصفية بالحالة والقسم والأولوية والتاريخ، والزبون يرى الحالة والتاريخ فقط. |
| FR-24 Performance Reports & Analytics | `core:complaint_search_and_reporting/test_performance_report.py`، `test_performance_report_on_postgresql.py` | «التقارير» تعرض صفًا لكل قسم وصفًا إجماليًا لآخر 30 يومًا، وفترة معكوسة تُرفض. |
| FR-33 Complaint Export | `core:complaint_search_and_reporting/test_complaint_csv_export.py`، `test_complaint_csv_export_on_postgresql.py` | «تصدير CSV» يفتح في Excel بالعربية سليمة، ومع إجابات النموذج. |

## Module 6: Security, Localization & Quality

| المتطلب | الاختبارات الآلية | خطوة القبول اليدوية |
|---|---|---|
| FR-25 Authentication & Login | `core:authentication/test_login_and_access_token.py`، `test_login_attempt_limit.py`، `test_failed_logins_on_postgresql.py` | 5 محاولات خاطئة متتالية تقفل البريد 15 دقيقة، وتقول الرسالة كم بقي. |
| FR-26 Profile Management | `core:authentication/test_own_profile_and_password_change.py` | «ملفي» يغيّر الاسم والهاتف واللغة، والبريد للعرض فقط. |
| FR-27 Password Change & Reset | `core:authentication/test_password_reset.py`، `test_password_reset_routes.py`، `test_password_reset_request_limit.py`، `test_password_reset_on_postgresql.py`، `test_own_profile_and_password_change.py`، `core:notifications_and_audit/test_password_reset_email.py` | «نسيت كلمة المرور؟» يرسل رابطًا يعمل مرة واحدة. |
| FR-28 Bilingual Interface Support | رسائل البريد باللغتين في `core:notifications/*`. **لا اختبار آلي للواجهة في المستودع** (`tsc` فقط). | تبديل اللغة يقلب الاتجاه والنصوص والتواريخ، ويبقى بعد الدخول التالي. |
| FR-38 Customer Registration | `core:authentication/test_customer_registration.py`، `test_customer_registration_on_postgresql.py`، `test_registration_limit.py`، `core:notifications_and_audit/test_customer_registration_email.py` | الزبون ينشئ حسابه ويدخل فورًا ويصله بريد الترحيب. التسجيل السادس من العنوان نفسه في ساعة يُرفض. |

## عبر المتطلبات

| المحور | الدليل |
|---|---|
| العزل بين الجهات | `core:tenant_resolver/test_no_account_reaches_another_tenants_complaints.py`: كل حساب من جهة أخرى يأخذ 404 على كل مسار للشكوى (قراءة وكتابة)، ورمزها المرسل إلى الجهة الأولى يُرفض 403 على كل مسار، وقوائمها وتقريرها وتصديرها وسجلها لا تعدّ الشكوى، ونتيجة AI تسمّي جهة أخرى لا تغيّر شيئًا. ومعها `test_tenant_resolver.py` و`test_priority_levels_of_one_tenant_never_reach_another.py` و`end_to_end/...::test_each_tenant_works_in_its_own_database`. |
| الضغط | `system-tests/load_test_locustfile.py` (النتائج أدناه). |
| تشغيل Docker | معيار القبول في الخطة: على جهاز نظيف `docker compose up`، ثم الدخول بـ `customer@north-telecom.test` وتقديم شكوى، فتعود بالقسم والأولوية، ويظهر بريدها في Mailpit، ولا يصل حساب جهة إلى جهة أخرى. |
| دقة التصنيف | تنتظر الخطوة 16. |

## نتيجة اختبار الضغط (25/11/2026)

- **الإعداد:** 50 مستخدمًا متزامنًا لمدة 5 دقائق، 5 مستخدمين في الثانية حتى الاكتمال، وموزعون على `north-telecom` و`south-bank`.
  - الزبائن ثلاثة أخماس المستخدمين، والطاقم خُمسان.
  - المسار: nginx بإعداد التطوير، ثم Core Service بعملية uvicorn واحدة كما في الصورة، ثم PostgreSQL 16.
  - خط AI كامل يعمل معهما: RabbitMQ وAI Microservice ومستهلك النتائج.
  - الجهاز جهاز التطوير، لا خادم Staging.
- **النتيجة:**
  - 11,128 طلبًا، دون أي فشل (0%)، بمعدل 37 طلبًا في الثانية.
  - زمن الاستجابة الإجمالي: الوسيط 16 ms، و95% تحت 40 ms، و99% تحت 69 ms، والأقصى 230 ms.
  - الدخول هو الأبطأ: الوسيط 150 ms بسبب تجزئة كلمة المرور.
  - تقديم الشكوى: الوسيط 40 ms، و95% تحت 74 ms.
- **خط AI:** قُدّمت 392 شكوى أثناء الاختبار، وكلها عادت بالقسم والأولوية، فلم تبقَ أي شكوى «بانتظار التحليل».
