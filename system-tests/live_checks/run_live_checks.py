"""Every live check on fresh demo data, from one command (run_live_checks.bat on Windows).

1. Checks what the run needs (environment, Node, Playwright, free ports).
2. Resets the demo data after you type RESET (reset_demo_data.py).
3. Starts the mail sink, the Core Service (AI in the same process), the email delivery and the web server.
4. Runs the checks in order: rehearsal, search, initial logo, employee activation, the organization's login pages,
   all pages, workspace flows; then the RabbitMQ check when MESSAGE_BROKER_URL is set and RabbitMQ answers.
5. Stops everything it started and prints a summary. Logs and screenshots stay in work/.

Usage: python run_live_checks.py        (from run_live_checks.bat, which loads local_env.bat first)

Sprint 5 (complaint handling): the checks of the Sprint 1 to 5 pages, with the analysis in the Core Service's process,
the staff's handling of a complaint up to closing, and the RabbitMQ check. The rating, the reports and the audit logs
return with Sprint 6.
"""

import importlib.util
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from live_check_common import (
    CORE_PORT,
    LIVE_CHECKS_DIRECTORY,
    LOG_DIRECTORY,
    PROJECT_ROOT,
    SMTP_SINK_PORT,
    TENANT_FILES_DIRECTORY,
    WEB_PORT,
    WORK_DIRECTORY,
)
from reset_demo_data import reset_demo_data

CHECKS = (
    ("rehearsal (scenes 0-16)", "check_rehearsal.py"),
    ("search", "check_search.py"),
    ("initial logo", "check_initial_logo.py"),
    ("employee activation (FR-06)", "check_employee_activation.py"),
    ("organization login pages", "check_tenant_login_pages.py"),
    ("all pages (Arabic, dark, English, phone)", "check_all_pages.py"),
    ("workspace flows (settings, a complaint from submission to closing)", "check_workspace_flows.py"),
)
REQUIRED_ENVIRONMENT = ("DIRECTORY_DATABASE_URL", "TENANT_DATABASE_URL_TEMPLATE", "POSTGRESQL_ADMIN_URL",
                        "ACCESS_TOKEN_SIGNING_KEY")
VITE = PROJECT_ROOT / "web_application" / "node_modules" / "vite" / "bin" / "vite.js"


def port_is_open(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket() as probe:
        probe.settimeout(0.5)
        return probe.connect_ex((host, port)) == 0


def problems_before_starting() -> list[str]:
    problems = [f"المتغير {name} غير مضبوط (شغّل الفحوص من run_live_checks.bat الذي يقرأ local_env.bat)"
                for name in REQUIRED_ENVIRONMENT if not os.environ.get(name)]
    if shutil.which("node") is None:
        problems.append("لم يُعثر على node (Node.js) في PATH")
    if not VITE.exists():
        problems.append(f"لم يُعثر على {VITE} (شغّل npm ci داخل web_application)")
    for module, how in (("playwright", "setup_live_checks.bat"), ("mongomock", "setup_live_checks.bat")):
        if importlib.util.find_spec(module) is None:
            problems.append(f"الحزمة {module} غير مثبّتة في Python هذا ({sys.executable}); شغّل {how}")
    for port, owner in ((CORE_PORT, "Core Service"), (WEB_PORT, "الواجهة"), (SMTP_SINK_PORT, "صندوق البريد التجريبي")):
        if port_is_open(port):
            problems.append(f"المنفذ {port} مشغول ({owner}): أوقف ما يعمل عليه ثم أعد التشغيل")
    return problems


class Services:
    """The processes this run starts, stopped by it at the end (and only those)."""

    def __init__(self) -> None:
        LOG_DIRECTORY.mkdir(parents=True, exist_ok=True)
        TENANT_FILES_DIRECTORY.mkdir(parents=True, exist_ok=True)
        self.environment = {
            **os.environ,
            "PYTHONPATH": os.pathsep.join(
                [str(PROJECT_ROOT), str(LIVE_CHECKS_DIRECTORY), *filter(None, [os.environ.get("PYTHONPATH")])]
            ),
            "PYTHONIOENCODING": "utf-8",
            "SMTP_HOST": "127.0.0.1",
            "SMTP_PORT": str(SMTP_SINK_PORT),
            "TENANT_FILE_STORAGE_DIRECTORY": str(TENANT_FILES_DIRECTORY),
            "CUSTOMER_PORTAL_URL_TEMPLATE": "http://localhost:5173",
        }
        self.running: dict[str, tuple[subprocess.Popen, object]] = {}

    def start(self, name: str, command: list[str], cwd: Path) -> None:
        log = open(LOG_DIRECTORY / f"{name}.log", "w", encoding="utf-8")  # noqa: SIM115 - closed in stop()
        process = subprocess.Popen(command, cwd=cwd, env=self.environment, stdout=log, stderr=subprocess.STDOUT)
        self.running[name] = (process, log)
        print(f"  بدأ {name} (PID {process.pid})", flush=True)

    def stop(self, name: str) -> None:
        process, log = self.running.pop(name)
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)
        log.close()
        print(f"  أُوقف {name}", flush=True)

    def stop_all(self) -> None:
        for name in list(self.running)[::-1]:
            self.stop(name)

    def exited_early(self) -> list[str]:
        return [name for name, (process, _log) in self.running.items() if process.poll() is not None]


