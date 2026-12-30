"""Live check: every page of the interface opens for its role in Arabic (light and dark), in English, and on a phone.

For each role (public visitor, platform admin, tenant admin, employee, customer) it opens every page the role's
navigation offers, and the complaint panel. A page fails when the browser reports an error, a request gets a 5xx,
a text key shows instead of its text, the page is wider than a 375px phone, or (dark) a large surface stays white.
Runs on the data the other checks leave (run_live_checks.py runs it after them).

Sprint 5 (complaint handling): the pages of Sprints 1 to 5, and the complaint panel of every role. The reports and the
audit log pages return with Sprint 6.
"""

import json
import re
import sys

from playwright.sync_api import sync_playwright

from live_check_common import BASE, PROJECT_ROOT, SHOT_DIRECTORY, CheckResults, access_token, call, submit_complaint_by_api

TENANT = "north-telecom"
ACCOUNTS = {
    "tenant admin": ("admin@north-telecom.test", "demo-password-1", "tenant_admin"),
    "employee": ("billing.employee@north-telecom.test", "demo-password-1", "employees"),
    "customer": ("customer@north-telecom.test", "demo-password-1", "customers"),
}
PLATFORM_ACCOUNT = ("platform.admin@complaints.test", "Platform-Demo-2026")
PUBLIC_PAGES = ["/login", f"/login/{TENANT}", f"/login/{TENANT}/employee", f"/login/{TENANT}/admin",
                f"/login/{TENANT}/register", f"/login/{TENANT}/password-reset", "/register-organization",
                "/platform/login", "/platform/setup", f"/password-reset/confirm?tenant={TENANT}&token=not-a-token"]
MODES = {  # name: (language, theme, width)
    "Arabic light": ("ar", "light", 1366),
    "Arabic dark": ("ar", "dark", 1366),
    "English": ("en", "light", 1366),
    "phone": ("ar", "light", 375),
}
TEXT_NAMESPACES = sorted(json.loads((PROJECT_ROOT / "web_application/src/localization/ui-text/ar.json")
                                    .read_text(encoding="utf-8")))
RAW_KEY = re.compile(r"\b(?:" + "|".join(map(re.escape, TEXT_NAMESPACES)) + r")\.[A-Za-z_][A-Za-z0-9_.]*")

PAGE_PROBLEMS_SCRIPT = """
({dark, phone}) => {
  const problems = [];
  const root = document.getElementById('root');
  if (!root || root.innerText.trim().length === 0) problems.push('the page is empty');
  if (phone && document.documentElement.scrollWidth > window.innerWidth + 1) {
    let widest = null;
    for (const element of document.querySelectorAll('body *')) {
      const box = element.getBoundingClientRect();
      if (box.right > window.innerWidth + 1 || box.left < -1) {
        if (!widest || box.width > widest.width) widest = {width: box.width, element};
      }
    }
    const name = widest ? (widest.element.tagName.toLowerCase() + (widest.element.className ? '.' + String(widest.element.className).split(' ')[0] : '')) : '?';
    problems.push(`wider than the phone: ${document.documentElement.scrollWidth}px > ${window.innerWidth}px (${name})`);
  }
  if (dark) {
    for (const element of document.querySelectorAll('body *')) {
      if (['IMG', 'SVG', 'CANVAS', 'VIDEO', 'PATH'].includes(element.tagName.toUpperCase())) continue;
      const style = getComputedStyle(element);
      if (style.visibility === 'hidden' || style.display === 'none') continue;
      const box = element.getBoundingClientRect();
      if (box.width * box.height < 20000) continue;
      if (String(element.className).includes('previewLight')) continue;  // the branding page's light-theme preview
      if (style.backgroundColor === 'rgb(255, 255, 255)') {
        problems.push(`white surface in dark mode: ${element.tagName.toLowerCase()}.${String(element.className).split(' ')[0]}`);
        break;
      }
    }
  }
  return {problems, text: document.body.innerText, dir: document.documentElement.dir, lang: document.documentElement.lang};
}
"""


