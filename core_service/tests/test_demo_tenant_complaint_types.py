"""D17: the demo complaint types of south-bank come from its training file, each at the level most of its rows
carry (a tie goes to the higher level), in the department the rows name; north-telecom has none."""

import csv
from collections import Counter, defaultdict
from pathlib import Path
from uuid import uuid4

import pytest
import yaml

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DEPARTMENT_NAME_EN_BY_KEY = {
    "cards": "Cards", "accounts": "Accounts", "loans": "Loans", "transfers": "Transfers", "digital_banking": "Digital banking",
}
LEVEL_NAME_EN_BY_NAME_AR = {"عالية": "High", "متوسطة": "Medium", "منخفضة": "Low"}
LEVELS_HIGHEST_FIRST = ["High", "Medium", "Low"]


def _demo_tenant(slug: str) -> dict:
    tenants = yaml.safe_load((REPOSITORY_ROOT / "deployment" / "demo_tenants.yaml").read_text(encoding="utf-8"))["tenants"]
    return next(tenant for tenant in tenants if tenant["tenant_slug"] == slug)


def _types_from_the_training_file() -> dict[str, tuple[str, str]]:
    levels: dict[str, Counter] = defaultdict(Counter)
    departments: dict[str, set] = defaultdict(set)
    with open(REPOSITORY_ROOT / "department-classifier-training" / "datasets" / "south-bank.csv", encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            levels[row["complaint_type"]][LEVEL_NAME_EN_BY_NAME_AR[row["priority"]]] += 1
            departments[row["complaint_type"]].add(DEPARTMENT_NAME_EN_BY_KEY[row["department"]])
    expected = {}
    for name_ar, counts in levels.items():
        most = max(counts.values())
        [department] = departments[name_ar]
        expected[name_ar] = (department, min((level for level, n in counts.items() if n == most), key=LEVELS_HIGHEST_FIRST.index))
    return expected


def test_south_bank_has_the_45_types_of_its_training_file_at_their_majority_level() -> None:
    seeded = {item["name_ar"]: (item["department"], item["priority_level"]) for item in _demo_tenant("south-bank")["complaint_types"]}

    assert seeded == _types_from_the_training_file()
    assert Counter(level for _, level in seeded.values()) == Counter({"Medium": 34, "High": 9, "Low": 2})
    assert seeded["تعذر إلغاء التحويل"] == ("Transfers", "High")  # the one tie: 4 high, 4 medium


def test_every_type_has_an_english_name_unique_in_its_department_and_north_telecom_has_none() -> None:
    types = _demo_tenant("south-bank")["complaint_types"]

    assert all(item["name_en"].strip() and len(item["name_en"]) <= 80 for item in types)
    assert len({(item["department"], item["name_en"].lower()) for item in types}) == len(types)
    assert "complaint_types" not in _demo_tenant("north-telecom")


@pytest.mark.requires_tenant_database
def test_the_seeding_defines_each_type_in_its_department_at_its_level(tenant_database_session) -> None:
    from core_service.demo_tenants_seeding_entrypoint import define_demo_complaint_types
    from core_service.repositories.tenant_setup.complaint_type_repository import SqlAlchemyComplaintTypeRepository
    from core_service.tenant_setup.department import Department
    from core_service.repositories.tenant_setup.department_repository import SqlAlchemyDepartmentRepository
    from core_service.repositories.tenant_setup.priority_level_repository import SqlAlchemyPriorityLevelRepository

    session = tenant_database_session
    cards = Department(uuid4(), "البطاقات", "Cards", "", True)
    SqlAlchemyDepartmentRepository(session).save_department(cards)

    define_demo_complaint_types(session, [
        {"name_ar": "نشاط مشبوه", "name_en": "Suspicious activity", "department": "Cards", "priority_level": "High"},
        {"name_ar": "بطء الأداء", "name_en": "Slow performance", "department": "Cards", "priority_level": "Low"},
    ], {"Cards": cards.department_id})

    level_name_by_id = {level.priority_level_id: level.name_en
                        for level in SqlAlchemyPriorityLevelRepository(session).list_active_priority_levels()}
    stored = SqlAlchemyComplaintTypeRepository(session).list_active_complaint_types()
    assert {(item.name_en, item.department_id, level_name_by_id[item.priority_level_id]) for item in stored} == {
        ("Suspicious activity", cards.department_id, "High"), ("Slow performance", cards.department_id, "Low"),
    }
