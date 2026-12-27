"""A priority level defined by the tenant admin (ADR-016).

Sprint 1 (account management): only the name's length limit, which the table definition reads (the schema stays
whole). The priority level, its ranking and its defaults return with the automatic priority (Sprint 4).
"""

MAXIMUM_PRIORITY_LEVEL_NAME_LENGTH = 60
