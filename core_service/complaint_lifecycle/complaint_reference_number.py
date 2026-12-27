"""The visible number of a complaint (`C-000042`), different from `complaint_id` (UUID).

The number comes from the PostgreSQL sequence `complaint_reference_number_sequence`
of the tenant database, so numbers never repeat inside a tenant.
"""

REFERENCE_NUMBER_PREFIX = "C-"


def format_reference_number(sequence_value: int) -> str:
    return f"{REFERENCE_NUMBER_PREFIX}{sequence_value:06d}"
