"""Alembic environment of the directory database (ADR-002).

The target database is given with `-x directory_database_url=...` on the command
line, or as `sqlalchemy.url` by `directory_schema_migration.py`.
"""

from alembic import context
from sqlalchemy import create_engine, pool

directory_database_url = context.get_x_argument(as_dictionary=True).get("directory_database_url") or context.config.get_main_option(
    "sqlalchemy.url"
)
if not directory_database_url:
    raise RuntimeError("Give the directory database: alembic -x directory_database_url=...tgresql+psycopg://... upgrade head")

engine = create_engine(directory_database_url, poolclass=pool.NullPool)
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=None)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
