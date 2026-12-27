import { MessageSquareWarning, Moon, Sun } from "lucide-react";
import type { FormEvent, ReactNode } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode, apiErrorDetails } from "../../api-client/apiErrorCode";
import { Button } from "../../design-system/Button";
import { ErrorNotice } from "../../design-system/ErrorNotice";
import { IconButton } from "../../design-system/IconButton";
import { useLanguageSwitch } from "../../localization/useLanguageSwitch";
import { useTenantBrandColors } from "../../tenant-branding/applyTenantBrandingToCssVariables";
import { localizedOrganizationName, usePublicTenantBranding } from "../../tenant-branding/usePublicTenantBranding";
import { useTheme } from "../../theme/useTheme";
import { refusalMessage } from "../tenantRefusalMessage";
import styles from "./TenantAuthenticationShell.module.css";

interface TenantAuthenticationShellProps {
  /** The organization of the page; null on `/login`, which asks for it (the platform's name stands in its place). */
  tenantSlug: string | null;
  title: string;
  intro: string;
  /** The customers / employees tabs, above the card's body. */
  tabs?: ReactNode;
  onSubmit?: (event: FormEvent) => void;
  children: ReactNode;
}

/**
 * The organization's pages before login (log in, customer registration, password recovery), by link: a top bar with
 * the organization's logo and name and the language and light/dark buttons, a card in the middle, and "Complaint
 * System" under it. An address of no registered organization, or of one waiting for approval or suspended (FR-01),
 * says so in the card instead of the form. The platform administrator's pages keep `AuthenticationCard`.
 */
export function TenantAuthenticationShell({ tenantSlug, title, intro, tabs, onSubmit, children }: TenantAuthenticationShellProps) {
  const { t, i18n } = useTranslation();
  const { nextLanguage, nextLanguageName, switchLanguage } = useLanguageSwitch();
  const branding = usePublicTenantBranding(tenantSlug);
  const organizationName = localizedOrganizationName(branding.data, i18n.language) ?? tenantSlug ?? undefined;
  const brandingErrorCode = branding.error ? apiErrorCode(branding.error) : null;
  // No organization yet (`/login`), or none at this address: the platform's name stands in the top bar.
  const showsPlatform = tenantSlug === null || brandingErrorCode === "tenant_not_found";
  const { theme, toggleTheme } = useTheme();
  useTenantBrandColors(branding.data?.brand_color); // FR-04: its colour on its own pages

  return (
    <div className={styles.page}>
      <header className={styles.topBar}>
        <div className={styles.organization}>
          {showsPlatform ? (
            <span className={`${styles.logo} ${styles.platformLogo}`}><MessageSquareWarning aria-hidden="true" /></span>
          ) : branding.data?.logo_url ? (
            <span className={styles.logo}>
              <img src={branding.data.logo_url} alt={t("login.organizationLogo", { organization: organizationName })} />
            </span>
          ) : (
            <span className={styles.logo} aria-hidden="true">{organizationName?.trim().charAt(0).toUpperCase()}</span>
          )}
          <p className={styles.organizationName}>{showsPlatform ? t("layout.appName") : organizationName}</p>
        </div>
        <div className={styles.preferences}>
          <Button variant="secondary" onClick={switchLanguage} lang={nextLanguage} className={styles.languageButton}>
            {nextLanguageName}
          </Button>
          <IconButton
            variant="secondary"
            icon={theme === "dark" ? Sun : Moon}
            label={theme === "dark" ? t("layout.switchToLightTheme") : t("layout.switchToDarkTheme")}
            onClick={toggleTheme}
            className={styles.themeButton}
          />
        </div>
      </header>
      <main className={styles.main}>
        <form className={styles.card} onSubmit={onSubmit} noValidate>
          {!brandingErrorCode && tabs}
          <div className={styles.body}>
            <div>
              <h1 className={styles.title}>{title}</h1>
              <p className={styles.intro}>{intro}</p>
            </div>
            {brandingErrorCode ? (
              <ErrorNotice
                message={
                  brandingErrorCode === "tenant_not_found"
                    ? t("login.unknownOrganizationAddress")
                    : refusalMessage(t, brandingErrorCode, apiErrorDetails(branding.error))
                }
              />
            ) : (
              children
            )}
          </div>
        </form>
        {!showsPlatform && (
          <p className={styles.platformLine}>
            <MessageSquareWarning aria-hidden="true" />
            <span>{t("layout.appName")}</span>
          </p>
        )}
      </main>
    </div>
  );
}
