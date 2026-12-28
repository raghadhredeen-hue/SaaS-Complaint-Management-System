"""The Sprint 1 demo video (scenes 0-16) on the running system, in Arabic, with Playwright, plus the field validation
and the initial logo, and the tenant-admin pages that open from it.

Sprint 4 (automatic analysis): the platform log (S7) and the reports page return with Sprint 6. Saves screenshots in
work/screenshots/rehearsal. Starts from fresh demo data
(reset_demo_data.py): scene 0 sets up the platform administrator.

Needs: web on http://localhost:5173 (proxying /api to the server), smtp_sink.py writing N.eml files.
Usage: python check_rehearsal.py
"""

import email
import email.policy
import os
import re
import struct
import sys
import time
import zlib

from playwright.sync_api import sync_playwright, expect

from live_check_common import BASE, MAIL_DIRECTORY, SHOT_DIRECTORY

MAIL_DIR, SHOT_DIR = str(MAIL_DIRECTORY), str(SHOT_DIRECTORY / "rehearsal")
os.makedirs(SHOT_DIR, exist_ok=True)
results: list[tuple[str, bool, str]] = []


def png_bytes(size: int = 48) -> bytes:
    rows = b"".join(b"\x00" + bytes([30, 58, 138]) * size for _ in range(size))
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


LOGO = os.path.join(SHOT_DIR, "test-logo.png")
with open(LOGO, "wb") as logo_file:
    logo_file.write(png_bytes())


def mail_numbers() -> list[int]:
    return sorted(int(n[:-4]) for n in os.listdir(MAIL_DIR) if n.endswith(".eml") and n[:-4].isdigit())


def newest_mail_number() -> int:
    numbers = mail_numbers()
    return numbers[-1] if numbers else 0


def wait_for_mail(after: int, subject_part: str, recipient: str, timeout: float = 30) -> tuple[str, str]:
    """(subject, html) of the first message after `after` whose subject and recipient match."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        for number in mail_numbers():
            if number <= after:
                continue
            with open(os.path.join(MAIL_DIR, f"{number}.eml"), "rb") as message_file:
                message = email.message_from_binary_file(message_file, policy=email.policy.default)
            subject = str(message["subject"] or "")
            if subject_part in subject and recipient.lower() in str(message["to"] or "").lower():
                body = message.get_body(preferencelist=("html", "plain"))
                return subject, body.get_content() if body else ""
        time.sleep(1)
    raise AssertionError(f"no email «{subject_part}» to {recipient} within {timeout}s")


def first_link(html: str, contains: str) -> str:
    for href in re.findall(r'href="([^"]+)"', html):
        href = href.replace("&amp;", "&")
        if contains in href:
            return href
    raise AssertionError(f"no link containing {contains!r} in the email")


def check(name: str, page, action) -> bool:
    try:
        action()
        results.append((name, True, ""))
        print("PASS", name, flush=True)
        return True
    except Exception as error:  # noqa: BLE001 - every failure is reported, the run goes on
        message = str(error).splitlines()[0][:300]
        results.append((name, False, message))
        print("FAIL", name, "->", message, flush=True)
        try:
            page.screenshot(path=os.path.join(SHOT_DIR, f"FAIL-{len(results):02d}.png"), full_page=True)
        except Exception:  # noqa: BLE001
            pass
        return False


def shot(page, name: str) -> None:
    page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(SHOT_DIR, f"{name}.png"), full_page=True)


def field(page, label: str):
    return page.get_by_label(label, exact=True)


def log_out(page) -> None:
    page.locator("button[aria-label^='قائمة الحساب']").first.click()
    page.get_by_role("menuitem", name="تسجيل الخروج").or_(page.get_by_role("button", name="تسجيل الخروج")).first.click()
    expect(page.get_by_role("button", name="دخول", exact=True)).to_be_visible(timeout=10000)  # back on its login page


LOGIN_PAGE = {"customers": "", "employees": "/employee", "tenant_admin": "/admin"}


def tenant_login(page, slug: str, user: str, password: str, portal: str = "customers") -> None:
    """On the organization's own login page for this account: /login/{slug}, /employee or /admin."""
    page.goto(f"{BASE}/login/{slug}{LOGIN_PAGE[portal]}")  # loaded fresh: the organization's state as it is now
    field(page, "البريد الإلكتروني").fill(user)
    field(page, "كلمة المرور").fill(password)
    page.get_by_role("button", name="دخول", exact=True).click()


