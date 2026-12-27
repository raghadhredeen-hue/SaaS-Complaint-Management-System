"""The search boxes (normalizeSearchText) on the employees, departments and organizations pages, and the English
interface. Runs on the data check_rehearsal.py left. Usage: python check_search.py

Sprint 2 (platform administration and tenant setup): the tenant admin lands on my profile until the complaints page
returns (Sprint 5)."""

import os
import sys

from playwright.sync_api import expect, sync_playwright

from live_check_common import BASE, SHOT_DIRECTORY

SHOT_DIR = str(SHOT_DIRECTORY / "search")
os.makedirs(SHOT_DIR, exist_ok=True)
results = []


def check(name, page, action):
    try:
        action()
        results.append((name, True, ""))
        print("PASS", name, flush=True)
    except Exception as error:  # noqa: BLE001
        results.append((name, False, str(error).splitlines()[0][:300]))
        print("FAIL", name, "->", str(error).splitlines()[0][:300], flush=True)
        page.screenshot(path=os.path.join(SHOT_DIR, f"FAIL-search-{len(results):02d}.png"), full_page=True)


def search(page, label, text):
    box = page.get_by_label(label, exact=True)
    box.fill(text)
    page.wait_for_timeout(300)


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ar").new_page()

    page.goto(BASE + "/login/north-telecom/admin")
    page.get_by_label("البريد الإلكتروني", exact=True).fill("admin@north-telecom.test")
    page.get_by_label("كلمة المرور", exact=True).fill("demo-password-1")
    page.get_by_role("button", name="دخول", exact=True).click()
    expect(page.get_by_role("heading", name="ملفي").first).to_be_visible(timeout=15000)

    def employees():
        page.get_by_role("link", name="الموظفون").first.click()
        search(page, "ابحث في اسم الموظف أو البريد الإلكتروني", "ليلي")  # ي instead of ى
        expect(page.get_by_role("row").filter(has_text="ليلى حسن")).to_be_visible()
        assert page.get_by_role("row").filter(has_text="Billing Employee").count() == 0, "a non-matching row stayed"
        search(page, "ابحث في اسم الموظف أو البريد الإلكتروني", "LAILA.HASSAN")  # upper case email
        expect(page.get_by_role("row").filter(has_text="ليلى حسن")).to_be_visible()
        search(page, "ابحث في اسم الموظف أو البريد الإلكتروني", "لا أحد بهذا الاسم")
        expect(page.get_by_text("لا توجد نتائج تطابق البحث.")).to_be_visible()
        page.screenshot(path=os.path.join(SHOT_DIR, "26-employees-search-empty.png"), full_page=True)
    check("Employees search ignores ى/ي and case; empty result message", page, employees)

    def departments():
        page.get_by_role("link", name="الأقسام", exact=True).first.click()
        search(page, "ابحث في اسم القسم أو وصفه", "الفوتره")  # ه instead of ة
        expect(page.get_by_role("row").filter(has_text="الفوترة")).to_be_visible()
        assert page.get_by_role("row").filter(has_text="الدعم الفني").count() == 0, "a non-matching row stayed"
        page.screenshot(path=os.path.join(SHOT_DIR, "27-departments-search.png"), full_page=True)
    check("Departments search ignores ة/ه", page, departments)

    def english():
        page.locator("button[aria-label^='قائمة الحساب']").first.click()
        page.get_by_role("menuitem", name="English").or_(page.get_by_text("English", exact=True)).first.click()
        expect(page.get_by_role("heading", name="Departments").first).to_be_visible(timeout=10000)
        page.screenshot(path=os.path.join(SHOT_DIR, "28-departments-english.png"), full_page=True)
        page.locator("button[aria-label^='Account menu']").first.click()
        page.get_by_role("menuitem", name="العربية").or_(page.get_by_text("العربية", exact=True)).first.click()
        expect(page.get_by_role("heading", name="الأقسام").first).to_be_visible(timeout=10000)
    check("English interface, then back to Arabic", page, english)

    platform = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ar").new_page()
    platform.goto(BASE + "/platform/login")
    platform.get_by_label("البريد الإلكتروني", exact=True).fill("platform.admin@complaints.test")
    platform.get_by_label("كلمة المرور", exact=True).fill("Platform-Demo-2026")
    platform.get_by_role("button", name="دخول", exact=True).click()
    expect(platform.get_by_role("heading", name="لوحة المنصة")).to_be_visible(timeout=15000)

    def tenants():
        platform.get_by_role("link", name="الجهات").first.click()
        search(platform, "ابحث في اسم الجهة أو عنوانها", "مصرف الامل")  # ا instead of أ
        expect(platform.get_by_role("row").filter(has_text="مصرف الأمل")).to_be_visible()
        assert platform.get_by_role("row").filter(has_text="North Telecom").count() == 0, "a non-matching row stayed"
        search(platform, "ابحث في اسم الجهة أو عنوانها", "ALNOOR")
        expect(platform.get_by_role("row").filter(has_text="شركة النور للاتصالات")).to_be_visible()
        platform.screenshot(path=os.path.join(SHOT_DIR, "29-tenants-search.png"), full_page=True)
    check("Organizations search ignores hamza and case (name and address)", platform, tenants)
    browser.close()

passed = sum(ok for _, ok, _ in results)
print(f"RESULT {passed}/{len(results)} passed")
sys.exit(0 if passed == len(results) else 1)
