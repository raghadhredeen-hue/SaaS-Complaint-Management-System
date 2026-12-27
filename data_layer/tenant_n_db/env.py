"""Alembic environment of every tenant database (one schema, run on each tenant database).

The target database is given with `-x tenant_database_url=...` on the command
line, or as `sqlalchemy.url` by `tenant_schema_migration_runner.py`.
"""

from alembic import context
from sqlalchemy import create_engine, pool

tenant_database_url = context.get_x_argument(as_dictionary=True).get("tenant_database_url") or context.config.get_main_option(
    "sqlalchemy.url"
)
if not tenant_database_url:
    raise RuntimeError("Give the tenant database: alembic -x tenant_database_url=postgresql+psycopg://... upgrade head")

engine = create_engine(tenant_database_url, poolclass=pool.NullPool)
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=None)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