def set_password_from_link(page, link: str, password: str, welcome: str) -> None:
    page.goto(link)
    expect(page.get_by_text(welcome).first).to_be_visible(timeout=10000)
    field(page, "كلمة المرور الجديدة").fill(password)
    field(page, "تأكيد كلمة المرور الجديدة").fill(password)
    page.get_by_role("button", name="حفظ كلمة المرور").click()


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    context = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ar")
    platform = context.new_page()
    users = context.new_page()
    console_errors: list[str] = []
    failed_responses: list[str] = []
    current_check = {"name": "start"}
    for tab in (platform, users):
        tab.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        tab.on("response", lambda response: failed_responses.append(
            f"{response.status} {response.request.method} {response.url.replace(BASE, '')} [during: {results[-1][0] if results else 'start'}]"
        ) if response.status >= 400 else None)

    # ---- Part 1 ----
    def scene0():
        users.goto(BASE + "/login/north-telecom")
        expect(users.get_by_role("heading", name="دخول العملاء")).to_be_visible()
        expect(users.get_by_text("Complaint System").first).to_be_visible()
        shot(users, "01-login")
    check("S0 login page", users, scene0)

    def login_validation():
        users.get_by_role("button", name="دخول", exact=True).click()
        expect(users.get_by_text("هذا الحقل مطلوب.").first).to_be_visible()
        assert users.get_by_text("هذا الحقل مطلوب.").count() == 2, "expected 2 required-field errors"
        field(users, "البريد الإلكتروني").fill("not-an-email")
        field(users, "كلمة المرور").fill("x")
        users.get_by_role("button", name="دخول", exact=True).click()
        expect(users.get_by_text("أدخل بريدًا إلكترونيًا صحيحًا.")).to_be_visible()
        shot(users, "02-login-validation")
        field(users, "البريد الإلكتروني").fill("customer@north-telecom.test")
        expect(users.get_by_text("أدخل بريدًا إلكترونيًا صحيحًا.")).to_have_count(0)
        users.get_by_role("button", name="دخول", exact=True).click()
        expect(users.get_by_text("البريد الإلكتروني أو كلمة المرور غير صحيحة.").first).to_be_visible(timeout=10000)
        shot(users, "03-login-refused")
        users.goto(BASE + "/login/north-telecom")
    check("New: login field validation and refusal message", users, login_validation)

    def scene1():
        platform.goto(BASE + "/platform/setup")
        expect(platform.get_by_role("heading", name="تهيئة المنصة")).to_be_visible()
        field(platform, "الاسم").fill("مدير المنصة")
        field(platform, "البريد الإلكتروني").fill("platform.admin@complaints.test")
        field(platform, "كلمة المرور").fill("Platform-Demo-2026")
        platform.get_by_role("button", name="إنشاء حساب مدير المنصة").click()
        expect(platform.get_by_role("heading", name="لوحة المنصة")).to_be_visible(timeout=15000)
        expect(platform.get_by_text("من جهتين مسجّلتين")).to_be_visible()
        shot(platform, "04-platform-dashboard")
    check("S1 platform setup", platform, scene1)

    def scene2():
        before = newest_mail_number()
        platform.get_by_role("link", name="الجهات").first.click()
        platform.get_by_role("button", name="إضافة جهة").click()
        field(platform, "اسم الجهة المسجّل").fill("مصرف الأمل")
        field(platform, "عنوان الجهة").fill("amal-bank")
        field(platform, "الاسم").fill("سارة أحمد")
        field(platform, "البريد الإلكتروني").fill("sara.admin@amal-bank.test")
        platform.locator("input[type=file]").first.set_input_files(LOGO)
        expect(platform.get_by_role("button", name="test-logo.png")).to_be_visible()
        shot(platform, "05-tenant-form-with-logo")
        platform.get_by_role("button", name="إنشاء الجهة وإرسال الرابط").click()
        expect(platform.get_by_text("أُنشئت «مصرف الأمل»").first).to_be_visible(timeout=30000)
        expect(platform.get_by_role("row").filter(has_text="مصرف الأمل")).to_be_visible()
        shot(platform, "06-tenants-after-create")
        global SARA_LINK
        _, html = wait_for_mail(before, "مصرف الأمل", "sara.admin@amal-bank.test")
        SARA_LINK = first_link(html, "/password-reset/confirm")
    check("S2 create organization (with the new initial logo)", platform, scene2)

    def logo_shown():
        users.goto(BASE + "/login")
        branding = users.request.get(BASE + "/api/v1/public/tenant-branding", headers={"X-Tenant-Slug": "amal-bank"})
        assert branding.ok, f"tenant-branding answered {branding.status}"
        data = branding.json()
        assert data.get("logo_url"), f"no logo_url in {data}"
        logo = users.request.get(BASE + data["logo_url"] if data["logo_url"].startswith("/") else data["logo_url"])
        assert logo.ok and logo.body()[:8] == b"\x89PNG\r\n\x1a\n", f"logo answered {logo.status}"
    check("New: the initial logo is saved and served for the new organization", users, logo_shown)

    def scene3():
        set_password_from_link(users, SARA_LINK, "Amal-Admin-2026", "أهلًا بك في مصرف الأمل")
        expect(users.get_by_text("حُفظت كلمة مرورك.").first).to_be_visible(timeout=10000)
        users.get_by_role("link", name="دخول").first.click()
        users.wait_for_url("**/login/amal-bank/admin", timeout=10000)  # her link names the admin page
        tenant_login(users, "amal-bank", "sara.admin@amal-bank.test", "Amal-Admin-2026", "tenant_admin")
        expect(users.get_by_text("سارة أحمد").first).to_be_visible(timeout=15000)
        expect(users.get_by_text("مصرف الأمل").first).to_be_visible()
        shot(users, "07-amal-bank-admin")
        log_out(users)
    check("S3 first tenant admin sets her password and logs in", users, scene3)

    def tenant_registration_validation():
        users.goto(BASE + "/register-organization")
        expect(users.get_by_role("heading", name="سجّل جهتك")).to_be_visible()
        users.get_by_role("button", name="إرسال طلب التسجيل").click()
        expect(users.get_by_text("هذا الحقل مطلوب.").first).to_be_visible()
        field(users, "عنوان الجهة").fill("Bad Slug!")
        field(users, "بريدك الإلكتروني").fill("bad")
        field(users, "كلمة المرور").fill("short")
        users.get_by_role("button", name="إرسال طلب التسجيل").click()
        expect(users.get_by_text("عنوان الجهة من 3 إلى 40 حرفًا", exact=False)).to_be_visible()
        expect(users.get_by_text("أدخل بريدًا إلكترونيًا صحيحًا.")).to_be_visible()
        expect(users.get_by_text("كلمة المرور يجب أن تكون", exact=False)).to_be_visible()
        shot(users, "08-tenant-registration-validation")
    check("New: organization registration field validation", users, tenant_registration_validation)

    def scene4():
        users.goto(BASE + "/register-organization")
        field(users, "اسم الجهة").fill("شركة النور للاتصالات")
        field(users, "عنوان الجهة").fill("alnoor-telecom")
        field(users, "اسمك").fill("خالد العمر")
        field(users, "بريدك الإلكتروني").fill("khaled@alnoor-telecom.test")
        field(users, "كلمة المرور").fill("Alnoor-Admin-2026")
        users.locator("input[type=file]").first.set_input_files(LOGO)
        shot(users, "09-tenant-registration-with-logo")
        users.get_by_role("button", name="إرسال طلب التسجيل").click()
        expect(users.get_by_role("heading", name="استُلم طلب التسجيل")).to_be_visible(timeout=30000)
        users.get_by_role("link", name="العودة إلى الدخول").or_(users.get_by_role("button", name="العودة إلى الدخول")).first.click()
        users.wait_for_url("**/login/alnoor-telecom/admin", timeout=10000)
        expect(users.get_by_text("جهتك بانتظار موافقة فريق المنصة").first).to_be_visible(timeout=10000)  # said before any login
        shot(users, "10-pending-approval")
    check("S4 self-registration (with logo) waits for approval", users, scene4)

    def scene5():
        before = newest_mail_number()
        platform.reload()
        row = platform.get_by_role("row").filter(has_text="شركة النور للاتصالات")
        expect(row.get_by_text("بانتظار الموافقة")).to_be_visible(timeout=10000)
        row.get_by_role("button", name="موافقة").click()
        expect(platform.get_by_text("فُعّلت «شركة النور للاتصالات»").first).to_be_visible(timeout=15000)
        wait_for_mail(before, "فُعّلت", "khaled@alnoor-telecom.test")
        tenant_login(users, "alnoor-telecom", "khaled@alnoor-telecom.test", "Alnoor-Admin-2026", "tenant_admin")
        expect(users.get_by_text("خالد العمر").first).to_be_visible(timeout=15000)
    check("S5 approve the organization, its admin logs in", platform, scene5)

    def scene6():
        row = platform.get_by_role("row").filter(has_text="شركة النور للاتصالات")
        row.get_by_role("button", name="تعليق الجهة").click()
        platform.locator("button:visible", has_text="تعليق الجهة").last.click()
        expect(platform.get_by_text("عُلّقت «شركة النور للاتصالات»").first).to_be_visible(timeout=15000)
        users.reload()
        expect(users.get_by_text("حساب الجهة موقوف مؤقتًا").first).to_be_visible(timeout=15000)
        row = platform.get_by_role("row").filter(has_text="شركة النور للاتصالات")
        row.get_by_role("button", name="إعادة التفعيل").click()
        expect(platform.get_by_text("أُعيد تفعيل «شركة النور للاتصالات»").first).to_be_visible(timeout=15000)
        shot(platform, "11-tenants-after-reactivate")
    check("S6 suspend logs the organization out, reactivate", platform, scene6)

    # ---- Part 2 ----
    def scene8():
        tenant_login(users, "north-telecom", "admin@north-telecom.test", "demo-password-1", "tenant_admin")
        expect(users.get_by_role("heading", name="الشكاوى").first).to_be_visible(timeout=15000)
        users.get_by_role("link", name="الأدوار والصلاحيات").first.click()
        users.get_by_role("button", name="إضافة دور").click()
        field(users, "الاسم بالعربية").fill("موظف متابعة")
        field(users, "الاسم بالإنجليزية").fill("Follow-up employee")
        users.get_by_label("تسجيل انتقال حالة الشكوى").check()
        users.get_by_label("كتابة الملاحظات الداخلية").check()
        users.get_by_role("button", name="حفظ", exact=True).click()
        expect(users.get_by_text("حُفظ الدور.").first).to_be_visible(timeout=10000)
        expect(users.get_by_role("row").filter(has_text="موظف متابعة")).to_be_visible()
        shot(users, "13-roles")
    check("S8 define a role", users, scene8)

    def scene9():
        global LAILA_AFTER
        LAILA_AFTER = newest_mail_number()
        users.get_by_role("link", name="الموظفون").first.click()
        users.get_by_role("button", name="إضافة موظف").click()
        field(users, "الاسم").fill("ليلى حسن")
        field(users, "البريد الإلكتروني").fill("laila.hassan@north-telecom.test")
        field(users, "القسم").select_option(label="الفوترة")
        field(users, "الدور").select_option(label="موظف متابعة")
        users.get_by_role("button", name="إضافة وإرسال الرابط").click()
        expect(users.get_by_text("أُضيف حساب ليلى حسن").first).to_be_visible(timeout=10000)
        shot(users, "14-employees")
        log_out(users)
    check("S9 add an employee with the new role", users, scene9)

    def scene10():
        _, html = wait_for_mail(LAILA_AFTER, "عيّن كلمة مرورك", "laila.hassan@north-telecom.test")
        set_password_from_link(users, first_link(html, "/password-reset/confirm"), "Laila-Demo-2026", "أهلًا بك في")
        expect(users.get_by_text("حُفظت كلمة مرورك.").first).to_be_visible(timeout=10000)
        users.get_by_role("link", name="دخول").first.click()
        users.wait_for_url("**/login/north-telecom/employee", timeout=10000)  # her link names the employee page
        tenant_login(users, "north-telecom", "laila.hassan@north-telecom.test", "Laila-Demo-2026", "employees")
        expect(users.get_by_text("ليلى حسن").first).to_be_visible(timeout=15000)
        expect(users.get_by_role("link", name="الموظفون")).to_have_count(0)
        shot(users, "15-employee-view")
        log_out(users)
    check("S10 employee sets her password, sees only her pages", users, scene10)

    def scene11():
        tenant_login(users, "north-telecom", "admin@north-telecom.test", "demo-password-1", "tenant_admin")
        users.get_by_role("link", name="الموظفون").first.click()
        users.get_by_role("row").filter(has_text="ليلى حسن").get_by_role("button", name="تعديل الموظف").click()
        expect(users.get_by_text("البريد اسم الدخول، فلا يتغيّر بعد الإنشاء.")).to_be_visible()
        field(users, "القسم").select_option(label="الدعم الفني")
        users.get_by_role("button", name="حفظ", exact=True).click()
        expect(users.get_by_text("حُفظ الموظف.").first).to_be_visible(timeout=10000)
        expect(users.get_by_role("row").filter(has_text="ليلى حسن").get_by_text("الدعم الفني")).to_be_visible()
    check("S11 edit the employee, email fixed", users, scene11)

    def admin_pages():
        try:
            for link, heading, name in (("الأقسام", "الأقسام", "16-departments"), ("أنواع الشكاوى", "أنواع الشكاوى", "17-complaint-types"),
                                        ("مستويات الأولوية", "مستويات الأولوية", "18-priority-levels"),
                                        ("الشكاوى", "الشكاوى", "20-complaints")):
                users.get_by_role("link", name=link, exact=True).first.click()
                users.wait_for_load_state("networkidle")
                expect(users.get_by_role("heading", name=heading).first).to_be_visible(timeout=10000)
                shot(users, name)
        finally:
            log_out(users)
    check("Changed tenant-admin pages open (departments, types, levels, complaints)", users, admin_pages)

    # ---- Part 3 ----
    def scene12():
        users.goto(BASE + "/login/north-telecom")
        users.get_by_role("link", name="إنشاء حساب عميل").click()
        expect(users.get_by_role("heading", name="إنشاء حساب عميل")).to_be_visible()
        users.get_by_role("button", name="إنشاء الحساب").click()
        expect(users.get_by_text("هذا الحقل مطلوب.").first).to_be_visible()
        shot(users, "21-customer-registration-validation")
        field(users, "الاسم الكامل").fill("أحمد خليل")
        field(users, "البريد الإلكتروني").fill("ahmad.khalil@example.test")
        users.get_by_label("رقم الهاتف", exact=False).first.fill("0944123456")
        field(users, "كلمة المرور").fill("Ahmad-Demo-2026")
        field(users, "تأكيد كلمة المرور").fill("Ahmad-Demo-2026")
        users.get_by_role("button", name="إنشاء الحساب").click()
        expect(users.get_by_role("heading", name="شكاواي").first).to_be_visible(timeout=15000)
        expect(users.get_by_text("أحمد خليل").first).to_be_visible()
    check("S12 customer registers and is logged in", users, scene12)

    def scene13():
        users.locator("button[aria-label^='قائمة الحساب']").first.click()
        users.get_by_role("menuitem", name="ملفي").or_(users.get_by_role("link", name="ملفي")).first.click()
        field(users, "الاسم").fill("أحمد خليل الحسن")
        users.get_by_label("رقم الهاتف", exact=False).first.fill("0955777888")
        users.get_by_role("button", name="حفظ التغييرات").click()
        expect(users.get_by_text("حُفظت معلوماتك.").first).to_be_visible(timeout=10000)
        expect(users.get_by_text("أحمد خليل الحسن").first).to_be_visible()
    check("S13 my profile", users, scene13)

    def scene14():
        field(users, "كلمة المرور الحالية").fill("Ahmad-Demo-2026")
        field(users, "كلمة المرور الجديدة").fill("Ahmad-New-2026")
        field(users, "تأكيد كلمة المرور الجديدة").fill("Ahmad-New-2026")
        users.get_by_role("button", name="تغيير كلمة المرور").click()
        expect(users.get_by_text("تغيّرت كلمة المرور").first).to_be_visible(timeout=10000)
        log_out(users)
        tenant_login(users, "north-telecom", "ahmad.khalil@example.test", "Ahmad-Demo-2026")
        expect(users.get_by_text("البريد الإلكتروني أو كلمة المرور غير صحيحة.").first).to_be_visible(timeout=10000)
        field(users, "كلمة المرور").fill("Ahmad-New-2026")
        users.get_by_role("button", name="دخول", exact=True).click()
        expect(users.get_by_role("heading", name="شكاواي").first).to_be_visible(timeout=15000)
        log_out(users)
    check("S14 change password, the old one is refused", users, scene14)

    def scene15():
        before = newest_mail_number()
        users.get_by_role("link", name="نسيت كلمة المرور؟").click()
        expect(users.get_by_role("heading", name="استعادة كلمة المرور")).to_be_visible()
        shot(users, "22-password-reset-request")
        field(users, "البريد الإلكتروني").fill("ahmad.khalil@example.test")
        users.get_by_role("button", name="إرسال الرابط").click()
        expect(users.get_by_text("إن كان هذا البريد لحساب لدى الجهة").first).to_be_visible(timeout=10000)
        _, html = wait_for_mail(before, "إعادة تعيين كلمة المرور", "ahmad.khalil@example.test")
        users.goto(first_link(html, "/password-reset/confirm"))
        expect(users.get_by_role("heading", name="تعيين كلمة مرور جديدة")).to_be_visible(timeout=10000)
        shot(users, "23-password-reset-confirm")
        field(users, "كلمة المرور الجديدة").fill("Ahmad-Reset-2026")
        field(users, "تأكيد كلمة المرور الجديدة").fill("Ahmad-Reset-2026")
        users.get_by_role("button", name="حفظ كلمة المرور").click()
        expect(users.get_by_text("حُفظت كلمة المرور الجديدة.").first).to_be_visible(timeout=10000)
        users.get_by_role("link", name="دخول").first.click()
        tenant_login(users, "north-telecom", "ahmad.khalil@example.test", "Ahmad-Reset-2026")
        expect(users.get_by_text("أحمد خليل الحسن").first).to_be_visible(timeout=15000)
        log_out(users)
    check("S15 forgotten password by email", users, scene15)

    def scene16():
        platform.get_by_role("link", name="لوحة المنصة").first.click()
        expect(platform.get_by_text("من 4 جهات مسجّلة")).to_be_visible(timeout=10000)
        expect(platform.get_by_text("مصرف الأمل").first).to_be_visible()
        expect(platform.get_by_text("شركة النور للاتصالات").first).to_be_visible()
        shot(platform, "24-platform-dashboard-4")
    check("S16 platform dashboard shows 4 organizations", platform, scene16)

    def plans_page():
        platform.get_by_role("link", name="خطط الاشتراك").first.click()
        expect(platform.get_by_role("heading", name="خطط الاشتراك").first).to_be_visible(timeout=10000)
        shot(platform, "25-subscription-plans")
    check("Changed platform page opens (subscription plans)", platform, plans_page)

    browser.close()
    print("responses with status >= 400:", len(failed_responses))
    for line in failed_responses:
        print("  ", line[:220])

passed = sum(1 for _, ok, _ in results if ok)
print(f"\nRESULT {passed}/{len(results)} passed")
for name, ok, message in results:
    if not ok:
        print("  FAILED:", name, "->", message)
print("console errors:", len(console_errors))
for text in console_errors[:15]:
    print("  ", text[:200])
sys.exit(0 if passed == len(results) else 1)