def wait_until(condition, seconds: int, what: str) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.5)
    raise SystemExit(f"لم يجهز {what} خلال {seconds} ثانية؛ راجع السجلات في {LOG_DIRECTORY}")


def core_service_answers() -> bool:
    try:
        urllib.request.urlopen(f"http://localhost:{WEB_PORT}/api/v1/public/tenant-branding", timeout=2)
        return True
    except urllib.error.HTTPError:
        return True  # it answered, even if with an error status
    except OSError:
        return False


def start_core_service(services: Services, mode: str) -> None:
    services.start("core_service", [sys.executable, str(LIVE_CHECKS_DIRECTORY / "launch_core_service.py"), mode],
                   PROJECT_ROOT)
    wait_until(lambda: port_is_open(CORE_PORT), 90, "Core Service")


def run_check(services: Services, title: str, script: str) -> tuple[str, str, str]:
    print(f"\n=== {title} ===", flush=True)
    log_path = LOG_DIRECTORY / f"{Path(script).stem}.log"
    with open(log_path, "w", encoding="utf-8") as log:
        process = subprocess.Popen([sys.executable, str(LIVE_CHECKS_DIRECTORY / script)], cwd=LIVE_CHECKS_DIRECTORY,
                                   env=services.environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding="utf-8", errors="replace")
        result_line = ""
        for line in process.stdout:
            print(line, end="", flush=True)
            log.write(line)
            if line.startswith("RESULT"):
                result_line = line.strip()
        process.wait()
    return title, "PASS" if process.returncode == 0 else "FAIL", result_line or f"no RESULT line (exit {process.returncode})"


def broker_is_available() -> tuple[bool, str]:
    url = os.environ.get("MESSAGE_BROKER_URL")
    if not url:
        return False, "MESSAGE_BROKER_URL غير مضبوط"
    from urllib.parse import urlparse

    parsed = urlparse(url)
    if not port_is_open(parsed.port or 5672, parsed.hostname or "localhost"):
        return False, f"RabbitMQ لا يجيب على {parsed.hostname}:{parsed.port or 5672}"
    return True, ""


def main() -> int:
    print("الفحوص الحية — Complaint System\n", flush=True)
    problems = problems_before_starting()
    if problems:
        print("لا يمكن البدء:", *[f"  - {problem}" for problem in problems], sep="\n")
        return 2
    WORK_DIRECTORY.mkdir(parents=True, exist_ok=True)
    if not reset_demo_data():
        return 1

    services = Services()
    summary: list[tuple[str, str, str]] = []
    try:
        print("\nتشغيل الخدمات:", flush=True)
        services.start("smtp_sink", [sys.executable, str(LIVE_CHECKS_DIRECTORY / "smtp_sink.py")], LIVE_CHECKS_DIRECTORY)
        start_core_service(services, "in-process")
        services.start("email_delivery", [sys.executable, "-m", "core_service.email_notification_delivery_entrypoint",
                                          "--repeat-every-seconds", "2"], PROJECT_ROOT)
        services.start("web_application", [shutil.which("node"), str(VITE), "--port", str(WEB_PORT), "--strictPort"],
                       PROJECT_ROOT / "web_application")
        wait_until(lambda: port_is_open(SMTP_SINK_PORT), 30, "صندوق البريد التجريبي")
        wait_until(lambda: port_is_open(WEB_PORT), 90, "الواجهة")
        wait_until(core_service_answers, 60, "Core Service عبر الواجهة")

        for title, script in CHECKS:
            if services.exited_early():
                raise SystemExit(f"توقفت خدمة قبل الأوان: {services.exited_early()}؛ راجع {LOG_DIRECTORY}")
            summary.append(run_check(services, title, script))

        available, reason = broker_is_available()
        if available:
            print("\nتشغيل وضع RabbitMQ:", flush=True)
            services.stop("core_service")
            start_core_service(services, "broker")
            services.start("ai_microservice", [sys.executable, "-m", "ai_microservice.microservice_entrypoint"],
                           PROJECT_ROOT)
            services.start("ai_result_consumer",
                           [sys.executable, "-m", "core_service.ai_analysis_result_consumer_entrypoint"], PROJECT_ROOT)
            time.sleep(5)  # the two consumers connect to RabbitMQ
            summary.append(run_check(services, "message broker (RabbitMQ)", "check_message_broker.py"))
        else:
            summary.append(("message broker (RabbitMQ)", "SKIP", reason))
    finally:
        print("\nإيقاف الخدمات:", flush=True)
        services.stop_all()

    print("\nالخلاصة:")
    for title, status, line in summary:
        print(f"  {status}  {title}: {line}")
    print(f"السجلات: {LOG_DIRECTORY}\nلقطات الشاشة: {WORK_DIRECTORY / 'screenshots'}")
    return 0 if summary and all(status != "FAIL" for _title, status, _line in summary) else 1


if __name__ == "__main__":
    sys.exit(main())
