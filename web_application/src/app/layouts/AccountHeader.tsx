import { Menu, MessageSquareWarning } from "lucide-react";
import { useTranslation } from "react-i18next";

import { IconButton } from "../../design-system/IconButton";
import { IconSize } from "../../design-system/iconSize";
import { AccountMenu } from "./AccountMenu";
import { useAreaIdentity } from "./areaIdentity";
import styles from "./Layouts.module.css";
import { NAVIGATION_DRAWER_ID } from "./NavigationDrawer";

export const NAVIGATION_MENU_BUTTON_ID = "navigation-menu-button";

interface AccountHeaderProps {
  /** Phones: the ☰ button that opens the navigation drawer. The account actions are then in the drawer, not here. */
  phoneNavigation?: { isOpen: boolean; open: () => void };
}

/**
 * The header every area shares: the platform and the area (the organization, with the same name as on its login
 * page; or the platform administration).
 * Wide screens: the account menu at its end (theme, language, log-out). Phones: ☰ at its start instead.
 */
export function AccountHeader({ phoneNavigation }: AccountHeaderProps) {
  const { t } = useTranslation();
  const identity = useAreaIdentity();

  return (
    <header className={styles.header}>
      {phoneNavigation && (
        <IconButton
          id={NAVIGATION_MENU_BUTTON_ID}
          icon={Menu}
          label={t("layout.openNavigation")}
          aria-expanded={phoneNavigation.isOpen}
          aria-controls={NAVIGATION_DRAWER_ID}
          onClick={phoneNavigation.open}
        />
      )}
      {identity?.areaLogoUrl ? (
        <img className={styles.tenantLogo} src={identity.areaLogoUrl} alt="" />
      ) : (
        <MessageSquareWarning className={styles.brandMark} size={IconSize.medium} aria-hidden="true" />
      )}
      <strong className={styles.appName}>{t("layout.appName")}</strong>
      <span className={styles.tenant}>
        <span className={styles.tenantName}>{identity?.areaName}</span>
      </span>
      <span className={styles.spacer} />
      {!phoneNavigation && <AccountMenu />}
    </header>
  );
}
