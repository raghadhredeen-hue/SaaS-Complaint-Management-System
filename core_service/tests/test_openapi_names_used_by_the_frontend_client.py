"""The generated frontend client takes its service and method names from these tags and operation ids.

Renaming one breaks the frontend, so this test fails first.

Sprint 4 (automatic analysis): the routes of Sprints 1 to 4 only. The other routes, and the two shapes of a
status transition, return with their sprints (5 and 6).
"""

from core_service.tests.http_test_application import AuthenticatedAccountHolder, http_test_application

EXPECTED_OPERATIONS = {
    ("post", "/api/v1/auth/login"): ("authentication", "log_in"),
    ("get", "/api/v1/me"): ("authentication", "get_authenticated_account"),
    ("patch", "/api/v1/me"): ("authentication", "revise_own_profile"),
    ("put", "/api/v1/me/password"): ("authentication", "change_own_password"),
    ("post", "/api/v1/customer-registrations"): ("authentication", "register_customer"),
    ("post", "/api/v1/auth/password-reset-requests"): ("authentication", "request_password_reset"),
    ("post", "/api/v1/auth/password-resets"): ("authentication", "reset_password"),
    ("get", "/api/v1/employees"): ("employees", "list_employee_accounts"),
    ("post", "/api/v1/employees"): ("employees", "create_employee_account"),
    ("patch", "/api/v1/employees/{employee_account_id}"): ("employees", "revise_employee_account"),
    ("post", "/api/v1/employees/{employee_account_id}/deactivation"): ("employees", "deactivate_employee_account"),
    ("post", "/api/v1/employees/{employee_account_id}/reactivation"): ("employees", "reactivate_employee_account"),
    ("get", "/api/v1/roles"): ("roles", "list_roles"),
    ("post", "/api/v1/roles"): ("roles", "define_role"),
    ("patch", "/api/v1/roles/{role_id}"): ("roles", "revise_role"),
    ("delete", "/api/v1/roles/{role_id}"): ("roles", "delete_role"),
    ("get", "/api/v1/permission-codes"): ("roles", "list_permission_codes"),
    ("post", "/api/v1/platform/auth/login"): ("authentication", "log_in_super_admin"),
    ("get", "/api/v1/platform/setup"): ("platform-setup", "get_platform_setup_status"),
    ("post", "/api/v1/platform/setup"): ("platform-setup", "set_up_platform"),
    ("get", "/api/v1/platform/tenants"): ("platform-tenants", "list_tenant_accounts"),
    ("post", "/api/v1/platform/tenants"): ("platform-tenants", "create_tenant_account"),
    ("patch", "/api/v1/platform/tenants/{tenant_id}"): ("platform-tenants", "revise_tenant_account"),
    ("get", "/api/v1/platform/dashboard"): ("platform-dashboard", "get_platform_dashboard"),
    ("post", "/api/v1/platform/tenants/{tenant_id}/registration-rejection"): ("platform-tenants", "reject_tenant_registration"),
    ("get", "/api/v1/platform/subscription-plans"): ("subscription-plans", "list_subscription_plans"),
    ("post", "/api/v1/platform/subscription-plans"): ("subscription-plans", "define_subscription_plan"),
    ("patch", "/api/v1/platform/subscription-plans/{subscription_plan_id}"): ("subscription-plans", "revise_subscription_plan"),
    ("delete", "/api/v1/platform/subscription-plans/{subscription_plan_id}"): ("subscription-plans", "delete_subscription_plan"),
    ("post", "/api/v1/tenant-registrations"): ("tenant-registrations", "register_tenant"),
    ("get", "/api/v1/permission-delegations"): ("permission-delegations", "list_permission_delegations"),
    ("post", "/api/v1/permission-delegations"): ("permission-delegations", "grant_delegated_permission"),
    ("delete", "/api/v1/permission-delegations/{permission_delegation_id}"): (
        "permission-delegations", "revoke_delegated_permission",
    ),
    ("get", "/api/v1/priority-levels"): ("priority-levels", "list_priority_levels"),
    ("post", "/api/v1/priority-levels"): ("priority-levels", "define_priority_level"),
    ("patch", "/api/v1/priority-levels/{priority_level_id}"): ("priority-levels", "revise_priority_level"),
    ("get", "/api/v1/departments"): ("departments", "list_departments"),
    ("post", "/api/v1/departments"): ("departments", "define_department"),
    ("patch", "/api/v1/departments/{department_id}"): ("departments", "revise_department"),
    ("get", "/api/v1/complaint-types"): ("complaint-types", "list_complaint_types"),
    ("post", "/api/v1/complaint-types"): ("complaint-types", "define_complaint_type"),
    ("patch", "/api/v1/complaint-types/{complaint_type_id}"): ("complaint-types", "revise_complaint_type"),
    ("get", "/api/v1/complaints"): ("complaints", "list_complaints"),
    ("post", "/api/v1/complaints"): ("complaints", "submit_complaint"),
    ("get", "/api/v1/complaints/{complaint_id}/similar-complaints"): ("similar-complaints", "list_similar_complaints"),
    ("get", "/api/v1/complaint-form"): ("complaint-form", "get_complaint_form"),
    ("put", "/api/v1/complaint-form"): ("complaint-form", "publish_complaint_form"),
    ("get", "/api/v1/complaints/{complaint_id}/form-answers"): ("complaint-form", "list_complaint_form_answers"),
    ("put", "/api/v1/tenant/branding"): ("tenant-branding", "set_tenant_brand_color"),
    ("post", "/api/v1/tenant/branding/logo"): ("tenant-branding", "replace_tenant_logo"),
    ("delete", "/api/v1/tenant/branding/logo"): ("tenant-branding", "remove_tenant_logo"),
    ("get", "/api/v1/public/tenants/{tenant_slug}/logos/{logo_id}"): ("tenant-branding", "get_public_tenant_logo"),
    ("get", "/api/v1/complaint-attachment-rules"): ("complaint-attachments", "get_complaint_attachment_rules"),
    ("post", "/api/v1/complaints/{complaint_id}/attachments"): ("complaint-attachments", "add_complaint_attachment"),
    ("get", "/api/v1/complaints/{complaint_id}/attachments"): ("complaint-attachments", "list_complaint_attachments"),
    ("get", "/api/v1/complaints/{complaint_id}/attachments/{complaint_attachment_id}"): (
        "complaint-attachments", "download_complaint_attachment",
    ),
    ("delete", "/api/v1/complaints/{complaint_id}/attachments/{complaint_attachment_id}"): (
        "complaint-attachments", "remove_complaint_attachment",
    ),
    ("get", "/api/v1/complaints/{complaint_id}"): ("complaints", "get_complaint"),
    ("get", "/api/v1/complaints/{complaint_id}/status-transitions"): (
        "complaint-status-transitions", "list_complaint_status_transitions",
    ),
    ("put", "/api/v1/complaints/{complaint_id}/department"): (
        "complaint-department-routing", "route_complaint_to_department",
    ),
    ("put", "/api/v1/complaints/{complaint_id}/priority-level"): (
        "complaint-priority-assignment", "assign_complaint_priority_level",
    ),
    ("get", "/api/v1/ai-analysis-settings"): ("ai-analysis-settings", "get_ai_analysis_settings"),
    ("put", "/api/v1/ai-analysis-settings"): ("ai-analysis-settings", "revise_ai_analysis_settings"),
    ("get", "/api/v1/tenant/profile"): ("tenant-profile", "get_tenant_profile"),
    ("put", "/api/v1/tenant/profile"): ("tenant-profile", "revise_tenant_profile"),
    ("get", "/api/v1/public/tenant-branding"): ("tenant-branding", "get_public_tenant_branding"),
}


def test_every_route_keeps_the_tag_and_operation_id_the_frontend_uses() -> None:
    openapi = http_test_application(AuthenticatedAccountHolder(), {}).openapi()

    found = {
        (method, path): (operation["tags"][0], operation["operationId"])
        for path, operations in openapi["paths"].items()
        for method, operation in operations.items()
    }
    assert found == EXPECTED_OPERATIONS
