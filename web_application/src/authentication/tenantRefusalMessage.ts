import i18next, { type TFunction } from "i18next";

/**
 * What a refusal says before login. An organization that cannot be used (`tenant_access_refused`) gets one message
 * per status (FR-01: waiting for approval, suspended, subscription ended); a login locked after five wrong passwords
 * says in how many minutes it may be tried again, and a refused registration from when (step 21); any other refusal
 * its `apiErrors` text.
 */
export function refusalMessage(t: TFunction, errorCode: string, details: Record<string, unknown>): string {
  const accessStatus = errorCode === "tenant_access_refused" ? details.access_status : undefined;
  if (typeof accessStatus === "string") return t(`login.tenantAccess.${accessStatus}`);
  if (errorCode === "login_temporarily_locked" && typeof details.retry_after_seconds === "number") {
    return t("apiErrors.login_temporarily_locked", { count: Math.max(1, Math.ceil(details.retry_after_seconds / 60)) });
  }
  if (errorCode === "registrations_limit_reached" && typeof details.next_registration_allowed_at === "string") {
    const time = new Intl.DateTimeFormat(i18next.language.startsWith("ar") ? "ar" : "en", { timeStyle: "short" }).format(new Date(details.next_registration_allowed_at));
    return t("apiErrors.registrations_limit_reached", { time });
  }
  return t(`apiErrors.${errorCode}`);
}
