import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import { sendNextRequestsToTenant } from "../api-client/apiHttpClient";
import { TenantBrandingService, type PublicTenantBrandingResponse } from "../api-client/generated";
import { useStoredAuthentication } from "../authentication/useStoredAuthentication";

/**
 * What the organization's address shows, before and after login: its names, logo and main colour
 * (`GET /public/tenant-branding`, no login needed). The login page and the header read the same data.
 */
export const publicTenantBrandingKey = ["public-tenant-branding"] as const;

export function usePublicTenantBranding(tenantSlug: string | null | undefined) {
  return useQuery({
    queryKey: [...publicTenantBrandingKey, tenantSlug],
    queryFn: () => {
      if (tenantSlug) sendNextRequestsToTenant(tenantSlug);
      return TenantBrandingService.getPublicTenantBranding();
    },
    enabled: Boolean(tenantSlug),
    retry: false, // an address of no registered organization stays unknown; retrying changes nothing
  });
}

/** The organization's name in the interface language (Core Service already filled any missing name). */
export function localizedOrganizationName(branding: PublicTenantBrandingResponse | undefined, language: string): string | undefined {
  if (!branding) return undefined;
  return language.startsWith("ar") ? branding.organization_name_ar : branding.organization_name_en;
}

/** The signed-in account's organization, as on its login page (its slug until the name loads): header and drawer. */
export function useSignedInOrganizationName(): string | undefined {
  const { i18n } = useTranslation();
  const authentication = useStoredAuthentication();
  const branding = usePublicTenantBranding(authentication?.tenantSlug);
  return localizedOrganizationName(branding.data, i18n.language) ?? authentication?.tenantSlug;
}

/** The signed-in account's organization's look (FR-04): its logo and main colour, as on its login page. */
export function useSignedInOrganizationBranding(): PublicTenantBrandingResponse | undefined {
  return usePublicTenantBranding(useStoredAuthentication()?.tenantSlug).data;
}
