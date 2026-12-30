"""Deactivating and reactivating an employee (FR-06), on «ليلى حسن», whom check_rehearsal.py created in north-telecom
(laila.hassan@north-telecom.test / Laila-Demo-2026). Changes the plan's limit for one check and puts it back.
Usage: python check_employee_activation.py

Sprint 5 (complaint handling): deactivation is refused while a complaint that is not closed is hers, the assignment
picker leaves her out, her closed complaint still names her, and reopening it leaves it unassigned. The audit entries
(FR-23) and the assignment emails (FR-22) return with Sprint 6, so she gets no email at all here; until the list's
search returns with it too, a complaint is found by its title in the list's rows.
"""

import email
import email.header

from playwright.sync_api import expect, sync_playwright

from live_check_common import (
    BASE,
    MAIL_DIRECTORY,
    SHOT_DIRECTORY,
    CheckResults,
    access_token,
    call,
    platform_access_token,
    ui_login,
)

LAILA, LAILA_EMAIL, LAILA_PASSWORD = "ليلى حسن", "laila.hassan@north-telecom.test", "Laila-Demo-2026"
PLAN_FULL_TEXT = "بلغت جهتك حد خطتها من الموظفين النشطين"
SHOTS = SHOT_DIRECTORY / "employee-activation"
SHOTS.mkdir(parents=True, exist_ok=True)

results = CheckResults("employee activation")
admin = access_token("admin@north-telecom.test", "demo-password-1")
customer = access_token("customer@north-telecom.test", "demo-password-1")
employees = {item["display_name"]: item["account_id"] for item in call("GET", "/api/v1/employees", token=admin)[1]}
laila_id, support_id = employees[LAILA], employees["Support Employee"]
state: dict[str, str] = {}


def mail_numbers() -> list[int]:
    return sorted(int(path.stem) for path in MAIL_DIRECTORY.glob("*.eml") if path.stem.isdigit())


first_mail_number = max(mail_numbers(), default=0) + 1


def new_complaint(title: str) -> str:
    status, body = call("POST", "/api/v1/complaints", {
        "complaint_title": title, "complaint_description": "فحص تعطيل الموظف.", "form_answers": {},
    }, token=customer)
    assert status == 201, (status, body)
    return body["complaint_id"]


def assign(complaint_id: str, employee_id: str) -> None:
    status, body = call("PUT", f"/api/v1/complaints/{complaint_id}/assignment",
                        {"assigned_employee_account_id": employee_id}, token=admin)
    assert status == 204, (status, body)


def record_status(complaint_id: str, new_status: str, reason: str) -> None:
    status, body = call("POST", f"/api/v1/complaints/{complaint_id}/status-transitions",
                        {"new_status": new_status, "transition_reason": reason}, token=admin)
    assert status == 201, (status, body)


def employee_is_active(name: str) -> bool:
    listed = call("GET", "/api/v1/employees?include_inactive=true", token=admin)[1]
    return next(item["is_active"] for item in listed if item["display_name"] == name)


def open_complaint_panel(page, title: str) -> None:
    page.goto(BASE + "/workspace/complaints")
    expect(page.get_by_role("heading", name="الشكاوى").first).to_be_visible(timeout=15000)
    page.get_by_role("row").filter(has_text=title).first.get_by_role("button", name="عرض المسار الزمني للشكوى").click()
    page.wait_for_timeout(1000)  # the panel opens


