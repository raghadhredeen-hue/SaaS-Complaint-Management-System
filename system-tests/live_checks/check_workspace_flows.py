"""Live check: the pages the other checks only open, used the way people use them.

The tenant admin's settings (profile, branding, departments, priority levels, complaint types, the complaint form,
the analysis threshold, delegation), then one complaint from the customer's form to its closing: the staff route,
prioritise, assign, date, note, attach, start and resolve it, the customer sees the resolution (not the internal
note nor the staff file) and rates it, the staff close it and read its audit log. Then an employee escalates, the
reports and the organization audit log show the work, and the platform admin edits a subscription plan.
Names carry a run suffix, so the check also runs again on the same data.

Sprint 5 (complaint handling): the organization's settings, one complaint from the customer's form to its closing
(routed, prioritised, assigned, dated, noted, given a staff file, started, resolved and closed; the customer sees the
resolution, not the internal note nor the staff file), an employee's escalation, and the platform admin's
subscription plan. The rating, the complaint's audit log, the reports and the organization audit log return with
Sprint 6; until the list's search returns with it too, a complaint is found by its reference in the list's rows.
"""

import base64
import re
import sys
import time

from playwright.sync_api import expect, sync_playwright

from live_check_common import (BASE, SHOT_DIRECTORY, WORK_DIRECTORY, CheckResults, access_token, call,
                               submit_complaint_by_api, ui_login)

TENANT = "north-telecom"
ADMIN = ("admin@north-telecom.test", "demo-password-1")
EMPLOYEE = ("billing.employee@north-telecom.test", "demo-password-1")
CUSTOMER = ("customer@north-telecom.test", "demo-password-1")
PLATFORM = ("platform.admin@complaints.test", "Platform-Demo-2026")
RUN = time.strftime("%H%M%S")
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkaPhfDwAEhgGAWjR9awAAAABJRU5ErkJggg==")
state: dict[str, str] = {}


def files() -> dict[str, str]:
    WORK_DIRECTORY.mkdir(parents=True, exist_ok=True)
    customer_file = WORK_DIRECTORY / f"customer-photo-{RUN}.png"
    staff_file = WORK_DIRECTORY / f"staff-scan-{RUN}.png"
    logo_file = WORK_DIRECTORY / f"logo-{RUN}.png"
    for path in (customer_file, staff_file, logo_file):
        path.write_bytes(PNG)
    return {"customer": str(customer_file), "staff": str(staff_file), "logo": str(logo_file)}


def dialog(page):
    box = page.get_by_role("dialog").last
    box.wait_for(timeout=10000)
    return box


def submit_dialog(page, name: str | None = None):
    box = dialog(page)
    if name:
        box.get_by_role("button", name=name, exact=True).click()
    elif box.locator("button[type='submit']").count():
        box.locator("button[type='submit']").click()
    else:
        box.get_by_role("button").last.click()
    expect(page.get_by_role("dialog")).to_have_count(0, timeout=10000)


def toast(page, text: str) -> None:
    expect(page.get_by_text(text, exact=False).first).to_be_visible(timeout=10000)


def open_complaint(page, area: str, reference: str):
    """The complaint's panel, found by its reference in the list (the list's search returns with Sprint 6)."""
    page.goto(f"{BASE}{area}")
    row = page.get_by_role("row").filter(has_text=reference).first
    opener = row.locator("[aria-controls^='complaint-panel-'][aria-expanded='false']")
    opener.wait_for(timeout=15000)
    panel_id = opener.get_attribute("aria-controls")
    opener.click()
    panel = page.locator(f"[id='{panel_id}']")
    panel.wait_for(timeout=10000)
    page.wait_for_load_state("networkidle")
    return panel


