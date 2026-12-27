"""Add complaint search (FR-20): the SQL normalization function and complaints.complaint_search_text.

`normalize_arabic_text(text)` is the SQL copy of `normalize_arabic_text` in
ai_microservice (team decision, 19/11/2026): remove diacritics and the tatweel,
unify the alef forms, alef maqsura and taa marbuta, turn Arabic-Indic and
Persian digits into 0-9, lowercase Latin letters, shorten letters repeated 3+
times, keep letters and digits separated by single spaces. Both copies are
checked against `shared-test-cases/arabic_text_normalization.json`.

Character classes (\\w, [:alnum:]) are avoided on purpose: in a database with
the C locale they match ASCII only. The letters are listed as Unicode ranges,
and lower() runs with the "C" collation, so the result is the same in every
tenant database whatever its locale (needed by an IMMUTABLE function).

`complaint_search_text` is a stored generated column: PostgreSQL fills it for
existing rows when the column is added, and keeps it in step with the title and
the description. The reference number is matched on its own (search query).

Revision ID: 0012
Revises: 0011
"""

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None

CREATE_NORMALIZE_ARABIC_TEXT = r"""
CREATE FUNCTION normalize_arabic_text(written text) RETURNS text
LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
RETURN btrim(regexp_replace(
  regexp_replace(
    lower(translate(regexp_replace(written, '[ً-ْٰـ]', '', 'g'),
                    'أإآٱىة٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', 'اااايه01234567890123456789') COLLATE "C"),
    '(.)\1{2,}', '\1', 'g'),
  '[^0-9a-zÀ-ÖØ-öø-ɏؠ-ؿف-يٮ-ٯٱ-ۓەۮ-ۯۺ-ۼۿ]+',
  ' ', 'g'))
"""


def upgrade() -> None:
    op.execute(CREATE_NORMALIZE_ARABIC_TEXT)
    op.add_column(
        "complaints",
        sa.Column(
            "complaint_search_text",
            sa.Text(),
            sa.Computed("normalize_arabic_text(complaint_title || ' ' || complaint_description)", persisted=True),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("complaints", "complaint_search_text")
    op.execute("DROP FUNCTION normalize_arabic_text(text)")
