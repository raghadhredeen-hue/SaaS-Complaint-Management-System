"""The length limits of a complaint's text fields: the only definition.

The request DTOs and the table read them from here, and FastAPI publishes them
in the OpenAPI schema. The migrations keep the literal values of the time they
were written; `tests/test_database_schema_matches_the_code.py` fails if the
two ever differ.
"""

MAXIMUM_REFERENCE_NUMBER_LENGTH = 20
MAXIMUM_COMPLAINT_TITLE_LENGTH = 200
MAXIMUM_COMPLAINT_DESCRIPTION_LENGTH = 5000
MAXIMUM_RESOLUTION_SUMMARY_LENGTH = 4000