class PageWatcher:
    """Collects what the browser reports while one page is open."""

    def __init__(self, page) -> None:
        self.errors: list[str] = []
        page.on("pageerror", lambda error: self.errors.append(f"script error: {error}"))
        page.on("console", self._console)
        page.on("response", self._response)

    def _console(self, message) -> None:
        if message.type == "error" and "Failed to load resource" not in message.text:
            self.errors.append(f"console: {message.text[:200]}")

    def _response(self, response) -> None:
        if response.status >= 500:
            self.errors.append(f"{response.status} from {response.url.replace(BASE, '')}")

    def take(self) -> list[str]:
        errors, self.errors = self.errors, []
        return errors


def problems_on(page, watcher: PageWatcher, mode: str) -> list[str]:
    language, theme, width = MODES[mode]
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(300)
    found = page.evaluate(PAGE_PROBLEMS_SCRIPT, {"dark": theme == "dark", "phone": width < 600})
    problems = found["problems"] + watcher.take()
    keys = sorted(set(RAW_KEY.findall(found["text"])))
    if keys:
        problems.append("text keys shown instead of text: " + ", ".join(keys[:5]))
    expected_dir = "rtl" if language == "ar" else "ltr"
    if found["dir"] != expected_dir:
        problems.append(f"page direction {found['dir'] or 'unset'} instead of {expected_dir}")
    return problems


def navigation_addresses(page, prefix: str) -> list[str]:
    page.wait_for_selector("nav a[href]", timeout=15000)
    hrefs = page.eval_on_selector_all("nav a[href]", "links => links.map(link => link.getAttribute('href'))")
    seen = []
    for href in hrefs:
        address = href.split("?")[0]
        if address.startswith(prefix) and address not in seen:
            seen.append(address)
    return seen


def log_in(page, email: str, password: str, address: str, landing: str) -> None:
    """Any language: by the fields' types, not their labels."""
    page.goto(BASE + address)
    page.locator("input[type='email']").fill(email)
    page.locator("input[type='password']").fill(password)
    page.locator("button[type='submit']").click()
    page.wait_for_url(re.compile(re.escape(landing)), timeout=15000)
    page.wait_for_load_state("networkidle")


def switch_language_in_account_menu(page, to_language: str) -> None:
    """After login the interface takes the account's own language (FR-28); the account menu switches it."""
    if page.evaluate("document.documentElement.lang") == to_language:
        return
    page.get_by_role("button", name=re.compile(r"^(قائمة الحساب|Account menu)")).click()
    page.get_by_role("menuitem", name="English" if to_language == "en" else "العربية").click()
    page.wait_for_function(f"document.documentElement.lang === '{to_language}'", timeout=10000)
    page.wait_for_load_state("networkidle")


def complaint_for_the_employee() -> None:
    """The billing employee sees only the complaints assigned to him: give him one, so his panel can open."""
    admin = access_token("admin@north-telecom.test", "demo-password-1")
    customer = access_token("customer@north-telecom.test", "demo-password-1")
    employees = call("GET", "/api/v1/employees", token=admin)[1]
    billing = next(item["account_id"] for item in employees if item["email"] == ACCOUNTS["employee"][0])
    body = submit_complaint_by_api(customer, "فحص كل الصفحات", "شكوى لفتح لوحة الموظف في فحص كل الصفحات.")
    status, body = call("PUT", f"/api/v1/complaints/{body['complaint_id']}/assignment",
                        {"assigned_employee_account_id": billing}, token=admin)
    assert status == 204, (status, body)


