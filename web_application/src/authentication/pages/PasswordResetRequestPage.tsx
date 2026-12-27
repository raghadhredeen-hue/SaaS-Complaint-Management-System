import { MailQuestion } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useLocation, useParams } from "react-router-dom";

import { apiErrorCode, apiErrorDetails } from "../../api-client/apiErrorCode";
import { LoginPortal, type PasswordResetLinkAllowanceResponse } from "../../api-client/generated";
import { Button } from "../../design-system/Button";
import { ErrorNotice } from "../../design-system/ErrorNotice";
import pageStyles from "../../design-system/PageLayout.module.css";
import { TextInput } from "../../design-system/TextInput";
import { minutesAndSeconds, useSecondsUntil } from "../../design-system/useSecondsUntil";
import { useDateFormatting } from "../../localization/useDateFormatting";
import { TenantAuthenticationShell } from "../components/TenantAuthenticationShell";
import styles from "../components/TenantAuthenticationShell.module.css";
import { useCanonicalTenantSlug } from "../hooks/useCanonicalTenantSlug";
import { useRequestPasswordReset } from "../hooks/usePasswordReset";
import { loginPageAddress, portalFromLink } from "../loginPortals";

/**
 * `/login/{tenant}/password-reset` (FR-27, step 1): the account's email in; a one-time link goes to it if it belongs to an account.
 * Then "I did not get any email" asks for a second link, two minutes later at the earliest. After the second link,
 * Core Service accepts no other for that email for 24 hours. The page only shows what Core Service decided.
 */
export function PasswordResetRequestPage() {
  const { t } = useTranslation();
  const location = useLocation();
  const { tenantSlug: slugInAddress = "" } = useParams();
  const canonical = useCanonicalTenantSlug(slugInAddress);
  const tenantSlug = canonical.tenantSlug;
  // Back to the login page that linked here (its «نسيت كلمة المرور؟»), the customers page otherwise.
  const cameFrom = portalFromLink((location.state as { portal?: string } | null)?.portal ?? null) ?? LoginPortal.CUSTOMERS;
  const [email, setEmail] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const clearFieldError = (name: string) => setFieldErrors((current) => {
    if (!current[name]) return current;
    const next = { ...current };
    delete next[name];
    return next;
  });
  const [allowance, setAllowance] = useState<PasswordResetLinkAllowanceResponse>();
  const requestPasswordReset = useRequestPasswordReset();
  const secondsUntilNextLink = useSecondsUntil(allowance?.next_request_allowed_at);
  // The time of the next link, in the time zone of the organization the request went to (not the one being typed).
  const { formatDateTime } = useDateFormatting(requestPasswordReset.variables?.tenantSlug);

  function askForLink() {
    requestPasswordReset.mutate(
      { tenantSlug, email },
      { onSuccess: (answer) => setAllowance(answer) },
    );
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    const form = event.currentTarget;
    const nextErrors: Record<string, string> = {};
    if (!email.trim()) nextErrors.email = t("validation.required");
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) nextErrors.email = t("validation.email");
    setFieldErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      requestAnimationFrame(() => {
        const invalid = form.querySelector<HTMLElement>('[aria-invalid="true"]');
        invalid?.focus();
      });
      return;
    }
    askForLink();
  }

  const errorCode = requestPasswordReset.error ? apiErrorCode(requestPasswordReset.error) : null;
  const refusedUntil = errorCode === "password_reset_requests_limit_reached"
    ? (apiErrorDetails(requestPasswordReset.error).next_request_allowed_at as string | undefined)
    : undefined;
  const formattedTime = formatDateTime;

  if (canonical.redirect) return <Navigate to={canonical.redirect} replace />;

  return (
    <TenantAuthenticationShell
      tenantSlug={tenantSlug}
      title={t("passwordReset.requestTitle")}
      intro={t("passwordReset.requestIntro")}
      onSubmit={submit}
    >
      {refusedUntil ? (
        <ErrorNotice message={t("passwordReset.tooSoon", { time: formattedTime(refusedUntil) })} />
      ) : (
        errorCode && <ErrorNotice message={t(`apiErrors.${errorCode}`)} />
      )}
      {allowance ? (
        allowance.links_left > 0 ? (
          <>
            <p role="status" className={pageStyles.statusMessage}>{t("passwordReset.linkSent")}</p>
            <p className={styles.intro}>
              {secondsUntilNextLink > 0
                ? t("passwordReset.secondLinkAvailableIn", { remaining: minutesAndSeconds(secondsUntilNextLink) })
                : t("passwordReset.secondLinkAvailableNow")}
            </p>
            <Button
              variant="secondary"
              icon={MailQuestion}
              disabled={secondsUntilNextLink > 0 || requestPasswordReset.isPending}
              onClick={askForLink}
            >
              {t("passwordReset.didNotGetEmail")}
            </Button>
          </>
        ) : (
          <p role="status" className={pageStyles.statusMessage}>
            {t("passwordReset.secondLinkSent", { time: formattedTime(allowance.next_request_allowed_at) })}
          </p>
        )
      ) : (
        <>
          <TextInput
            label={t("login.email")}
            type="email"
            dir="ltr"
            placeholder={t("login.emailPlaceholder")}
            autoComplete="username"
            value={email}
            onChange={(value) => { setEmail(value); clearFieldError("email"); }}
            error={fieldErrors.email ?? (errorCode === "email_address_invalid" ? t("apiErrors.email_address_invalid") : undefined)}
            required
          />
          <Button type="submit" variant="primary" className={styles.submit} disabled={requestPasswordReset.isPending}>
            {t("passwordReset.sendLink")}
          </Button>
        </>
      )}
      <Link to={loginPageAddress(tenantSlug, cameFrom)} className={`${styles.textLink} ${styles.backToLogin}`}>
        {t("passwordReset.backToLogin")}
      </Link>
    </TenantAuthenticationShell>
  );
}
