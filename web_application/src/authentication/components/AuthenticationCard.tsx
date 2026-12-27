import { Building2, MessageSquareWarning } from "lucide-react";
import type { FormEvent, ReactNode } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode, apiErrorDetails } from "../../api-client/apiErrorCode";
import { ErrorNotice } from "../../design-system/ErrorNotice";
import { IconSize } from "../../design-system/iconSize";
import { LanguageSwitch } from "../../localization/LanguageSwitch";
import { useTenantBrandColors } from "../../tenant-branding/applyTenantBrandingToCssVariables";
import { localizedOrganizationName, usePublicTenantBranding } from "../../tenant-branding/usePublicTenantBranding";
import { ThemeSwitch } from "../../theme/ThemeSwitch";
import { refusalMessage } from "../tenantRefusalMessage";
import { tenantSlugFromAddress } from "../tenantSlugFromAddress";
import styles from "./AuthenticationCard.module.css";

interface AuthenticationCardProps {
  title: string;
  intro: string;
  onSubmit: (event: FormEvent) => void;
  children: ReactNode;
}

/**
 * Every page before login (log in, customer registration, password recovery), filling the screen: two halves on wide
 * screens, the whole phone screen on phones. On an organization's address, the banner shows
 * the organization's logo and name under the platform name; elsewhere (the platform's own address, local development)
 * the platform icon and its tagline. An address of no registered organization says so before anyone types, and so
 * does the address of an organization waiting for approval or suspended (FR-01), with its own message.
 */
export function AuthenticationCard({ title, intro, onSubmit, children }: AuthenticationCardProps) {
  const { t, i18n } = useTranslation();
  const branding = usePublicTenantBranding(tenantSlugFromAddress());
  const organizationName = localizedOrganizationName(branding.data, i18n.language);
  const brandingErrorCode = branding.error ? apiErrorCode(branding.error) : null;
  useTenantBrandColors(branding.data?.brand_color); // FR-04: its colour on its own address

  return (
    <main className={styles.page}>
      <form className={styles.card} onSubmit={onSubmit} noValidate>
        <header className={styles.platformBanner}>
          {branding.data?.logo_url ? (
            <span className={styles.organizationLogo}>
              <img src={branding.data.logo_url} alt={t("login.organizationLogo", { organization: organizationName })} />
            </span>
          ) : (
            <span className={styles.platformIcon}>
              <MessageSquareWarning aria-hidden="true" />
            </span>
          )}
          <p className={styles.platformName}>{t("layout.appName")}</p>
          {organizationName ? (
            <p className={styles.organizationName}>
              <Building2 size={IconSize.small} aria-hidden="true" />
              <span>{organizationName}</span>
            </p>
          ) : (
            <p className={styles.platformTagline}>{t("login.tagline")}</p>
          )}
        </header>
        <div className={styles.body}>
          <div>
            <h1 className={styles.title}>{title}</h1>
            <p className={styles.intro}>{intro}</p>
          </div>
          {brandingErrorCode && (
            <ErrorNotice
              message={
                brandingErrorCode === "tenant_not_found"
                  ? t("login.unknownOrganizationAddress")
                  : refusalMessage(t, brandingErrorCode, apiErrorDetails(branding.error))
              }
            />
          )}
          {children}
        </div>
        <footer className={styles.preferences}>
          <LanguageSwitch />
          <span className={styles.separator} aria-hidden="true" />
          <ThemeSwitch />
        </footer>
      </form>
    </main>
  );
}
