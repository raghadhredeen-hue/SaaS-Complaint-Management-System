"""The organization's login pages by link: /login/{tenant} (customers, employees tabs), /login/{tenant}/admin, the
refusals that send an account to its own page, logging out back to that page, /login and the old addresses, the
language and theme buttons, and the employee invitation link. Runs on the data check_rehearsal.py left.
Usage: python check_tenant_login_pages.py
"""

import email
import re

from playwright.sync_api import expect, sync_playwright

from live_check_common import (
    BASE,
    MAIL_DIRECTORY,
    SHOT_DIRECTORY,
    CheckResults,
    access_token,
    call,
)

TENANT = "north-telecom"
CUSTOMER = ("customer@north-telecom.test", "demo-password-1")
ADMIN = ("admin@north-telecom.test", "demo-password-1")
EMPLOYEE = ("laila.hassan@north-telecom.test", "Laila-Demo-2026")
SHOTS = SHOT_DIRECTORY / "tenant-login-pages"
SHOTS.mkdir(parents=True, exist_ok=True)
results = CheckResults("tenant login pages")
HEADING_OF = {f"/login/{TENANT}": "دخول العملاء", f"/login/{TENANT}/employee": "دخول الموظفين",
              f"/login/{TENANT}/admin": "دخول مدير الجهة"}


def fill_and_log_in(page, account: tuple[str, str]) -> None:
    page.get_by_label("البريد الإلكتروني", exact=True).fill(account[0])
    page.get_by_label("كلمة المرور", exact=True).fill(account[1])
    page.get_by_role("button", name="دخول", exact=True).click()


def path_of(page) -> str:
    return re.sub(r"^https?://[^/]+", "", page.url).split("?")[0]


