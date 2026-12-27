import { useSyncExternalStore } from "react";

import type { PermissionCode } from "../api-client/generated";
import { authenticatedAccountStore } from "./authenticatedAccountStore";

export function useStoredAuthentication() {
  return useSyncExternalStore(authenticatedAccountStore.subscribe, authenticatedAccountStore.current);
}

/** What the UI may offer. The server still checks every call (FR-07). */
export function useAccountPermissions() {
  const authentication = useStoredAuthentication();
  const codes = new Set<PermissionCode>(authentication?.account.permission_codes ?? []);
  return { has: (code: PermissionCode) => codes.has(code) };
}
