import { OpenAPI } from "./generated";
import { authenticatedAccountStore } from "../authentication/authenticatedAccountStore";
import { isPlatformApiUrl, platformSessionStore } from "../features/platform-administration/platformSessionStore";

/**
 * The only configuration of the generated client: every call carries the stored
 * access token and its tenant (`X-Tenant-Slug`). Before log-in, the login form names
 * the tenant with `sendNextRequestsToTenant`. The platform's routes (`/api/v1/platform`,
 * FR-01) carry the super admin's platform token instead, and no tenant. Paths in the
 * generated client already start with `/api/v1`, so the base stays empty (the dev server
 * and nginx proxy `/api` to Core Service).
 */
let tenantSlugForLogin: string | null = null;

export function sendNextRequestsToTenant(tenantSlug: string): void {
  tenantSlugForLogin = tenantSlug;
}

export function configureApiHttpClient(): void {
  OpenAPI.BASE = "";
  OpenAPI.TOKEN = async ({ url }) =>
    (isPlatformApiUrl(url) ? platformSessionStore.current()?.accessToken : authenticatedAccountStore.current()?.accessToken) ?? "";
  OpenAPI.HEADERS = async ({ url }): Promise<Record<string, string>> => {
    if (isPlatformApiUrl(url)) return {};
    const tenantSlug = authenticatedAccountStore.current()?.tenantSlug ?? tenantSlugForLogin;
    return tenantSlug ? { "X-Tenant-Slug": tenantSlug } : {};
  };
}
