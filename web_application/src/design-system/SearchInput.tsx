import { Search, X } from "lucide-react";
import { useEffect, useId, useRef } from "react";
import { useTranslation } from "react-i18next";

import { IconSize } from "./iconSize";
import styles from "./TextInput.module.css";

interface SearchInputProps {
  /** Read by screen readers and shown as the placeholder. */
  label: string;
  value: string;
  onChange: (value: string) => void;
  maxLength?: number;
  /** Pressing "/" anywhere outside a field moves to this field (one search field per page). */
  focusShortcut?: boolean;
}

function isTypingTarget(target: EventTarget | null): boolean {
  return target instanceof HTMLElement && (target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName));
}

/**
 * A search field with its icon inside, at the start of the field in both directions, and a clear button
 * at its end once something is typed. With `focusShortcut`, an empty field shows the "/" key on wide screens.
 */
export function SearchInput({ label, value, onChange, maxLength, focusShortcut = false }: SearchInputProps) {
  const { t } = useTranslation();
  const id = useId();
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!focusShortcut) return;
    function focusOnSlash(event: KeyboardEvent) {
      if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey || isTypingTarget(event.target)) return;
      event.preventDefault();
      inputRef.current?.focus();
    }
    document.addEventListener("keydown", focusOnSlash);
    return () => document.removeEventListener("keydown", focusOnSlash);
  }, [focusShortcut]);

  return (
    <div className={styles.iconFrame}>
      <label htmlFor={id} className="visually-hidden">{label}</label>
      <Search size={IconSize.small} className={styles.controlIcon} aria-hidden="true" />
      <input
        ref={inputRef}
        id={id}
        type="search"
        value={value}
        placeholder={label}
        maxLength={maxLength}
        aria-keyshortcuts={focusShortcut ? "/" : undefined}
        onChange={(event) => onChange(event.target.value)}
        className={`${styles.control} ${styles.controlWithIcon} ${styles.controlWithAction} ${styles.searchControl}`}
      />
      {value ? (
        <button
          type="button"
          className={styles.controlAction}
          aria-label={t("textInput.clearSearch")}
          title={t("textInput.clearSearch")}
          onClick={() => {
            onChange("");
            inputRef.current?.focus();
          }}
        >
          <X size={IconSize.small} aria-hidden="true" />
        </button>
      ) : (
        focusShortcut && <kbd className={styles.shortcutKey} aria-hidden="true">/</kbd>
      )}
    </div>
  );
}
