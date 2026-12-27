import type { TFunction } from "i18next";

import { AccountType, LoginPortal } from "../api-client/generated";

/**
 * The organization's login pages, by link: customers on `/login/{tenant}`, employees on `/login/{tenant}/employee`,
 * the tenant admin on `/login/{tenant}/admin`. Each page names itself when logging in (`login_portal`), and the server
 * refuses an account of another page with the page it belongs to (`login_portal_mismatch`).
 */
const PATH_SUFFIX: Record<LoginPortal, string> = {
  [LoginPortal.CUSTOMERS]: "",
  [LoginPortal.EMPLOYEES]: "/employee",
  [LoginPortal.TENANT_ADMIN]: "/admin",
};

export function loginPageAddress(tenantSlug: string, portal: LoginPortal = LoginPortal.CUSTOMERS): string {
  return `/login/${tenantSlug}${PATH_SUFFIX[portal]}`;
}

export function portalOfAccountType(accountType: AccountType): LoginPortal {
  if (accountType === AccountType.TENANT_ADMIN) return LoginPortal.TENANT_ADMIN;
  if (accountType === AccountType.TENANT_EMPLOYEE) return LoginPortal.EMPLOYEES;
  return LoginPortal.CUSTOMERS;
}

/** A `portal=` value from an email link, or undefined when the link has none (or an unknown one). */
export function portalFromLink(value: string | null): LoginPortal | undefined {
  return Object.values(LoginPortal).find((portal) => portal === value);
}

export interface PortalMismatchMessage {
  text: string;
  to: string;
  linkText: string;
}

/** What the page says when the account belongs to another page, and the way there. */
export function portalMismatchMessage(t: TFunction, tenantSlug: string, accountPortal: unknown): PortalMismatchMessage {
  const portal = portalFromLink(typeof accountPortal === "string" ? accountPortal : null) ?? LoginPortal.CUSTOMERS;
  const to = loginPageAddress(tenantSlug, portal);
  if (portal === LoginPortal.TENANT_ADMIN) {
    return { text: t("tenantLogin.mismatch.tenantAdmin"), to, linkText: t("tenantLogin.mismatch.tenantAdminLink") };
  }
  if (portal === LoginPortal.EMPLOYEES) {
    return { text: t("tenantLogin.mismatch.employee"), to, linkText: t("tenantLogin.mismatch.employeeLink") };
  }
  return { text: t("tenantLogin.mismatch.customer"), to, linkText: t("tenantLogin.mismatch.customerLink") };
}