def main() -> None:
    results = CheckResults("all pages")
    SHOT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    results.run("a complaint is assigned to the billing employee (data for his panel)", complaint_for_the_employee)
    addresses_of: dict[str, list[str]] = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()

        def context_for(mode: str):
            language, theme, width = MODES[mode]
            context = browser.new_context(viewport={"width": width, "height": 900 if width > 600 else 812})
            context.add_init_script(
                f"try {{ localStorage.setItem('complaint-management.theme', '{theme}');"
                f" localStorage.setItem('complaint-management.interface-language', '{language}'); }} catch (e) {{}}")
            return context

        def visit_all(page, watcher, mode: str, addresses: list[str], label: str) -> None:
            failures = []
            for address in addresses:
                page.goto(BASE + address)
                problems = problems_on(page, watcher, mode)
                if problems:
                    failures.append(f"{address}: " + " | ".join(problems))
                    page.screenshot(path=str(SHOT_DIRECTORY / f"all-pages-{label}-{mode}-{len(failures)}.png".replace(" ", "_")))
            print(f"  {label} / {mode}: {len(addresses)} pages: " + ", ".join(addresses), flush=True)
            for failure in failures:
                print("    ✗ " + failure, flush=True)
            if failures:
                raise AssertionError(f"{len(failures)} of {len(addresses)} pages: " + " || ".join(failures))

        def phone_menu_lists(page, count: int) -> None:
            page.get_by_role("button", name=re.compile(r"^(فتح القائمة|Open menu)$")).click()
            page.wait_for_timeout(400)  # the drawer (a nav shown as a dialog) slides in
            listed = page.locator("nav a[href]:visible").count()
            if listed < count:
                raise AssertionError(f"the phone menu lists {listed} links, the full menu {count}")
            page.keyboard.press("Escape")

        def open_first_complaint(page, watcher, mode: str, list_address: str, label: str) -> None:
            page.goto(BASE + list_address)
            page.wait_for_load_state("networkidle")
            opener = page.locator("[aria-controls^='complaint-panel-'][aria-expanded='false']").first
            opener.wait_for(timeout=15000)
            panel_id = opener.get_attribute("aria-controls")
            opener.click()
            page.locator(f"[id='{panel_id}']").wait_for(timeout=10000)
            problems = problems_on(page, watcher, mode)
            print(f"  {label} / {mode}: complaint panel {panel_id}", flush=True)
            if problems:
                page.screenshot(path=str(SHOT_DIRECTORY / f"all-pages-{label}-{mode}-panel.png".replace(" ", "_")))
                raise AssertionError("complaint panel: " + " | ".join(problems))

        for mode in MODES:
            language, _theme, width = MODES[mode]

            def public_pages(mode=mode):
                context = context_for(mode)
                page = context.new_page()
                watcher = PageWatcher(page)
                try:
                    visit_all(page, watcher, mode, PUBLIC_PAGES, "public")
                finally:
                    context.close()
            results.run(f"public pages — {mode}", public_pages)

            def platform_pages(mode=mode, width=width):
                context = context_for(mode)
                page = context.new_page()
                watcher = PageWatcher(page)
                try:
                    log_in(page, *PLATFORM_ACCOUNT, "/platform/login", "/platform/dashboard")
                    watcher.take()
                    if "platform admin" not in addresses_of:
                        addresses_of["platform admin"] = navigation_addresses(page, "/platform")
                    visit_all(page, watcher, mode, addresses_of["platform admin"], "platform admin")
                    if width < 600:
                        phone_menu_lists(page, len(addresses_of["platform admin"]))
                finally:
                    context.close()
            results.run(f"platform admin pages — {mode}", platform_pages)

            for role, (email, password, portal) in ACCOUNTS.items():
                def role_pages(mode=mode, role=role, email=email, password=password, portal=portal,
                               language=language, width=width):
                    context = context_for(mode)
                    page = context.new_page()
                    watcher = PageWatcher(page)
                    suffix = {"customers": "", "employees": "/employee", "tenant_admin": "/admin"}[portal]
                    prefix = "/my-" if role == "customer" else "/workspace"
                    switched = False
                    try:
                        log_in(page, email, password, f"/login/{TENANT}{suffix}", prefix)
                        if language == "en":
                            switch_language_in_account_menu(page, "en")
                            switched = True
                        watcher.take()
                        if role not in addresses_of:
                            listed = navigation_addresses(page, prefix)
                            extra = ("/my-complaints/new", "/my-profile") if role == "customer" else ("/workspace/profile",)
                            addresses_of[role] = listed + [a for a in extra if a not in listed]
                        visit_all(page, watcher, mode, addresses_of[role], role)
                        if width < 600:
                            phone_menu_lists(page, len([a for a in addresses_of[role] if a not in ("/my-complaints/new", "/my-profile", "/workspace/profile")]))
                        open_first_complaint(page, watcher, mode,
                                             "/my-complaints" if role == "customer" else "/workspace/complaints", role)
                    finally:
                        if switched:
                            try:
                                switch_language_in_account_menu(page, "ar")  # the account keeps Arabic, as before
                            except Exception as error:  # noqa: BLE001
                                print(f"    ! could not switch {role} back to Arabic: {error}", flush=True)
                        context.close()
                results.run(f"{role} pages and complaint panel — {mode}", role_pages)

        browser.close()
    results.finish()


if __name__ == "__main__":
    sys.exit(main())
