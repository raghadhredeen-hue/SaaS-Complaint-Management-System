import { MessageSquareWarning, X } from "lucide-react";
import { useEffect, useRef, type KeyboardEvent as ReactKeyboardEvent, type ReactNode } from "react";
import { useTranslation } from "react-i18next";

import { IconButton } from "../../design-system/IconButton";
import { IconSize } from "../../design-system/iconSize";
import { useAreaIdentity } from "./areaIdentity";
import styles from "./Layouts.module.css";

export const NAVIGATION_DRAWER_ID = "navigation-drawer";

/**
 * The navigation on phones: a drawer over the page, with the area (organization) and the account on top, the links,
 * and the account actions at the bottom (dark or light theme, the other language, log-out; `useAccountActions`).
 * It closes with its × button, a tap outside, Escape, or when a link is chosen (`AreaFrame`); the theme and
 * language leave it open, so the change is seen at once. While it is open the page behind does not scroll
 * and Tab stays inside it.
 */
export function NavigationDrawer({ onClose, children }: { onClose: () => void; children: ReactNode }) {
  const { t } = useTranslation();
  const identity = useAreaIdentity();
  const organizationName = identity?.areaName;
  const accountName = identity?.accountName;
  const accountActions = identity?.actions ?? [];
  const drawerRef = useRef<HTMLElement>(null);

  useEffect(() => {
    drawerRef.current?.querySelector<HTMLElement>("button, a")?.focus();
    const pageOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("keydown", closeOnEscape);
      document.body.style.overflow = pageOverflow;
    };
  }, [onClose]);

  function keepTabInside(event: ReactKeyboardEvent<HTMLElement>) {
    if (event.key !== "Tab" || !drawerRef.current) return;
    const focusable = [...drawerRef.current.querySelectorAll<HTMLElement>("button, a")];
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last?.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first?.focus();
    }
  }

  return (
    <>
      <div className={styles.drawerOverlay} onClick={onClose} aria-hidden="true" />
      <nav
        id={NAVIGATION_DRAWER_ID}
        ref={drawerRef}
        className={styles.drawer}
        role="dialog"
        aria-modal="true"
        aria-label={t("layout.navigation")}
        onKeyDown={keepTabInside}
      >
        <div className={styles.drawerTop}>
          {identity?.areaLogoUrl ? (
            <img className={styles.tenantLogo} src={identity.areaLogoUrl} alt="" />
          ) : (
            <MessageSquareWarning size={IconSize.medium} aria-hidden="true" />
          )}
          <div className={styles.drawerTitle}>
            <strong>{organizationName}</strong>
            <small>{accountName}</small>
          </div>
          <IconButton icon={X} label={t("layout.closeNavigation")} onClick={onClose} />
        </div>
        {children}
        <div className={styles.drawerFooter}>
          {accountActions.map(({ id, icon: Icon, label, lang, onSelect }) => (
            <button key={id} type="button" className={styles.navigationLink} onClick={onSelect}>
              <Icon size={IconSize.medium} aria-hidden="true" />
              <span lang={lang}>{label}</span>
            </button>
          ))}
        </div>
      </nav>
    </>
  );
}
