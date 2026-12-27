import { ChevronDown, ChevronUp, CircleUserRound } from "lucide-react";
import { useEffect, useId, useRef, useState, type KeyboardEvent as ReactKeyboardEvent } from "react";
import { useTranslation } from "react-i18next";

import { IconSize } from "../../design-system/iconSize";
import styles from "./AccountMenu.module.css";
import { useAreaIdentity } from "./areaIdentity";

/**
 * Wide screens: the account button at the end of the header and its menu, with who is signed in and the
 * account actions (`useAccountActions`: theme, language, log-out). On phones the same actions are at the
 * bottom of the navigation drawer instead. Keyboard: the arrows move between items, Escape closes.
 */
export function AccountMenu() {
  const { t } = useTranslation();
  const identity = useAreaIdentity();
  const actions = identity?.actions ?? [];
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const menuId = useId();

  useEffect(() => {
    if (!open) return;
    containerRef.current?.querySelector<HTMLElement>('[role="menuitem"]')?.focus();
    function closeOnOutsidePress(event: PointerEvent) {
      if (!containerRef.current?.contains(event.target as Node)) setOpen(false);
    }
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key !== "Escape") return;
      setOpen(false);
      buttonRef.current?.focus();
    }
    document.addEventListener("pointerdown", closeOnOutsidePress);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeOnOutsidePress);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [open]);

  function moveBetweenItems(event: ReactKeyboardEvent<HTMLDivElement>) {
    const items = [...event.currentTarget.querySelectorAll<HTMLElement>('[role="menuitem"]')];
    const current = items.indexOf(document.activeElement as HTMLElement);
    const next = { ArrowDown: current + 1, ArrowUp: current - 1, Home: 0, End: items.length - 1 }[event.key];
    if (next === undefined) return;
    event.preventDefault();
    items[(next + items.length) % items.length]?.focus();
  }

  function choose(action: () => void) {
    setOpen(false);
    buttonRef.current?.focus();
    action();
  }

  if (!identity?.accountName) return null;
  return (
    <div className={styles.accountMenu} ref={containerRef}>
      <button
        ref={buttonRef}
        type="button"
        className={styles.accountButton}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? menuId : undefined}
        aria-label={t("layout.accountMenu", { name: identity.accountName })}
        onClick={() => setOpen((isOpen) => !isOpen)}
      >
        <CircleUserRound size={IconSize.medium} aria-hidden="true" />
        <span className={styles.accountName}>{identity.accountName}</span>
        {open ? <ChevronUp size={IconSize.small} aria-hidden="true" /> : <ChevronDown size={IconSize.small} aria-hidden="true" />}
      </button>
      {open && (
        <div id={menuId} role="menu" aria-label={t("layout.accountMenu", { name: identity.accountName })} className={styles.menu} onKeyDown={moveBetweenItems}>
          <div className={styles.identity}>
            <strong>{identity.accountName}</strong>
            <small>{identity.accountRole}</small>
          </div>
          {actions.map(({ id, icon: Icon, label, lang, onSelect }) => (
            <button
              key={id}
              type="button"
              role="menuitem"
              className={id === "logOut" ? `${styles.item} ${styles.logOut}` : styles.item}
              onClick={() => choose(onSelect)}
            >
              <Icon size={IconSize.medium} aria-hidden="true" />
              <span lang={lang}>{label}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
