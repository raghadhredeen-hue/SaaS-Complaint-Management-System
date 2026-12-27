"""The generated frontend client takes its service and method names from these tags and operation ids.

Renaming one breaks the frontend, so this test fails first.

Sprint 1 (account management): the routes of account management only. The other routes, and the two shapes of a
status transition, return with their sprints (2 to 6).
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
    ("post", "/api/v1/platform/tenants/{tenant_id}/registration-rejection"): ("platform-tenants", "reject_tenant_registration"),
    ("get", "/api/v1/platform/subscription-plans"): ("subscription-plans", "list_subscription_plans"),
    ("post", "/api/v1/tenant-registrations"): ("tenant-registrations", "register_tenant"),
    ("get", "/api/v1/departments"): ("departments", "list_departments"),
    ("get", "/api/v1/public/tenants/{tenant_slug}/logos/{logo_id}"): ("tenant-branding", "get_public_tenant_logo"),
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
