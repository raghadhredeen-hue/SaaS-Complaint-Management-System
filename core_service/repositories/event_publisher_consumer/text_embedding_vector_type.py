"""`TextEmbeddingVector`: the pgvector `vector` column type, for the text embeddings (FR-35, ADR-012).

A list of floats is sent as pgvector's text form `[0.1,0.2]` and read back as a list. The
column has no fixed dimension: each embedding is stored with its encoder's name and only
embeddings of the same encoder are compared, so a change of encoder needs no migration.
"""

from sqlalchemy.dialects.postgresql.base import ischema_names
from sqlalchemy.types import UserDefinedType


class TextEmbeddingVector(UserDefinedType):
    cache_ok = True

    def get_col_spec(self, **_kw) -> str:
        return "vector"

    def bind_processor(self, _dialect):
        def process(value):
            return None if value is None else "[" + ",".join(repr(float(item)) for item in value) + "]"

        return process

    def result_processor(self, _dialect, _coltype):
        def process(value):
            if value is None or isinstance(value, list):
                return value
            return [float(item) for item in value.strip("[]").split(",")] if value.strip("[]") else []

        return process


# Reading the schema back (the schema test, Alembic) then knows the type instead of warning about it.
ischema_names["vector"] = TextEmbeddingVector
