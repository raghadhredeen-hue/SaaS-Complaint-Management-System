"""The declarative parent of every table in a tenant database.

`DeclarativeBase` is required by SQLAlchemy. Every `*Row` class in a
`*_tables.py` file of a tenant context inherits from `TenantDatabaseTable`, so
all tenant tables share one metadata. The directory database has its own
parent, `DirectoryDatabaseTable`, because it is a different database.

A table that references a table of another context names it by string
(`ForeignKey("priority_levels.priority_level_id")`) instead of importing that
context's `*Row` class, so no context imports another context's tables.
"""

from enum import StrEnum

from sqlalchemy.orm import DeclarativeBase


class TenantDatabaseTable(DeclarativeBase):
    pass


def stored_enum_values(enum_class: type[StrEnum]) -> list[str]:
    """PostgreSQL enum labels are the enum values (`in_progress`), not the member names (`IN_PROGRESS`)."""
    return [member.value for member in enum_class]
