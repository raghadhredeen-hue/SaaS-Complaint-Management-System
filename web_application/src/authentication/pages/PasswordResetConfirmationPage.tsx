import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router-dom";

import { apiErrorCode } from "../../api-client/apiErrorCode";
import { LoginPortal } from "../../api-client/generated";
import { fieldLimits } from "../../api-client/schemaLimits";
import { Button } from "../../design-system/Button";
import { ButtonLink } from "../../design-system/ButtonLink";
import { ErrorNotice } from "../../design-system/ErrorNotice";
import pageStyles from "../../design-system/PageLayout.module.css";
import { TextInput } from "../../design-system/TextInput";
import { localizedOrganizationName, usePublicTenantBranding } from "../../tenant-branding/usePublicTenantBranding";
import { TenantAuthenticationShell } from "../components/TenantAuthenticationShell";
import styles from "../components/TenantAuthenticationShell.module.css";
import { useResetPassword } from "../hooks/usePasswordReset";
import { loginPageAddress, portalFromLink } from "../loginPortals";
import { tenantSlugFromAddress } from "../tenantSlugFromAddress";

/**
 * `/password-reset/confirm?tenant=…&token=…` (FR-27, step 2): the page the emailed link opens. The organization comes
 * from the address, else from the link. The link works once; a used or expired link offers a new one.
 * A new employee's link (FR-06) adds `welcome=1`: the same page welcomes them to the organization instead,
 * since they are setting their first password, not replacing one. The link names the login page of the account
 * (`portal=`), where «دخول» leads afterwards; a link without it leads to the organization's customers page.
 */
export function PasswordResetConfirmationPage() {
  const { t, i18n } = useTranslation();
  const [searchParams] = useSearchParams();
  const tenantSlug = tenantSlugFromAddress() ?? searchParams.get("tenant") ?? "";
  const isWelcome = searchParams.get("welcome") === "1";
  const branding = usePublicTenantBranding(isWelcome ? tenantSlug : null);
  const organizationName = localizedOrganizationName(branding.data, i18n.language);
  const title = !isWelcome
    ? t("passwordReset.confirmTitle")
    : organizationName
      ? t("passwordReset.welcomeTitle", { organization: organizationName })
      : t("passwordReset.welcomeTitleWithoutOrganization");
  const passwordResetToken = searchParams.get("token") ?? "";
  const loginPage = tenantSlug
    ? loginPageAddress(tenantSlug, portalFromLink(searchParams.get("portal")) ?? LoginPortal.CUSTOMERS)
    : "/login";
  const newLinkPage = tenantSlug ? `/login/${tenantSlug}/password-reset` : "/login";
  const [newPassword, setNewPassword] = useState("");
  const [repeatedPassword, setRepeatedPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const passwordMinimum = fieldLimits.passwordMinimum ?? 8;
  const resetPassword = useResetPassword();
  const linkIsUnusable = !passwordResetToken || !tenantSlug || apiErrorCode(resetPassword.error) === "password_reset_link_invalid";

  function submit(event: FormEvent) {
    event.preventDefault();
    const form = event.currentTarget;
    const nextErrors: Record<string, string> = {};
    if (!newPassword) nextErrors.newPassword = t("validation.required");
    else if (newPassword.length < passwordMinimum) nextErrors.newPassword = t("validation.passwordMinimum", { count: passwordMinimum });
    if (!repeatedPassword) nextErrors.repeatedPassword = t("validation.required");
    else if (newPassword !== repeatedPassword) nextErrors.repeatedPassword = t("validation.passwordsDiffer");
    setFieldErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      requestAnimationFrame(() => {
        const invalid = form.querySelector<HTMLElement>('[aria-invalid="true"]');
        invalid?.focus();
      });
      return;
    }
    resetPassword.mutate({ tenantSlug, passwordResetToken, newPassword });
  }

  const clearFieldError = (name: string) => setFieldErrors((current) => {
    if (!current[name]) return current;
    const next = { ...current };
    delete next[name];
    return next;
  });

  if (resetPassword.isSuccess) {
    return (
      <TenantAuthenticationShell
        tenantSlug={tenantSlug || null}
        title={title}
        intro={isWelcome ? t("passwordReset.welcomeIntro", { count: fieldLimits.passwordMinimum }) : t("passwordReset.passwordSetIntro")}
        onSubmit={(event) => event.preventDefault()}
      >
        <p role="status" className={pageStyles.statusMessage}>
          {isWelcome ? t("passwordReset.welcomePasswordSet") : t("passwordReset.passwordSet")}
        </p>
        <ButtonLink to={loginPage} variant="primary">{t("login.submit")}</ButtonLink>
      </TenantAuthenticationShell>
    );
  }

  return (
    <TenantAuthenticationShell
      tenantSlug={tenantSlug || null}
      title={title}
      intro={t(isWelcome ? "passwordReset.welcomeIntro" : "passwordReset.confirmIntro", { count: fieldLimits.passwordMinimum })}
      onSubmit={submit}
    >
      {linkIsUnusable ? (
        <>
          <ErrorNotice message={t("apiErrors.password_reset_link_invalid")} />
          <ButtonLink to={newLinkPage} variant="primary">{t("passwordReset.askForNewLink")}</ButtonLink>
        </>
      ) : (
        <>
          {resetPassword.error && <ErrorNotice message={t(`apiErrors.${apiErrorCode(resetPassword.error)}`)} />}
          <TextInput
            label={t("passwordReset.newPassword")}
            type="password"
            revealAsText
            autoComplete="new-password"
            minLength={passwordMinimum}
            value={newPassword}
            onChange={(value) => { setNewPassword(value); clearFieldError("newPassword"); }}
            error={fieldErrors.newPassword}
            required
          />
          <TextInput
            label={t("passwordReset.repeatNewPassword")}
            type="password"
            revealAsText
            autoComplete="new-password"
            value={repeatedPassword}
            onChange={(value) => { setRepeatedPassword(value); clearFieldError("repeatedPassword"); }}
            error={fieldErrors.repeatedPassword}
            required
          />
          <Button type="submit" variant="primary" className={styles.submit} disabled={resetPassword.isPending}>
            {t("passwordReset.savePassword")}
          </Button>
        </>
      )}
      <Link to={loginPage} className={`${styles.textLink} ${styles.backToLogin}`}>{t("passwordReset.backToLogin")}</Link>
    </TenantAuthenticationShell>
  );
}