def picker_options(page) -> list[str]:
    page.get_by_role("button", name="إسناد إلى موظف").first.click()
    picker = page.get_by_role("dialog").get_by_label("الموظف المكلّف")
    expect(picker).to_be_visible(timeout=10000)
    options = picker.locator("option").all_inner_texts()
    page.get_by_role("dialog").get_by_role("button", name="إلغاء").click()
    return options


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    laila_tab = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ar").new_page()
    admin_tab = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ar").new_page()

    def screenshot_of_failure(number: int) -> None:
        admin_tab.screenshot(path=str(SHOTS / f"FAIL-{number:02d}-admin.png"), full_page=True)
        laila_tab.screenshot(path=str(SHOTS / f"FAIL-{number:02d}-laila.png"), full_page=True)

    def refused_with_the_count():
        state["open"] = new_complaint("شكوى مفتوحة لليلى")
        assign(state["open"], laila_id)
        state["closed"] = new_complaint("شكوى ستُغلق ثم يُعاد فتحها")
        assign(state["closed"], laila_id)
        record_status(state["closed"], "closed", "مكررة")
        ui_login(laila_tab, LAILA_EMAIL, LAILA_PASSWORD, portal="employees")
        expect(laila_tab.get_by_text(LAILA).first).to_be_visible(timeout=15000)
        status, body = call("POST", f"/api/v1/employees/{laila_id}/deactivation", token=admin)
        assert status == 409, (status, body)
        assert body["error_code"] == "employee_has_unclosed_assigned_complaints", body
        assert body["details"]["unclosed_assigned_complaint_count"] == 1, body
    results.run("1 refused while one complaint that is not closed is hers (count 1); the closed one does not count",
                refused_with_the_count, screenshot_of_failure)

    def reassigned_then_deactivated():
        assign(state["open"], support_id)
        status, body = call("POST", f"/api/v1/employees/{laila_id}/deactivation", token=admin)
        assert status == 200 and body["is_active"] is False, (status, body)
    results.run("2 reassigned, then deactivated", reassigned_then_deactivated, screenshot_of_failure)

    def open_tab_goes_to_login():
        laila_tab.reload()
        expect(laila_tab.get_by_role("heading", name="دخول الموظفين")).to_be_visible(timeout=15000)  # her own login page
    results.run("3 her open tab goes to her login page at the next request", open_tab_goes_to_login, screenshot_of_failure)

    def login_refused():
        ui_login(laila_tab, LAILA_EMAIL, LAILA_PASSWORD, portal="employees")
        expect(laila_tab.get_by_text("البريد الإلكتروني أو كلمة المرور غير صحيحة.").first).to_be_visible(timeout=10000)
    results.run("4 her login is refused with the usual message", login_refused, screenshot_of_failure)

    def picker_hides_her():
        listed = [item["display_name"] for item in call("GET", "/api/v1/employees", token=admin)[1]]
        assert LAILA not in listed, listed
        ui_login(admin_tab, "admin@north-telecom.test", "demo-password-1", portal="tenant_admin")
        expect(admin_tab.get_by_role("heading", name="الشكاوى").first).to_be_visible(timeout=15000)
        open_complaint_panel(admin_tab, "شكوى مفتوحة لليلى")
        options = picker_options(admin_tab)
        assert "Support Employee" in options and LAILA not in options, options
    results.run("5 the assignment picker does not list her", picker_hides_her, screenshot_of_failure)

    def closed_complaint_still_names_her():
        open_complaint_panel(admin_tab, "شكوى ستُغلق ثم يُعاد فتحها")
        fact = admin_tab.get_by_text("الموظف المكلّف").first.locator("..")
        expect(fact).to_contain_text(LAILA, timeout=10000)
    results.run("6 her closed complaint still names her in the complaint panel", closed_complaint_still_names_her,
                screenshot_of_failure)

    def employees_page_shows_her_inactive():
        admin_tab.goto(BASE + "/workspace/settings/employees")
        row = admin_tab.get_by_role("row").filter(has_text=LAILA)
        expect(row.get_by_text("معطّل")).to_be_visible(timeout=10000)
        expect(row.get_by_role("button", name="إعادة التفعيل")).to_be_visible()
        expect(row.get_by_role("button", name="تعديل الموظف")).to_have_count(0)
    results.run("7 the employees page lists her as deactivated, without the edit button", employees_page_shows_her_inactive,
                screenshot_of_failure)

    def reopening_unassigns():
        record_status(state["closed"], "in_progress", "لم تُحل")
        status, body = call("GET", f"/api/v1/complaints/{state['closed']}", token=admin)
        assert status == 200 and body["assigned_employee_account_id"] is None, (status, body)
    results.run("8 reopening her closed complaint leaves it unassigned", reopening_unassigns,
                screenshot_of_failure)

    def plan_full_refuses_reactivation():
        platform = platform_access_token()
        tenants = call("GET", "/api/v1/platform/tenants", token=platform, tenant=None)[1]
        plans = call("GET", "/api/v1/platform/subscription-plans", token=platform, tenant=None)[1]
        plan_id = next(item for item in tenants if item["tenant_slug"] == "north-telecom")["subscription_plan_id"]
        if plan_id is None:  # an organization without a plan of its own follows the default plan
            plan_id = next(item for item in plans if item["is_default"])["subscription_plan_id"]
        original = next(item for item in plans if item["subscription_plan_id"] == plan_id)["max_active_employee_accounts"]
        active = len(call("GET", "/api/v1/employees", token=admin)[1])
        status, body = call("PATCH", f"/api/v1/platform/subscription-plans/{plan_id}",
                            {"max_active_employee_accounts": active}, token=platform, tenant=None)
        assert status == 200, (status, body)
        try:
            status, body = call("POST", f"/api/v1/employees/{laila_id}/reactivation", token=admin)
            assert status == 409 and body["error_code"] == "active_employee_account_limit_reached", (status, body)
            assert employee_is_active(LAILA) is False
            # On the page: the refusal shows, and it goes away once the admin does something else.
            admin_tab.goto(BASE + "/workspace/settings/employees")
            notice = admin_tab.get_by_role("alert").filter(has_text=PLAN_FULL_TEXT)
            reactivate = admin_tab.get_by_role("row").filter(has_text=LAILA).get_by_role("button", name="إعادة التفعيل")
            reactivate.click()
            expect(notice).to_be_visible(timeout=10000)
            admin_tab.get_by_label("ابحث في اسم الموظف أو البريد الإلكتروني").fill("ليلى")
            expect(notice).to_have_count(0, timeout=5000)
            admin_tab.get_by_label("ابحث في اسم الموظف أو البريد الإلكتروني").fill("")
            reactivate.click()
            expect(notice).to_be_visible(timeout=10000)
            admin_tab.get_by_role("button", name="إضافة موظف").click()
            expect(notice).to_have_count(0, timeout=5000)
            admin_tab.get_by_role("dialog").get_by_role("button", name="إلغاء").click()
            assert employee_is_active(LAILA) is False
        finally:
            status, body = call("PATCH", f"/api/v1/platform/subscription-plans/{plan_id}",
                                {"max_active_employee_accounts": original}, token=platform, tenant=None)
            assert status == 200, (status, body)
    results.run("9 with the plan full, reactivation is refused, nothing changes, and the page's notice goes away at the "
                "next action (limit put back)", plan_full_refuses_reactivation, screenshot_of_failure)

    def reactivated_and_logs_in():
        admin_tab.goto(BASE + "/workspace/settings/employees")
        admin_tab.get_by_role("row").filter(has_text=LAILA).get_by_role("button", name="إعادة التفعيل").click()
        expect(admin_tab.get_by_text(f"أُعيد تفعيل حساب {LAILA}.").first).to_be_visible(timeout=10000)
        ui_login(laila_tab, LAILA_EMAIL, LAILA_PASSWORD, portal="employees")
        expect(laila_tab.get_by_role("heading", name="الشكاوى").first).to_be_visible(timeout=15000)
    results.run("10 reactivated from the page; she logs in with her old password", reactivated_and_logs_in,
                screenshot_of_failure)

    def no_email_for_either_action():
        to_laila = []
        for number in mail_numbers():
            if number < first_mail_number:
                continue
            message = email.message_from_bytes((MAIL_DIRECTORY / f"{number}.eml").read_bytes())
            if LAILA_EMAIL in (message["To"] or ""):
                to_laila.append(str(email.header.make_header(email.header.decode_header(message["Subject"] or ""))))
        assert to_laila == [], to_laila
    results.run("11 she got no email: none for the deactivation or the reactivation (the assignment emails: Sprint 6)",
                no_email_for_either_action)

    browser.close()

results.finish()
