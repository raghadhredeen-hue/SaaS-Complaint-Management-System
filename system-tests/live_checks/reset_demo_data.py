"""Fresh demo data for the live checks: drops the demo databases, recreates the directory and seeds the demo tenants
(north-telecom, south-bank), as section 2 of the recording guide does. It also empties work/ (mail, screenshots,
tenant files of the checks).

It deletes data, so it lists every database it will drop and goes on only after you type RESET.
MongoDB is not touched (the checks keep the forms in memory). Usage: python reset_demo_data.py
"""

import os
import shutil
import subprocess
import sys

from sqlalchemy import text
from sqlalchemy.engine import make_url

from live_check_common import MAIL_DIRECTORY, PROJECT_ROOT, SHOT_DIRECTORY, TENANT_FILES_DIRECTORY, postgresql_engine
from live_check_common import make_admin_database_name

# Made by the checks themselves, so dropped even when the directory no longer lists them.
DATABASES_THE_CHECKS_CREATE = (
    "tenant_north_telecom", "tenant_south_bank", "tenant_amal_bank", "tenant_alnoor_telecom",
    "tenant_logo_check_bad", "tenant_logo_check_text", "tenant_logo_check_half", "tenant_logo_check_big",
    "tenant_logo_check_public",
)


def databases_to_drop(directory_database_name: str) -> list[str]:
    admin = postgresql_engine(make_admin_database_name())
    try:
        with admin.connect() as connection:
            existing = set(connection.execute(text("SELECT datname FROM pg_database")).scalars())
    finally:
        admin.dispose()
    names = set(DATABASES_THE_CHECKS_CREATE)
    if directory_database_name in existing:
        directory = postgresql_engine(directory_database_name)
        try:
            with directory.connect() as connection:
                if connection.execute(text("SELECT to_regclass('public.tenants')")).scalar() is not None:
                    names |= set(connection.execute(text("SELECT database_name FROM tenants")).scalars())
        finally:
            directory.dispose()
        names.add(directory_database_name)
    return sorted(name for name in names if name in existing)


def reset_demo_data(confirmation_input=input) -> bool:
    """True when the data was reset; False when the person did not confirm (nothing changed)."""
    directory_database_name = make_url(os.environ["DIRECTORY_DATABASE_URL"]).database
    dropped = databases_to_drop(directory_database_name)
    print("سيُحذف ما يلي ثم يُعاد زرع بيانات العرض (north-telecom و south-bank):", flush=True)
    for name in dropped:
        print("  - قاعدة البيانات", name, flush=True)
    print("  - محتوى المجلد", MAIL_DIRECTORY.parent, "(البريد ولقطات الشاشة وملفات الجهات الخاصة بالفحوص)", flush=True)
    print("أوقف خادم Core Service والواجهة إن كانا يعملان على المنفذين 8000 و5173.", flush=True)
    if confirmation_input("اكتب RESET للمتابعة، أو أي شيء آخر للإلغاء: ").strip() != "RESET":
        print("أُلغيت إعادة التهيئة، ولم يتغير شيء.", flush=True)
        return False

    admin = postgresql_engine(make_admin_database_name()).execution_options(isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            for name in dropped:
                connection.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
            connection.execute(text(f'CREATE DATABASE "{directory_database_name}"'))
    finally:
        admin.dispose()

    for folder in (MAIL_DIRECTORY, SHOT_DIRECTORY, TENANT_FILES_DIRECTORY):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True, exist_ok=True)

    environment = {**os.environ, "PYTHONPATH": str(PROJECT_ROOT), "TENANT_FILE_STORAGE_DIRECTORY": str(TENANT_FILES_DIRECTORY)}
    seeding = subprocess.run(
        [sys.executable, "-m", "core_service.demo_tenants_seeding_entrypoint"],
        cwd=PROJECT_ROOT, env=environment, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    output_lines = (seeding.stdout + seeding.stderr).strip().splitlines()
    print(output_lines[-1] if output_lines else "", flush=True)
    if seeding.returncode != 0:
        raise SystemExit("فشل زرع بيانات العرض:\n" + seeding.stderr[-2000:])
    print("أُعيدت تهيئة بيانات العرض.", flush=True)
    return True


if __name__ == "__main__":
    sys.exit(0 if reset_demo_data() else 1)