def log_out(page) -> None:
    page.get_by_role("button", name=re.compile("^قائمة الحساب")).first.click()
    page.get_by_role("menuitem", name="تسجيل الخروج").click()


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    pages: list = []

    def fresh_page(width: int = 1440):
        page = browser.new_context(viewport={"width": width, "height": 900}, locale="ar").new_page()
        pages.append(page)
        return page

    def screenshot_of_failure(number: int) -> None:
        if pages:
            pages[-1].screenshot(path=str(SHOTS / f"FAIL-{number:02d}.png"), full_page=True)

    def customers_page():
        page = fresh_page()
        page.goto(f"{BASE}/login/{TENANT}")
        expect(page.get_by_role("heading", name="دخول العملاء")).to_be_visible(timeout=15000)
        expect(page.get_by_role("link", name="عميل", exact=True)).to_have_attribute("aria-current", "page")
        expect(page.get_by_role("link", name="موظف", exact=True)).to_be_visible()
        expect(page.get_by_role("link", name="إنشاء حساب عميل")).to_be_visible()
        expect(page.get_by_text("Complaint System").first).to_be_visible()
        page.screenshot(path=str(SHOTS / "1-customers.png"))
    results.run("1 the customers page shows the two tabs, «دخول العملاء» and the create-account line", customers_page,
                screenshot_of_failure)

    def employee_tab():
        page = fresh_page()
        page.goto(f"{BASE}/login/{TENANT}")
        page.get_by_role("link", name="موظف", exact=True).click()
        expect(page.get_by_role("heading", name="دخول الموظفين")).to_be_visible(timeout=10000)
        assert path_of(page) == f"/login/{TENANT}/employee", page.url
        expect(page.get_by_role("link", name="إنشاء حساب عميل")).to_have_count(0)
        page.go_back()
        expect(page.get_by_role("heading", name="دخول العملاء")).to_be_visible(timeout=10000)
    results.run("2 the employee tab is its own address (Back works) and has no create-account line", employee_tab,
                screenshot_of_failure)

    def admin_page():
        page = fresh_page()
        page.goto(f"{BASE}/login/{TENANT}/admin")
        expect(page.get_by_role("heading", name="دخول مدير الجهة")).to_be_visible(timeout=15000)
        expect(page.get_by_role("link", name="عميل", exact=True)).to_have_count(0)
        expect(page.get_by_role("link", name="إنشاء حساب عميل")).to_have_count(0)
    results.run("3 the admin page has no tabs and says «دخول مدير الجهة»", admin_page, screenshot_of_failure)

    def refused_then_sent(start: str, account, notice: str, link: str, expected_path: str, landing: str):
        def run() -> None:
            page = fresh_page()
            page.goto(f"{BASE}{start}")
            fill_and_log_in(page, account)
            expect(page.get_by_text(notice).first).to_be_visible(timeout=10000)
            page.get_by_role("link", name=link).click()
            expect(page.get_by_role("heading", name=HEADING_OF[expected_path])).to_be_visible(timeout=10000)
            assert path_of(page) == expected_path, page.url
            assert page.get_by_label("البريد الإلكتروني", exact=True).input_value() == account[0]  # kept
            expect(page.get_by_text(notice)).to_have_count(0)  # the last page's refusal is gone
            page.get_by_label("كلمة المرور", exact=True).fill(account[1])
            page.get_by_role("button", name="دخول", exact=True).click()
            page.wait_for_url(f"**{landing}**", timeout=15000)
        return run

    results.run("4 a customer on the employee tab is refused, then logs in from the customer tab", refused_then_sent(
        f"/login/{TENANT}/employee", CUSTOMER, "هذا حساب عميل.", "ادخل من تبويب «عميل»", f"/login/{TENANT}", "/my-complaints"),
        screenshot_of_failure)
    results.run("5 an employee on the customer tab is refused, then logs in from the employee tab", refused_then_sent(
        f"/login/{TENANT}", EMPLOYEE, "هذا حساب موظف.", "ادخل من تبويب «موظف»", f"/login/{TENANT}/employee", "/workspace"),
        screenshot_of_failure)
    results.run("6 the tenant admin on a tab is refused, then logs in from the admin link", refused_then_sent(
        f"/login/{TENANT}/employee", ADMIN, "هذا حساب مدير الجهة.", "ادخل من رابط مدير الجهة", f"/login/{TENANT}/admin",
        "/workspace"), screenshot_of_failure)
    results.run("7 a customer on the admin link is refused, then logs in from the customer tab", refused_then_sent(
        f"/login/{TENANT}/admin", CUSTOMER, "هذا حساب عميل.", "ادخل من تبويب «عميل»", f"/login/{TENANT}", "/my-complaints"),
        screenshot_of_failure)

    def logging_out_returns_to_the_page():
        for start, account, landing in ((f"/login/{TENANT}", CUSTOMER, "/my-complaints"),
                                        (f"/login/{TENANT}/employee", EMPLOYEE, "/workspace"),
                                        (f"/login/{TENANT}/admin", ADMIN, "/workspace")):
            page = fresh_page()
            page.goto(f"{BASE}{start}")
            fill_and_log_in(page, account)
            page.wait_for_url(f"**{landing}**", timeout=15000)
            log_out(page)
            page.wait_for_url(f"**{start}", timeout=10000)
            assert path_of(page) == start, (start, page.url)
    results.run("8 logging out returns to the page logged in from (customer, employee, admin)",
                logging_out_returns_to_the_page, screenshot_of_failure)

    def entry_page():
        page = fresh_page()
        page.goto(f"{BASE}/login")
        expect(page.get_by_role("heading", name="الدخول إلى جهتك")).to_be_visible(timeout=15000)
        expect(page.get_by_role("link", name="سجّل جهتك")).to_be_visible()
        page.get_by_role("button", name="متابعة").click()
        organization_field = page.get_by_label("اسم الجهة", exact=True)
        expect(organization_field).to_have_attribute("aria-invalid", "true")
        expect(organization_field).to_be_focused()
        organization_field.fill(" North-Telecom ")
        page.get_by_role("button", name="متابعة").click()
        expect(page.get_by_role("heading", name="دخول العملاء")).to_be_visible(timeout=10000)
        assert path_of(page) == f"/login/{TENANT}", page.url
        page.goto(f"{BASE}/login/no-such-organization")
        expect(page.get_by_text("هذا العنوان لا يخص أي جهة مسجّلة في المنصة.").first).to_be_visible(timeout=10000)
        expect(page.get_by_label("البريد الإلكتروني", exact=True)).to_have_count(0)
    results.run("9 /login takes the organization's name to its page; an unknown one says so without a form", entry_page,
                screenshot_of_failure)

    def old_addresses():
        page = fresh_page()
        for old, new in ((f"/login?tenant={TENANT}", f"/login/{TENANT}"),
                         (f"/register?tenant={TENANT}", f"/login/{TENANT}/register"),
                         (f"/password-reset?tenant={TENANT}", f"/login/{TENANT}/password-reset"),
                         ("/login/North-Telecom/", f"/login/{TENANT}"),
                         ("/register", "/login")):
            page.goto(f"{BASE}{old}")
            page.wait_for_url(f"**{new}", timeout=10000)
            assert path_of(page) == new, (old, page.url)
        page.goto(f"{BASE}/login/{TENANT}/register")
        expect(page.get_by_role("heading", name="إنشاء حساب عميل")).to_be_visible(timeout=10000)
        expect(page.get_by_label("الجهة", exact=True)).to_have_count(0)
    results.run("10 old addresses still lead to the organization's pages", old_addresses, screenshot_of_failure)

    def language_and_theme():
        page = fresh_page()
        page.goto(f"{BASE}/login/{TENANT}")
        expect(page.get_by_role("heading", name="دخول العملاء")).to_be_visible(timeout=15000)
        page.get_by_role("button", name="التبديل إلى المظهر الداكن").click()
        assert page.evaluate("document.documentElement.dataset.theme") == "dark"
        page.get_by_role("button", name="English").click()
        expect(page.get_by_role("heading", name="Customer login")).to_be_visible(timeout=10000)
        assert page.evaluate("document.documentElement.dir") == "ltr"
        page.screenshot(path=str(SHOTS / "11-english-dark.png"))
        page.get_by_role("button", name="العربية").click()
        page.get_by_role("button", name="التبديل إلى المظهر الفاتح").click()
        assert page.evaluate("document.documentElement.dataset.theme") == "light"
    results.run("11 the language and theme buttons switch the page", language_and_theme, screenshot_of_failure)

    def invitation_link_opens_the_employee_tab():
        admin = access_token(*ADMIN)
        department = call("GET", "/api/v1/departments", token=admin)[1][0]["department_id"]
        role = call("GET", "/api/v1/roles", token=admin)[1][0]["role_id"]
        status, body = call("POST", "/api/v1/employees", {
            "display_name": "موظف فحص الروابط", "email": "link.check@north-telecom.test",
            "department_id": department, "role_id": role, "preferred_language": "ar",
        }, token=admin)
        assert status == 201, (status, body)
        page = fresh_page()
        link = None
        for _ in range(30):
            for path in sorted(MAIL_DIRECTORY.glob("*.eml"), key=lambda item: int(item.stem)):
                message = email.message_from_bytes(path.read_bytes())
                if "link.check@north-telecom.test" in (message["To"] or ""):
                    html = next(part.get_payload(decode=True).decode() for part in message.walk()
                                if part.get_content_type() == "text/html")
                    link = re.search(r'href="([^"]*password-reset/confirm[^"]*)"', html).group(1).replace("&amp;", "&")
            if link:
                break
            page.wait_for_timeout(1000)
        assert link and "portal=employees" in link, link
        page.goto(link)
        page.get_by_label("كلمة المرور الجديدة", exact=True).fill("Link-Check-2026")
        page.get_by_label("تأكيد كلمة المرور الجديدة", exact=True).fill("Link-Check-2026")
        page.locator("form button[type=submit]").click()
        page.get_by_role("link", name="دخول", exact=True).click()
        expect(page.get_by_role("heading", name="دخول الموظفين")).to_be_visible(timeout=10000)
        assert path_of(page) == f"/login/{TENANT}/employee", page.url
    results.run("12 the employee invitation link's «دخول» opens the employee tab", invitation_link_opens_the_employee_tab,
                screenshot_of_failure)

    browser.close()

results.finish()
