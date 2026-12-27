import { useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useLocation, useParams } from "react-router-dom";

import { apiErrorCode, apiErrorDetails } from "../../api-client/apiErrorCode";
import { LoginPortal } from "../../api-client/generated";
import { Button } from "../../design-system/Button";
import { ErrorNotice } from "../../design-system/ErrorNotice";
import { TextInput } from "../../design-system/TextInput";
import { usePublicTenantBranding } from "../../tenant-branding/usePublicTenantBranding";
import { authenticatedAccountStore } from "../authenticatedAccountStore";
import { TenantAuthenticationShell } from "../components/TenantAuthenticationShell";
import styles from "../components/TenantAuthenticationShell.module.css";
import { useCanonicalTenantSlug } from "../hooks/useCanonicalTenantSlug";
import { useLogin } from "../hooks/useLogin";
import { loginPageAddress, portalMismatchMessage } from "../loginPortals";
import { refusalMessage } from "../tenantRefusalMessage";
import { useStoredAuthentication } from "../useStoredAuthentication";

const TITLES: Record<LoginPortal, { title: string; intro: string }> = {
  [LoginPortal.CUSTOMERS]: { title: "tenantLogin.customerTitle", intro: "tenantLogin.customerIntro" },
  [LoginPortal.EMPLOYEES]: { title: "tenantLogin.employeeTitle", intro: "tenantLogin.employeeIntro" },
  [LoginPortal.TENANT_ADMIN]: { title: "tenantLogin.adminTitle", intro: "tenantLogin.adminIntro" },
};

/**
 * An organization's login page, by link (FR-25): `/login/{tenant}` for customers and `/login/{tenant}/employee` for
 * employees (two tabs, each its own address), `/login/{tenant}/admin` for its tenant admin. The page names itself
 * when logging in, and an account of another page is sent to its own. Customers without an account create one
 * (FR-38). An organization waiting for approval or suspended is refused with its message, here and when a session
 * ends because of it.
 */
export function TenantLoginPage({ portal }: { portal: LoginPortal }) {
  const { t } = useTranslation();
  const { tenantSlug: slugInAddress = "" } = useParams();
  const location = useLocation();
  const canonical = useCanonicalTenantSlug(slugInAddress);
  const authentication = useStoredAuthentication();
  const login = useLogin();
  const [endedSessionReason] = useState(() => authenticatedAccountStore.takeLogOutReason());
  const tenantSlug = canonical.tenantSlug;
  // The card already says why the organization cannot be used (`TenantAuthenticationShell`): said once.
  const refusalShownByTheCard = apiErrorCode(usePublicTenantBranding(tenantSlug).error) === "tenant_access_refused";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const loginErrorCode = login.error ? apiErrorCode(login.error) : null;
  // Moving between the three pages keeps what was typed (the email), but not the last page's refusal.
  useEffect(() => {
    login.reset();
    setFieldErrors({});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [portal]);
  const clearFieldError = (name: string) => setFieldErrors((current) => {
    if (!current[name]) return current;
    const next = { ...current };
    delete next[name];
    return next;
  });

  if (canonical.redirect) return <Navigate to={`${canonical.redirect}${location.search}`} replace />;
  if (authentication) return <Navigate to="/" replace />;

  function submit(event: FormEvent) {
    event.preventDefault();
    const form = event.currentTarget;
    const nextErrors: Record<string, string> = {};
    if (!email.trim()) nextErrors.email = t("validation.required");
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) nextErrors.email = t("validation.email");
    if (!password) nextErrors.password = t("validation.required");
    setFieldErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      requestAnimationFrame(() => form.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus());
      return;
    }
    login.mutate({ tenantSlug, portal, credentials: { email, password } });
  }

  const mismatch = loginErrorCode === "login_portal_mismatch"
    ? portalMismatchMessage(t, tenantSlug, apiErrorDetails(login.error).account_portal)
    : null;
  const tabs = portal === LoginPortal.TENANT_ADMIN ? undefined : (
    <nav className={styles.tabs} aria-label={t("tenantLogin.tabsLabel")}>
      <Link
        to={loginPageAddress(tenantSlug, LoginPortal.CUSTOMERS)}
        className={styles.tab}
        aria-current={portal === LoginPortal.CUSTOMERS ? "page" : undefined}
      >
        {t("tenantLogin.customerTab")}
      </Link>
      <Link
        to={loginPageAddress(tenantSlug, LoginPortal.EMPLOYEES)}
        className={styles.tab}
        aria-current={portal === LoginPortal.EMPLOYEES ? "page" : undefined}
      >
        {t("tenantLogin.employeeTab")}
      </Link>
    </nav>
  );

  return (
    <TenantAuthenticationShell
      tenantSlug={tenantSlug}
      title={t(TITLES[portal].title)}
      intro={t(TITLES[portal].intro)}
      tabs={tabs}
      onSubmit={submit}
    >
      {mismatch ? (
        <ErrorNotice
          message={mismatch.text}
          action={<Link to={mismatch.to} className={styles.noticeLink}>{mismatch.linkText}</Link>}
        />
      ) : login.error ? (
        !(refusalShownByTheCard && loginErrorCode === "tenant_access_refused") && (
          <ErrorNotice message={refusalMessage(t, apiErrorCode(login.error), apiErrorDetails(login.error))} />
        )
      ) : (
        endedSessionReason && !refusalShownByTheCard && (
          <ErrorNotice message={refusalMessage(t, "tenant_access_refused", endedSessionReason)} />
        )
      )}
      <TextInput
        label={t("login.email")}
        type="email"
        dir="ltr"
        placeholder={t("login.emailPlaceholder")}
        autoComplete="username"
        value={email}
        onChange={(value) => { setEmail(value); clearFieldError("email"); }}
        error={fieldErrors.email}
        required
      />
      <TextInput
        label={t("login.password")}
        type="password"
        revealAsText
        autoComplete="current-password"
        value={password}
        onChange={(value) => { setPassword(value); clearFieldError("password"); }}
        error={fieldErrors.password ?? (loginErrorCode === "login_refused" ? t("apiErrors.login_refused") : undefined)}
        required
        labelAction={
          <Link to={`/login/${tenantSlug}/password-reset`} state={{ portal }} className={styles.textLink}>
            {t("login.forgotPassword")}
          </Link>
        }
      />
      <Button type="submit" variant="primary" className={styles.submit} disabled={login.isPending}>
        {t("login.submit")}
      </Button>
      {portal === LoginPortal.CUSTOMERS && (
        <p className={styles.switchLine}>
          {t("login.noAccount")}{" "}
          <Link to={`/login/${tenantSlug}/register`} className={styles.textLink}>{t("tenantLogin.createCustomerAccount")}</Link>
        </p>
      )}
    </TenantAuthenticationShell>
  );
}
