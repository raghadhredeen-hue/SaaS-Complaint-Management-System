"""A complaint's escalation to the tenant admins by its assigned employee (FR-39).

Sprint 1 (account management): only the reason's length limit, which the table definition reads (the schema
stays whole). `ComplaintEscalation` and its recording return with complaint processing (Sprint 5).
"""

MAXIMUM_ESCALATION_REASON_LENGTH = 1000  # the request DTO and the column both use this value
