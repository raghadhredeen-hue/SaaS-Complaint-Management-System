import type { ReactNode } from "react";
import { Navigate } from "react-router-dom";

import { AccountType, type PermissionCode } from "../api-client/generated";
import { useAccountPermissions, useStoredAuthentication } from "../authentication/useStoredAuthentication";
import { usePlatformSession } from "../features/platform-administration/platformSessionStore";
import { lastLoginPageAddress } from "../authentication/lastLoginPage";

/**
 * Keeps a route to the accounts it is for. It only spares people screens they
 * cannot use: the server refuses the calls anyway (FR-07).
 */
export function RequireAuthenticatedAccount({ accountTypes, children }: { accountTypes: AccountType[]; children: ReactNode }) {
  const authentication = useStoredAuthentication();
  if (!authentication) return <Navigate to={lastLoginPageAddress()} replace />;
  if (!accountTypes.includes(authentication.account.account_type)) return <Navigate to="/" replace />;
  return <>{children}</>;
}

/** The platform administration needs the super admin's session (FR-01); a tenant account's session is not one. */
export function RequirePlatformSession({ children }: { children: ReactNode }) {
  return usePlatformSession() ? <>{children}</> : <Navigate to="/platform/login" replace />;
}

export function RequirePermission({ permissionCode, children }: { permissionCode: PermissionCode; children: ReactNode }) {
  const permissions = useAccountPermissions();
  return permissions.has(permissionCode) ? <>{children}</> : <Navigate to="/workspace/profile" replace />;
}

/** `/`: each account type has its own home. Sprint 3 (complaint submission): the customer's complaints; the staff's my profile, until their complaints page returns (Sprint 5). */
export function HomeForAuthenticatedAccount() {
  const authentication = useStoredAuthentication();
  if (!authentication) return <Navigate to={lastLoginPageAddress()} replace />;
  return <Navigate to={authentication.account.account_type === AccountType.CUSTOMER ? "/my-complaints" : "/workspace/profile"} replace />;
}
