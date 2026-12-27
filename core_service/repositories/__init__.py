"""The repositories of Core Service, one folder per box of the architecture image.

Sprint 1 (account management): the schema stays whole (every migration and every `*_tables.py`), but the
Sprint 1 routes no longer import the complaints' tables. The account, audit log and email outbox tables name
`complaints` in their foreign keys, and SQLAlchemy resolves those names when it saves a row, so every tenant
table is loaded here, before any repository is used.
"""

import core_service.repositories.authentication.failed_login_tables  # noqa: F401
import core_service.repositories.authentication.password_reset_request_tables  # noqa: F401
import core_service.repositories.authentication.permission_delegation_tables  # noqa: F401
import core_service.repositories.authentication.role_tables  # noqa: F401
import core_service.repositories.authentication.user_account_tables  # noqa: F401
import core_service.repositories.complaint_api.complaint_attachment_tables  # noqa: F401
import core_service.repositories.complaint_lifecycle.complaint_escalation_tables  # noqa: F401
import core_service.repositories.complaint_lifecycle.complaint_status_transition_tables  # noqa: F401
import core_service.repositories.complaint_lifecycle.complaint_tables  # noqa: F401
import core_service.repositories.complaint_lifecycle.internal_comment_tables  # noqa: F401
import core_service.repositories.complaint_lifecycle.resolution_rating_tables  # noqa: F401
import core_service.repositories.event_publisher_consumer.complaint_text_embedding_tables  # noqa: F401
import core_service.repositories.notifications_and_audit.audit_log_tables  # noqa: F401
import core_service.repositories.notifications_and_audit.email_notification_delivery_tables  # noqa: F401
import core_service.repositories.subscription_limits.plan_usage_tables  # noqa: F401
import core_service.repositories.tenant_setup.ai_analysis_settings_tables  # noqa: F401
import core_service.repositories.tenant_setup.complaint_type_tables  # noqa: F401
import core_service.repositories.tenant_setup.department_tables  # noqa: F401
import core_service.repositories.tenant_setup.priority_level_tables  # noqa: F401
import core_service.repositories.tenant_setup.tenant_branding_tables  # noqa: F401
import core_service.repositories.tenant_setup.tenant_profile_tables  # noqa: F401
