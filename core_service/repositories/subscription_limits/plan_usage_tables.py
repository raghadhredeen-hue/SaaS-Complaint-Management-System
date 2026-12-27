"""SQLAlchemy mapping of the plan usage rows in each tenant database (tenant migration 0016, step 7b).

`monthly_complaint_limit_notices`: one row per month in which the tenant admins were emailed that the
monthly complaint limit was reached; the row is written with the email, so it goes once a month only.
"""

from datetime import date, datetime

from sqlalchemy import Date, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from core_service.repositories.tenant_database_table_metadata import TenantDatabaseTable


class MonthlyComplaintLimitNoticeRow(TenantDatabaseTable):
    __tablename__ = "monthly_complaint_limit_notices"

    month_starts_on: Mapped[date] = mapped_column(Date, primary_key=True)
    noticed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
