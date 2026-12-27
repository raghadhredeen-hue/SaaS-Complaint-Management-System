"""One recorded change of a complaint's status (ADR-015).

Sprint 1 (account management): only the reason's length limit, which the table definition reads (the schema
stays whole). The transition itself returns with status tracking (Sprint 5).
"""

MAXIMUM_TRANSITION_REASON_LENGTH = 1000  # the request DTO and the database CHECK both use this value
