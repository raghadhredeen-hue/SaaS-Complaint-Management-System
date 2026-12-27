import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";

import { Button } from "../../design-system/Button";
import { TextInput } from "../../design-system/TextInput";
import { TenantAuthenticationShell } from "../components/TenantAuthenticationShell";
import styles from "../components/TenantAuthenticationShell.module.css";
import { loginPageAddress } from "../loginPortals";
import { tenantSlugFromAddress } from "../tenantSlugFromAddress";
import { useStoredAuthentication } from "../useStoredAuthentication";

/**
 * `/login`: the way to an organization's own login page. On an organization's own address (its subdomain), and from
 * the links already sent (`/login?tenant=…`), it goes straight there; otherwise it asks for the organization's name as
 * in its link. An organization not on the platform yet registers itself (FR-01).
 */
export function OrganizationEntryPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const authentication = useStoredAuthentication();
  const knownTenant = tenantSlugFromAddress() ?? searchParams.get("tenant");
  const [tenantSlug, setTenantSlug] = useState("");
  const [error, setError] = useState<string | undefined>();

  if (authentication) return <Navigate to="/" replace />;
  if (knownTenant) return <Navigate to={loginPageAddress(knownTenant.trim().toLowerCase())} replace />;

  function submit(event: FormEvent) {
    event.preventDefault();
    const form = event.currentTarget as HTMLFormElement;
    const slug = tenantSlug.trim().toLowerCase();
    if (!slug) {
      setError(t("validation.required"));
      requestAnimationFrame(() => form.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus());
      return;
    }
    navigate(loginPageAddress(slug));
  }

  return (
    <TenantAuthenticationShell tenantSlug={null} title={t("tenantLogin.entryTitle")} intro={t("tenantLogin.entryIntro")} onSubmit={submit}>
      <TextInput
        label={t("tenantLogin.organizationName")}
        hint={t("tenantLogin.organizationNameHint")}
        dir="ltr"
        autoComplete="organization"
        value={tenantSlug}
        onChange={(value) => { setTenantSlug(value); setError(undefined); }}
        error={error}
        required
      />
      <Button type="submit" variant="primary" className={styles.submit}>{t("tenantLogin.continue")}</Button>
      <p className={styles.switchLine}>
        {t("login.registerOrganizationQuestion")}{" "}
        <Link to="/register-organization" className={styles.textLink}>{t("login.registerOrganization")}</Link>
      </p>
    </TenantAuthenticationShell>
  );
}
