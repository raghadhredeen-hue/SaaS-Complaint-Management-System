import { useTranslation } from "react-i18next";

import { useStoredAuthentication } from "../authentication/useStoredAuthentication";
import { usePublicTenantBranding } from "../tenant-branding/usePublicTenantBranding";
import { formatDateByLanguage, formatDateTimeByLanguage } from "./formatDateAndNumberByLanguage";

/**
 * The organization's time zone (step 7b): from its public branding, for the signed-in account's organization,
 * or for `tenantSlug` on the pages before login. Undefined (the device's zone) until it loads, or outside an
 * organization (the platform pages).
 */
export function useTenantTimeZone(tenantSlug?: string | null): string | undefined {
  const authentication = useStoredAuthentication();
  const branding = usePublicTenantBranding(tenantSlug ?? authentication?.tenantSlug);
  return branding.data?.time_zone;
}

/** Dates and times in the interface language and the organization's time zone (one place, DRY). */
export function useDateFormatting(tenantSlug?: string | null) {
  const { i18n } = useTranslation();
  const timeZone = useTenantTimeZone(tenantSlug);
  return {
    timeZone,
    formatDateTime: (isoDateTime: string) => formatDateTimeByLanguage(isoDateTime, i18n.language, timeZone),
    formatDate: (isoDateTime: string) => formatDateByLanguage(isoDateTime, i18n.language, timeZone),
    /** A calendar day ("YYYY-MM-DD", such as a due date): already a day of the organization, so no zone applies. */
    formatDay: (day: string) => formatDateByLanguage(`${day}T00:00:00`, i18n.language),
  };
}
