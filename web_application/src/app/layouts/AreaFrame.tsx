import { PanelLeftClose, PanelLeftOpen, PanelRightClose, PanelRightOpen } from "lucide-react";
import { useCallback, useEffect, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Outlet, useLocation } from "react-router-dom";

import { IconSize } from "../../design-system/iconSize";
import { NARROW_SCREEN_QUERY, useMediaQuery } from "../../design-system/useMediaQuery";
import { AccountHeader, NAVIGATION_MENU_BUTTON_ID } from "./AccountHeader";
import { AreaIdentityProvider, type AreaIdentity } from "./areaIdentity";
import styles from "./Layouts.module.css";
import { NavigationDrawer } from "./NavigationDrawer";
import { useNavigationCollapsed } from "./useNavigationCollapsed";

/**
 * The frame every signed-in area shares (tenant workspace, customer portal, platform administration): header,
 * navigation, page. The layout gives who is signed in (`identity`); the header, account menu and drawer show it.
 * Wide screens: the navigation sits beside the page and folds to its icons (kept in this browser).
 * Phones: the ☰ button in the header opens it as a drawer, with the account actions at its bottom.
 */
export function AreaFrame({ navigationLinks, identity }: { navigationLinks: ReactNode; identity: AreaIdentity }) {
  const { t, i18n } = useTranslation();
  const isNarrow = useMediaQuery(NARROW_SCREEN_QUERY);
  const [collapsed, toggleCollapsed] = useNavigationCollapsed();
  const [drawerOpen, setDrawerOpen] = useState(false);
  const { pathname } = useLocation();

  const closeDrawer = useCallback(() => {
    setDrawerOpen(false);
    document.getElementById(NAVIGATION_MENU_BUTTON_ID)?.focus();
  }, []);

  useEffect(() => setDrawerOpen(false), [pathname, isNarrow]);

  const rightToLeft = i18n.dir() === "rtl";
  const FoldIcon = collapsed ? (rightToLeft ? PanelRightOpen : PanelLeftOpen) : rightToLeft ? PanelRightClose : PanelLeftClose;
  const foldLabel = collapsed ? t("layout.expandNavigation") : t("layout.collapseNavigation");

  return (
    <AreaIdentityProvider value={identity}>
      <div className={styles.frame}>
        <AccountHeader phoneNavigation={isNarrow ? { isOpen: drawerOpen, open: () => setDrawerOpen(true) } : undefined} />
        <div className={styles.body} data-navigation-collapsed={!isNarrow && collapsed}>
          {!isNarrow && (
            <nav className={styles.navigation} aria-label={t("layout.navigation")} data-collapsed={collapsed}>
              {navigationLinks}
              <div className={styles.navigationFooter}>
                <button
                  type="button"
                  className={`${styles.navigationLink} ${styles.collapseButton}`}
                  data-label={foldLabel}
                  aria-expanded={!collapsed}
                  onClick={toggleCollapsed}
                >
                  <FoldIcon size={IconSize.medium} aria-hidden="true" />
                  <span className={styles.navigationLabel}>{foldLabel}</span>
                </button>
              </div>
            </nav>
          )}
          <main className={styles.content}><Outlet /></main>
        </div>
        {isNarrow && drawerOpen && <NavigationDrawer onClose={closeDrawer}>{navigationLinks}</NavigationDrawer>}
      </div>
    </AreaIdentityProvider>
  );
}