def main() -> None:
    results = CheckResults("workspace flows")
    paths = files()
    SHOT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        admin_context = browser.new_context(viewport={"width": 1366, "height": 900})
        admin = admin_context.new_page()
        ui_login(admin, *ADMIN, TENANT, "tenant_admin")
        admin.wait_for_url(re.compile("/workspace"), timeout=15000)
        customer_context = browser.new_context(viewport={"width": 1366, "height": 900})
        customer = customer_context.new_page()
        ui_login(customer, *CUSTOMER, TENANT, "customers")
        customer.wait_for_url(re.compile("/my-"), timeout=15000)

        def shot(page):
            return lambda number: page.screenshot(path=str(SHOT_DIRECTORY / f"workspace-flows-{number}.png"))

        def tenant_profile():
            admin.goto(BASE + "/workspace/settings/profile")
            admin.get_by_label("بريد التواصل", exact=True).fill("contact@north-telecom.test")
            admin.get_by_label("هاتف التواصل", exact=True).fill("+963111234567")
            admin.get_by_label("ساعات العمل", exact=True).fill("الأحد إلى الخميس، 8:00 إلى 16:00")
            admin.get_by_role("button", name="حفظ", exact=True).click()
            toast(admin, "حُفظ ملف الجهة.")
            admin.reload()
            expect(admin.get_by_label("بريد التواصل", exact=True)).to_have_value("contact@north-telecom.test")
            expect(admin.get_by_label("هاتف التواصل", exact=True)).to_have_value("+963111234567")
        results.run("tenant profile: the contact details are saved and stay after a reload", tenant_profile, shot(admin))

        def branding():
            admin.goto(BASE + "/workspace/settings/branding")
            current = admin.get_by_label("اختر اللون", exact=True).input_value().lower()
            new_colour = "#1E40AF" if current == "#1d4ed8" else "#1D4ED8"  # different from the saved one, also on a rerun
            admin.get_by_label("رمز اللون", exact=True).fill("#FFFF00")
            expect(admin.get_by_text("هذا اللون فاتح", exact=False)).to_be_visible()
            expect(admin.get_by_role("button", name="احفظ اللون")).to_be_disabled()
            admin.get_by_label("رمز اللون", exact=True).fill(new_colour)
            admin.get_by_role("button", name="احفظ اللون").click()
            toast(admin, "حُفظ اللون الرئيسي.")
            admin.locator("input[type='file']").first.set_input_files(paths["logo"])
            toast(admin, "حُفظ الشعار.")
            expect(admin.get_by_role("img", name="الشعار الحالي")).to_be_visible()
            visitor = browser.new_page()
            visitor.goto(f"{BASE}/login/{TENANT}")
            expect(visitor.locator("header img").first).to_be_visible(timeout=10000)
            visitor.close()
            admin.get_by_role("button", name="أزل الشعار").click()
            dialog(admin).get_by_role("button", name="أزل الشعار").click()
            toast(admin, "أُزيل الشعار.")
        results.run("branding: a too-light colour is refused, a new one saved; a logo shows on the login page, then is removed",
                    branding, shot(admin))

        def departments():
            admin.goto(BASE + "/workspace/settings/departments")
            admin.get_by_role("button", name="إضافة قسم").click()
            box = dialog(admin)
            box.locator("button[type='submit']").click()
            empty = box.get_by_label("الاسم بالعربية", exact=True).evaluate("element => element.validationMessage")
            assert empty == "هذا الحقل مطلوب.", f"the empty department name says {empty!r}"
            box.get_by_label("الاسم بالعربية", exact=True).fill(f"الشكاوى العامة {RUN}")
            box.get_by_label("الاسم بالإنجليزية", exact=True).fill(f"General {RUN}")
            box.get_by_label("الوصف", exact=True).fill("عام شكوى ملاحظة اقتراح")
            submit_dialog(admin)
            toast(admin, "حُفظ القسم")
            row = admin.get_by_role("row").filter(has_text=f"الشكاوى العامة {RUN}")
            expect(row).to_have_count(1)
            row.get_by_role("button", name="تعديل القسم").click()
            dialog(admin).get_by_label("الاسم بالإنجليزية", exact=True).fill(f"General complaints {RUN}")
            submit_dialog(admin)
            expect(admin.get_by_role("row").filter(has_text=f"General complaints {RUN}")).to_have_count(1)
            admin.get_by_role("searchbox").fill(f"العامة {RUN}")
            expect(admin.get_by_role("row").filter(has_text=f"General complaints {RUN}")).to_have_count(1)
        results.run("departments: an empty name is refused in Arabic; one is added, edited, and found by the search", departments, shot(admin))

        def priority_levels():
            admin.goto(BASE + "/workspace/settings/priority-levels")
            admin.get_by_role("row").nth(1).wait_for(timeout=10000)
            rows = admin.get_by_role("row").all()[1:]
            active = [row for row in rows if "موقوف" not in row.inner_text()]
            used = {cell for row in rows for cell in re.findall(r"\b[01]\.\d\d\b", row.inner_text())}
            if len(active) >= 5:  # 2 to 5 active levels; a rerun may already have filled them
                return
            score = next(value for value in ("0.95", "0.90", "0.85", "0.80", "0.75") if value not in used)
            admin.get_by_role("button", name="إضافة مستوى").click()
            box = dialog(admin)
            box.get_by_label("الاسم بالعربية", exact=True).fill(f"عاجلة {RUN}")
            box.get_by_label("الاسم بالإنجليزية", exact=True).fill(f"Urgent {RUN}")
            box.get_by_label("الحد الأدنى لدرجة الاستعجال", exact=True).fill(score)
            box.get_by_label("أيام الاستحقاق (اختياري)", exact=True).fill("1")
            box.get_by_label("كلمات تفرض المستوى", exact=True).fill(f"انقطاع كامل {RUN}")
            submit_dialog(admin)
            toast(admin, "حُفظ مستوى الأولوية")
            expect(admin.get_by_role("row").filter(has_text=f"عاجلة {RUN}")).to_have_count(1)
        results.run("priority levels: a fourth level is added with its due days and keyword", priority_levels, shot(admin))

        def complaint_types():
            admin.goto(BASE + "/workspace/settings/complaint-types")
            admin.get_by_role("button", name="إضافة نوع").click()
            box = dialog(admin)
            box.get_by_label("الاسم بالعربية", exact=True).fill(f"انقطاع الخدمة {RUN}")
            box.get_by_label("الاسم بالإنجليزية", exact=True).fill(f"Service outage {RUN}")
            department = box.get_by_label("القسم", exact=True)
            if department.evaluate("element => element.required"):
                box.locator("button[type='submit']").click()
                unchosen = department.evaluate("element => element.validationMessage")
                assert unchosen == "هذا الحقل مطلوب.", f"the unchosen department says {unchosen!r}"
            department.select_option(label="الدعم الفني")
            box.get_by_label("مستوى الأولوية", exact=True).select_option(label="عالية")
            submit_dialog(admin)
            toast(admin, "حُفظ نوع الشكوى")
            expect(admin.get_by_text(f"انقطاع الخدمة {RUN}").first).to_be_visible()
        results.run("complaint types: a type is added with its department and level", complaint_types, shot(admin))

        def complaint_form():
            admin.goto(BASE + "/workspace/settings/complaint-form")
            admin.get_by_role("button", name="أضف حقلًا").click()
            field = admin.get_by_role("listitem").filter(has=admin.get_by_label("التسمية بالعربية")).last
            field.get_by_label("التسمية بالعربية", exact=True).fill(f"رقم العقد {RUN}")
            field.get_by_label("التسمية بالإنجليزية", exact=True).fill(f"Contract number {RUN}")
            field.get_by_label("النوع", exact=True).select_option(label="نص")
            field.get_by_label("إلزامي", exact=True).check()
            admin.get_by_role("button", name="احفظ وانشر النموذج").click()
            toast(admin, "نُشر النموذج، النسخة")
        results.run("complaint form: a required text field is added and the form published", complaint_form, shot(admin))

        def analysis_threshold():
            admin.goto(BASE + "/workspace/settings/ai-analysis")
            threshold = admin.get_by_label("حد الثقة للتصنيف", exact=True)
            expect(threshold).not_to_have_value("", timeout=10000)  # the saved value arrives after the page
            original = threshold.input_value()
            threshold.fill("1.5")
            admin.get_by_role("button", name="حفظ", exact=True).click()
            expect(admin.get_by_role("alert").filter(has_text="بعض الحقول غير صحيحة.")).to_be_visible(timeout=10000)
            admin.reload()
            expect(admin.get_by_label("حد الثقة للتصنيف", exact=True)).to_have_value(original)
            threshold = admin.get_by_label("حد الثقة للتصنيف", exact=True)
            threshold.fill("0.55")
            admin.get_by_role("button", name="حفظ", exact=True).click()
            toast(admin, "حُفظ الحد.")
            admin.reload()
            expect(admin.get_by_label("حد الثقة للتصنيف", exact=True)).to_have_value("0.55")
            admin.get_by_label("حد الثقة للتصنيف", exact=True).fill(original)  # the RabbitMQ check runs after
            admin.get_by_role("button", name="حفظ", exact=True).click()
            toast(admin, "حُفظ الحد.")
        results.run("analysis threshold: 1.5 is refused and the old value kept; 0.55 is saved and kept, then put back", analysis_threshold, shot(admin))

        def delegation():
            admin.goto(BASE + "/workspace/settings/permission-delegations")
            admin.get_by_role("button", name="تفويض موظف").click()
            box = dialog(admin)
            box.get_by_label("الموظف", exact=True).select_option(label="Billing Employee")
            submit_dialog(admin, "حفظ")
            toast(admin, "فُوِّض Billing Employee بتحديد الأولوية")
            row = admin.get_by_role("row").filter(has_text="Billing Employee")
            expect(row).to_have_count(1)
            row.get_by_role("button", name="سحب التفويض").click()
            box = admin.get_by_role("dialog")
            if box.count():
                box.last.locator("button").filter(has_text=re.compile("سحب|تأكيد")).last.click()
            toast(admin, "أُلغي تفويض Billing Employee")
        results.run("delegation: the billing employee is delegated to set priority, then revoked", delegation, shot(admin))

        def empty_complaint():
            customer.goto(BASE + "/my-complaints/new")
            customer.get_by_role("button", name="إرسال الشكوى").click()
            title = customer.get_by_label("عنوان الشكوى", exact=True)
            expect(title).to_be_focused()
            message = title.evaluate("element => element.validationMessage")
            assert message == "هذا الحقل مطلوب.", f"the empty title says {message!r}, not the interface's «هذا الحقل مطلوب.»"
            title.fill("عنوان")
            customer.get_by_role("button", name="إرسال الشكوى").click()
            details = customer.get_by_label("تفاصيل الشكوى", exact=True)
            expect(details).to_be_focused()
            assert details.evaluate("element => element.validationMessage") == "هذا الحقل مطلوب."
            customer.get_by_role("button", name=re.compile(r"^قائمة الحساب")).click()
            customer.get_by_role("menuitem", name="English").click()
            try:
                customer.goto(BASE + "/my-complaints/new")
                customer.get_by_role("button", name="Submit complaint").click()
                english = customer.get_by_label("Title", exact=True).evaluate("element => element.validationMessage")
                assert english == "This field is required.", f"in English the empty title says {english!r}"
            finally:
                customer.get_by_role("button", name=re.compile(r"^Account menu")).click()
                customer.get_by_role("menuitem", name="العربية").click()
                customer.wait_for_function("document.documentElement.lang === 'ar'")
        results.run("customer: an empty complaint is refused field by field, in the interface's language (Arabic, English)",
                    empty_complaint, shot(customer))

        def submit_complaint():
            customer.goto(BASE + "/my-complaints/new")
            customer.get_by_label("عنوان الشكوى", exact=True).fill(f"انقطاع الإنترنت منذ الصباح {RUN}")
            customer.get_by_label("تفاصيل الشكوى", exact=True).fill("انقطع الإنترنت عن المنزل منذ الصباح ولم يعد حتى الآن.")
            customer.get_by_label("نوع الشكوى", exact=True).select_option(label=f"انقطاع الخدمة {RUN}")
            customer.get_by_label(f"رقم العقد {RUN}", exact=False).fill("NT-2026-77")
            for field in customer.locator("main form input[required]").all():  # fields an earlier run published
                if field.input_value() == "":
                    field.fill("NT-2026-77")
            customer.locator("input[type='file']").set_input_files(paths["customer"])
            expect(customer.get_by_text(f"customer-photo-{RUN}.png").first).to_be_visible()
            customer.get_by_role("button", name="إرسال الشكوى").click()
            received = customer.get_by_role("status").filter(has_text="استلمنا شكواك برقم")
            expect(received).to_be_visible(timeout=10000)
            state["reference"] = re.search(r"C-\d+", received.inner_text()).group(0)
            panel = open_complaint(customer, "/my-complaints", state["reference"])
            expect(panel.get_by_text(f"customer-photo-{RUN}.png").first).to_be_visible(timeout=10000)
            expect(panel.get_by_text("سُجّلت الشكوى")).to_be_visible()
        results.run("customer: submits with a type, the form's field and a photo; it is listed with its reference",
                    submit_complaint, shot(customer))

        def staff_sees_submission():
            panel = open_complaint(admin, "/workspace/complaints", state["reference"])
            expect(panel.get_by_text("NT-2026-77").first).to_be_visible(timeout=10000)
            expect(panel.get_by_text(f"customer-photo-{RUN}.png").first).to_be_visible()
        results.run("staff panel: the form's answer and the customer's photo are shown", staff_sees_submission, shot(admin))

        def classify_assign_date():
            panel = open_complaint(admin, "/workspace/complaints", state["reference"])
            panel.get_by_role("button", name="توجيه إلى قسم").click()
            dialog(admin).get_by_role("combobox").first.select_option(label="الدعم الفني")
            submit_dialog(admin)
            panel.get_by_role("button", name="تحديد الأولوية").click()
            dialog(admin).get_by_role("combobox").first.select_option(label="عالية")
            submit_dialog(admin)
            panel.get_by_role("button", name="إسناد إلى موظف").click()
            dialog(admin).get_by_role("combobox").first.select_option(label="Billing Employee")
            submit_dialog(admin)
            expect(panel.get_by_text("Billing Employee").first).to_be_visible(timeout=10000)
            panel.get_by_role("button", name="تعديل موعد الاستحقاق").click()
            box = dialog(admin)
            box.get_by_label("اليوم المستحق", exact=True).fill(time.strftime("%Y-%m-%d", time.localtime(time.time() + 3 * 86400)))
            box.get_by_role("button", name="احفظ الموعد").click()
            toast(admin, "حُدّد موعد استحقاق الشكوى")
            expect(panel.get_by_text("الدعم الفني").first).to_be_visible()
            expect(panel.get_by_text("عالية").first).to_be_visible()
        results.run("staff panel: routed to a department, given a priority, assigned and given a due date",
                    classify_assign_date, shot(admin))

        def note_and_file():
            panel = open_complaint(admin, "/workspace/complaints", state["reference"])
            panel.get_by_label("ملاحظة جديدة", exact=True).fill(f"ملاحظة داخلية للفريق {RUN}")
            panel.get_by_role("button", name="أضف الملاحظة").click()
            toast(admin, "أُضيفت الملاحظة.")
            expect(panel.get_by_text(f"ملاحظة داخلية للفريق {RUN}")).to_be_visible()
            panel.locator("input[type='file']").set_input_files(paths["staff"])
            toast(admin, f"أُرفق «staff-scan-{RUN}.png»")
        results.run("staff panel: an internal note and a staff file are added", note_and_file, shot(admin))

        def start_and_resolve():
            panel = open_complaint(admin, "/workspace/complaints", state["reference"])
            panel.get_by_role("button", name="نقل إلى «قيد المعالجة»").click()
            if admin.get_by_role("dialog").count():
                box = dialog(admin)
                reason = box.get_by_role("textbox")
                if reason.count():
                    reason.first.fill("بدأ الفريق الفني الفحص.")
                box.get_by_role("button", name="تأكيد").click()
            expect(panel.get_by_text(re.compile("«قيد المعالجة»")).first).to_be_visible(timeout=10000)
            panel.get_by_role("button", name=re.compile(r"^نقل إلى «محلولة»$")).click()
            box = dialog(admin)
            box.get_by_label("الحل", exact=True).fill(f"أُعيد تشغيل خط الإنترنت وعاد الاتصال {RUN}.")
            box.get_by_role("button", name="حفظ الحل وإغلاقها كمحلولة").click()
            expect(panel.get_by_text(f"أُعيد تشغيل خط الإنترنت وعاد الاتصال {RUN}.").first).to_be_visible(timeout=10000)
        results.run("staff panel: moved to «قيد المعالجة», then resolved with a summary", start_and_resolve, shot(admin))

        def customer_sees_the_resolution():
            panel = open_complaint(customer, "/my-complaints", state["reference"])
            expect(panel.get_by_text(f"أُعيد تشغيل خط الإنترنت وعاد الاتصال {RUN}.").first).to_be_visible(timeout=10000)
            expect(panel.get_by_text(f"ملاحظة داخلية للفريق {RUN}")).to_have_count(0)
            expect(panel.get_by_text(f"staff-scan-{RUN}.png")).to_have_count(0)
        results.run("customer: sees the resolution, not the internal note nor the staff file",
                    customer_sees_the_resolution, shot(customer))

        def staff_closes():
            panel = open_complaint(admin, "/workspace/complaints", state["reference"])
            panel.get_by_role("button", name="نقل إلى «مغلقة»").click()
            if admin.get_by_role("dialog").count():
                box = dialog(admin)
                reason = box.get_by_role("textbox")
                if reason.count():
                    reason.first.fill("حُلّت وأكّدها الزبون.")
                box.get_by_role("button", name="تأكيد").click()
            expect(panel.get_by_text(re.compile("«مغلقة»")).first).to_be_visible(timeout=10000)
        results.run("staff panel: the complaint is closed and its timeline shows it", staff_closes, shot(admin))

        def employee_escalates():
            admin_token = access_token(*ADMIN)
            customer_token = access_token(*CUSTOMER)
            employees = call("GET", "/api/v1/employees", token=admin_token)[1]
            billing = next(item["account_id"] for item in employees if item["email"] == EMPLOYEE[0])
            body = submit_complaint_by_api(customer_token, f"فاتورة مكررة {RUN}", "وصلتني الفاتورة نفسها مرتين هذا الشهر.")
            reference = body["reference_number"]
            status, answer = call("PUT", f"/api/v1/complaints/{body['complaint_id']}/assignment",
                                  {"assigned_employee_account_id": billing}, token=admin_token)
            assert status == 204, (status, answer)
            context = browser.new_context(viewport={"width": 1366, "height": 900})
            page = context.new_page()
            try:
                ui_login(page, *EMPLOYEE, TENANT, "employees")
                page.wait_for_url(re.compile("/workspace"), timeout=15000)
                panel = open_complaint(page, "/workspace/complaints", reference)
                panel.get_by_role("button", name="صعّد إلى مدير الجهة").click()
                box = dialog(page)
                box.get_by_label("سبب التصعيد", exact=True).fill("الزبون يطلب استرداد المبلغ، وهذا خارج صلاحياتي.")
                box.get_by_role("button", name="صعّد الشكوى").click()
                toast(page, f"صُعّدت الشكوى {reference} إلى مدير الجهة")
            finally:
                context.close()
            panel = open_complaint(admin, "/workspace/complaints", reference)
            expect(panel.get_by_text("صعّد Billing Employee الشكوى إلى مدير الجهة")).to_be_visible(timeout=10000)
        results.run("employee: escalates his complaint to the tenant admin, who sees it in the panel", employee_escalates, shot(admin))

        def subscription_plan():
            context = browser.new_context(viewport={"width": 1366, "height": 900})
            page = context.new_page()
            try:
                page.goto(BASE + "/platform/login")
                page.locator("input[type='email']").fill(PLATFORM[0])
                page.locator("input[type='password']").fill(PLATFORM[1])
                page.locator("button[type='submit']").click()
                page.wait_for_url(re.compile("/platform/dashboard"), timeout=15000)
                page.goto(BASE + "/platform/subscription-plans")
                row = page.get_by_role("row").filter(has_text="الأساسية")
                row.get_by_role("button", name="تعديل الخطة").click()
                box = dialog(page)
                limit = box.get_by_label("الحد الأقصى للشكاوى في الشهر", exact=True)
                original = limit.input_value()
                limit.fill("600")
                box.get_by_role("button", name="حفظ الخطة").click()
                toast(page, "حُفظت الخطة.")
                expect(page.get_by_role("row").filter(has_text="الأساسية").get_by_text("600")).to_be_visible(timeout=10000)
                page.get_by_role("row").filter(has_text="الأساسية").get_by_role("button", name="تعديل الخطة").click()
                dialog(page).get_by_label("الحد الأقصى للشكاوى في الشهر", exact=True).fill(original)
                dialog(page).get_by_role("button", name="حفظ الخطة").click()
                toast(page, "حُفظت الخطة.")
            finally:
                context.close()
        results.run("platform: a subscription plan's monthly limit is edited and saved, then put back", subscription_plan)

        browser.close()
    results.finish()


if __name__ == "__main__":
    sys.exit(main())
