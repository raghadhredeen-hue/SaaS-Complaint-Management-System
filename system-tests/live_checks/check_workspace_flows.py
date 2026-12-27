"""Live check: the pages the other checks only open, used the way people use them.

The tenant admin's settings (profile, branding, departments, priority levels, complaint types, the complaint form,
the analysis threshold, delegation), then one complaint from the customer's form to its closing: the staff route,
prioritise, assign, date, note, attach, start and resolve it, the customer sees the resolution (not the internal
note nor the staff file) and rates it, the staff close it and read its audit log. Then an employee escalates, the
reports and the organization audit log show the work, and the platform admin edits a subscription plan.
Names carry a run suffix, so the check also runs again on the same data.

Sprint 3 (complaint submission): the organization's profile, branding, departments, complaint types and complaint
form, the customer's empty and complete complaint (a type, the form's field and a photo) with its panel, and the
platform admin's subscription plan. The priority levels, the analysis threshold, delegation, the staff's handling up
to closing, the reports and the organization audit log return with their sprints (4 to 6).
"""

import base64
import re
import sys
import time

from playwright.sync_api import expect, sync_playwright

from live_check_common import BASE, SHOT_DIRECTORY, WORK_DIRECTORY, CheckResults, ui_login

TENANT = "north-telecom"
ADMIN = ("admin@north-telecom.test", "demo-password-1")
CUSTOMER = ("customer@north-telecom.test", "demo-password-1")
PLATFORM = ("platform.admin@complaints.test", "Platform-Demo-2026")
RUN = time.strftime("%H%M%S")
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkaPhfDwAEhgGAWjR9awAAAABJRU5ErkJggg==")
state: dict[str, str] = {}


def files() -> dict[str, str]:
    WORK_DIRECTORY.mkdir(parents=True, exist_ok=True)
    customer_file = WORK_DIRECTORY / f"customer-photo-{RUN}.png"
    logo_file = WORK_DIRECTORY / f"logo-{RUN}.png"
    for path in (customer_file, logo_file):
        path.write_bytes(PNG)
    return {"customer": str(customer_file), "logo": str(logo_file)}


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
            expect(panel.get_by_text("NT-2026-77").first).to_be_visible()  # the form's answer (the staff panel: Sprint 5)
            expect(panel.get_by_text("سُجّلت الشكوى")).to_be_visible()
        results.run("customer: submits with a type, the form's field and a photo; it is listed with its reference",
                    submit_complaint, shot(customer))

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
