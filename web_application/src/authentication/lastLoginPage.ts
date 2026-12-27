import { LoginPortal } from "../api-client/generated";
import { loginPageAddress, portalFromLink } from "./loginPortals";

/**
 * The login page a person last logged in from (the organization and the page), kept in the browser after logout,
 * so logging out or an ended session returns there; `/login` when there is none.
 */
const STORAGE_KEY = "complaint-management.last-login-page";

interface LastLoginPage {
  tenantSlug: string;
  portal: LoginPortal;
}

export function rememberLoginPage(tenantSlug: string, portal: LoginPortal): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify({ tenantSlug, portal } satisfies LastLoginPage));
  } catch {
    // Storage can be unavailable (private mode): logging out then goes to `/login`.
  }
}

export function lastLoginPageAddress(): string {
  try {
    const stored = JSON.parse(window.localStorage.getItem(STORAGE_KEY) ?? "null") as Partial<LastLoginPage> | null;
    const portal = portalFromLink(stored?.portal ?? null);
    if (stored?.tenantSlug && portal) return loginPageAddress(stored.tenantSlug, portal);
  } catch {
    // An unreadable value is treated as none.
  }
  return "/login";
}
