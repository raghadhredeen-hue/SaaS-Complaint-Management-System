import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AccountType, LoginPortal, PermissionCode } from "../api-client/generated";
import { CustomerRegistrationPage } from "../authentication/pages/CustomerRegistrationPage";
import { LegacyTenantPageRedirect } from "../authentication/pages/LegacyTenantPageRedirect";
import { OrganizationEntryPage } from "../authentication/pages/OrganizationEntryPage";
import { PasswordResetConfirmationPage } from "../authentication/pages/PasswordResetConfirmationPage";
import { PasswordResetRequestPage } from "../authentication/pages/PasswordResetRequestPage";
import { TenantLoginPage } from "../authentication/pages/TenantLoginPage";
import { TenantRegistrationPage } from "../authentication/pages/TenantRegistrationPage";
import { PlatformLoginPage } from "../features/platform-administration/pages/PlatformLoginPage";
import { PlatformSetupPage } from "../features/platform-administration/pages/PlatformSetupPage";
import { TenantAccountsPage } from "../features/platform-administration/pages/TenantAccountsPage";
import { RolesAndPermissionsPage } from "../features/roles-and-permissions/pages/RolesAndPermissionsPage";
import { EmployeesPage } from "../features/user-accounts/pages/EmployeesPage";
import { ProfilePage } from "../features/user-accounts/pages/ProfilePage";
import { CustomerPortalLayout } from "./layouts/CustomerPortalLayout";
import { PlatformAdministrationLayout } from "./layouts/PlatformAdministrationLayout";
import { TenantWorkspaceLayout } from "./layouts/TenantWorkspaceLayout";
import {
  HomeForAuthenticatedAccount,
  RequireAuthenticatedAccount,
  RequirePermission,
  RequirePlatformSession,
} from "./PermissionRouteGuard";

/**
 * Every route of the app (SOURCE_CODE_LAYOUT section 8).
 *
 * Sprint 1 (account management): login, registration, password recovery, my profile, employees, roles and the
 * platform's organizations. The other pages return with their sprints (2 to 6), and each area opens on a Sprint 1
 * page: the workspace and the customer area on my profile, the platform on its organizations.
 */
export function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomeForAuthenticatedAccount />} />
        {/* Each organization's login pages, by link: customers and employees (two tabs), its tenant admin, then its customer
            registration and password recovery. `/login` asks for the organization; the old addresses lead to the new ones. */}
        <Route path="/login" element={<OrganizationEntryPage />} />
        <Route path="/login/:tenantSlug" element={<TenantLoginPage portal={LoginPortal.CUSTOMERS} />} />
        <Route path="/login/:tenantSlug/employee" element={<TenantLoginPage portal={LoginPortal.EMPLOYEES} />} />
        <Route path="/login/:tenantSlug/admin" element={<TenantLoginPage portal={LoginPortal.TENANT_ADMIN} />} />
        <Route path="/login/:tenantSlug/register" element={<CustomerRegistrationPage />} />
        <Route path="/login/:tenantSlug/password-reset" element={<PasswordResetRequestPage />} />
        <Route path="/register" element={<LegacyTenantPageRedirect page="register" />} />
        <Route path="/password-reset" element={<LegacyTenantPageRedirect page="password-reset" />} />
        <Route path="/password-reset/confirm" element={<PasswordResetConfirmationPage />} />
        <Route path="/register-organization" element={<TenantRegistrationPage />} />

        {/* The platform administration (FR-01): its own login and the one-time setup, then the super admin's area, which opens on the organizations. */}
        <Route path="/platform/setup" element={<PlatformSetupPage />} />
        <Route path="/platform/login" element={<PlatformLoginPage />} />
        <Route path="/platform" element={<RequirePlatformSession><PlatformAdministrationLayout /></RequirePlatformSession>}>
          <Route index element={<Navigate to="tenants" replace />} />
          <Route path="tenants" element={<TenantAccountsPage />} />
        </Route>

        {/* No path of its own: the customer area holds the customer's profile. */}
        <Route element={<RequireAuthenticatedAccount accountTypes={[AccountType.CUSTOMER]}><CustomerPortalLayout /></RequireAuthenticatedAccount>}>
          <Route path="/my-profile" element={<ProfilePage />} />
        </Route>

        <Route
          path="/workspace"
          element={
            <RequireAuthenticatedAccount accountTypes={[AccountType.TENANT_ADMIN, AccountType.TENANT_EMPLOYEE]}><TenantWorkspaceLayout /></RequireAuthenticatedAccount>
          }
        >
          <Route index element={<Navigate to="profile" replace />} />
          <Route path="profile" element={<ProfilePage />} />
          <Route
            path="settings/employees"
            element={<RequirePermission permissionCode={PermissionCode.EMPLOYEE_ACCOUNTS_MANAGE}><EmployeesPage /></RequirePermission>}
          />
          <Route
            path="settings/roles"
            element={<RequirePermission permissionCode={PermissionCode.ROLES_MANAGE}><RolesAndPermissionsPage /></RequirePermission>}
          />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
