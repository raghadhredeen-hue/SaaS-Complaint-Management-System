import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AccountType, LoginPortal, PermissionCode } from "../api-client/generated";
import { CustomerRegistrationPage } from "../authentication/pages/CustomerRegistrationPage";
import { LegacyTenantPageRedirect } from "../authentication/pages/LegacyTenantPageRedirect";
import { OrganizationEntryPage } from "../authentication/pages/OrganizationEntryPage";
import { PasswordResetConfirmationPage } from "../authentication/pages/PasswordResetConfirmationPage";
import { PasswordResetRequestPage } from "../authentication/pages/PasswordResetRequestPage";
import { TenantLoginPage } from "../authentication/pages/TenantLoginPage";
import { TenantRegistrationPage } from "../authentication/pages/TenantRegistrationPage";
import { AiAnalysisSettingsPage } from "../features/complaint-analysis/pages/AiAnalysisSettingsPage";
import { ComplaintFormBuilderPage } from "../features/complaint-intake/pages/ComplaintFormBuilderPage";
import { ComplaintSubmissionPage } from "../features/complaint-intake/pages/ComplaintSubmissionPage";
import { PermissionDelegationsPage } from "../features/permission-delegations/pages/PermissionDelegationsPage";
import { PlatformDashboardPage } from "../features/platform-administration/pages/PlatformDashboardPage";
import { PlatformLoginPage } from "../features/platform-administration/pages/PlatformLoginPage";
import { PlatformSetupPage } from "../features/platform-administration/pages/PlatformSetupPage";
import { SubscriptionPlansPage } from "../features/platform-administration/pages/SubscriptionPlansPage";
import { TenantAccountsPage } from "../features/platform-administration/pages/TenantAccountsPage";
import { RolesAndPermissionsPage } from "../features/roles-and-permissions/pages/RolesAndPermissionsPage";
import { ComplaintSearchPage } from "../features/complaint-search-and-reporting/pages/ComplaintSearchPage";
import { CustomerComplaintsListPage } from "../features/complaint-search-and-reporting/pages/CustomerComplaintsListPage";
import { ComplaintTypesPage } from "../features/tenant-setup/pages/ComplaintTypesPage";
import { DepartmentsPage } from "../features/tenant-setup/pages/DepartmentsPage";
import { PriorityLevelsPage } from "../features/tenant-setup/pages/PriorityLevelsPage";
import { TenantBrandingPage } from "../features/tenant-setup/pages/TenantBrandingPage";
import { TenantProfilePage } from "../features/tenant-setup/pages/TenantProfilePage";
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
 * Sprint 4 (automatic analysis): the pages of Sprints 1 to 4; the workspace opens on its complaints again. The
 * reports and the organization's and platform's audit logs return with their pages (Sprint 6).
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

        {/* The platform administration (FR-01 to FR-03): its own login and the one-time setup, then the super admin's area, which opens on the dashboard. */}
        <Route path="/platform/setup" element={<PlatformSetupPage />} />
        <Route path="/platform/login" element={<PlatformLoginPage />} />
        <Route path="/platform" element={<RequirePlatformSession><PlatformAdministrationLayout /></RequirePlatformSession>}>
          <Route index element={<Navigate to="dashboard" replace />} />
          <Route path="dashboard" element={<PlatformDashboardPage />} />
          <Route path="tenants" element={<TenantAccountsPage />} />
          <Route path="subscription-plans" element={<SubscriptionPlansPage />} />
        </Route>

        {/* No path of its own: the customer area holds its complaints and its profile. */}
        <Route element={<RequireAuthenticatedAccount accountTypes={[AccountType.CUSTOMER]}><CustomerPortalLayout /></RequireAuthenticatedAccount>}>
          <Route path="/my-complaints" element={<CustomerComplaintsListPage />} />
          <Route path="/my-complaints/new" element={<ComplaintSubmissionPage />} />
          <Route path="/my-profile" element={<ProfilePage />} />
        </Route>

        <Route
          path="/workspace"
          element={
            <RequireAuthenticatedAccount accountTypes={[AccountType.TENANT_ADMIN, AccountType.TENANT_EMPLOYEE]}><TenantWorkspaceLayout /></RequireAuthenticatedAccount>
          }
        >
          <Route index element={<Navigate to="complaints" replace />} />
          <Route path="complaints" element={<ComplaintSearchPage />} />
          <Route path="profile" element={<ProfilePage />} />
          <Route
            path="settings/profile"
            element={<RequirePermission permissionCode={PermissionCode.TENANT_PROFILE_MANAGE}><TenantProfilePage /></RequirePermission>}
          />
          <Route
            path="settings/branding"
            element={<RequirePermission permissionCode={PermissionCode.TENANT_BRANDING_MANAGE}><TenantBrandingPage /></RequirePermission>}
          />
          <Route
            path="settings/departments"
            element={<RequirePermission permissionCode={PermissionCode.DEPARTMENTS_MANAGE}><DepartmentsPage /></RequirePermission>}
          />
          <Route
            path="settings/complaint-types"
            element={<RequirePermission permissionCode={PermissionCode.COMPLAINT_TYPES_MANAGE}><ComplaintTypesPage /></RequirePermission>}
          />
          <Route
            path="settings/employees"
            element={<RequirePermission permissionCode={PermissionCode.EMPLOYEE_ACCOUNTS_MANAGE}><EmployeesPage /></RequirePermission>}
          />
          <Route
            path="settings/roles"
            element={<RequirePermission permissionCode={PermissionCode.ROLES_MANAGE}><RolesAndPermissionsPage /></RequirePermission>}
          />
          <Route
            path="settings/complaint-form"
            element={<RequirePermission permissionCode={PermissionCode.COMPLAINT_FORM_MANAGE}><ComplaintFormBuilderPage /></RequirePermission>}
          />
          <Route
            path="settings/priority-levels"
            element={<RequirePermission permissionCode={PermissionCode.PRIORITY_LEVELS_MANAGE}><PriorityLevelsPage /></RequirePermission>}
          />
          <Route
            path="settings/ai-analysis"
            element={<RequirePermission permissionCode={PermissionCode.AI_ANALYSIS_SETTINGS_MANAGE}><AiAnalysisSettingsPage /></RequirePermission>}
          />
          <Route
            path="settings/permission-delegations"
            element={<RequirePermission permissionCode={PermissionCode.PERMISSION_DELEGATIONS_MANAGE}><PermissionDelegationsPage /></RequirePermission>}
          />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
