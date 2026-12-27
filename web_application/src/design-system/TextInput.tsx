import { Eye, EyeOff, type LucideIcon } from "lucide-react";
import { useId, useState, type HTMLAttributes, type ReactNode } from "react";
import { useTranslation } from "react-i18next";

import { IconSize } from "./iconSize";
import styles from "./TextInput.module.css";
import { useInterfaceLanguageValidity } from "./useInterfaceLanguageValidity";

interface TextInputProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  hint?: string;
  maxLength?: number;
  required?: boolean;
  multiline?: boolean;
  type?: "text" | "email" | "password";
  inputMode?: HTMLAttributes<HTMLInputElement>["inputMode"];
  autoComplete?: string;
  /** "ltr" for values that are always written left to right (an email, a phone number), also on an Arabic page.
   *  Only the value takes it: the label, icon and buttons stay where the page's other fields have them. */
  dir?: "ltr";
  /** An icon inside the field, at its start (single-line fields only). */
  icon?: LucideIcon;
  placeholder?: string;
  minLength?: number;
  /** A link at the end of the label row (for example "Forgot your password?"). */
  labelAction?: ReactNode;
  /** Shows "(optional)" after the label, for a field the form can be sent without. */
  optional?: boolean;
  /** Shown but not changeable (the login email on the profile page). */
  readOnly?: boolean;
  /** A form-specific error shown beside the field and announced to assistive technology. */
  error?: string;
  /** A password field's show/hide button as the words «إظهار» / «إخفاء» instead of the eye (the organization's login pages). */
  revealAsText?: boolean;
}

/**
 * A labelled text field; with `multiline`, a text area. Shows the remaining characters when limited.
 * A password field always has a button that shows or hides what was typed.
 */
export function TextInput({
  label, value, onChange, hint, maxLength, required, multiline, type = "text", inputMode, autoComplete, dir, icon: Icon, placeholder,
  minLength, labelAction, optional, readOnly,
  error, revealAsText,
}: TextInputProps) {
  const { t } = useTranslation();
  const id = useId();
  const hintId = `${id}-hint`;
  const errorId = `${id}-error`;
  const [isPasswordShown, setIsPasswordShown] = useState(false);
  const isPassword = type === "password";
  const validity = useInterfaceLanguageValidity(value);
  const shared = {
    id,
    ref: validity.ref,
    onInvalid: validity.onInvalid,
    value,
    maxLength,
    minLength,
    required,
    readOnly,
    dir,
    placeholder,
    "aria-invalid": error ? true : undefined,
    "aria-describedby": [hint ? hintId : null, error ? errorId : null].filter(Boolean).join(" ") || undefined,
  };

  return (
    <div className={styles.field}>
      {labelAction ? (
        <div className={styles.labelRow}>
          <label htmlFor={id} className={styles.label}>{label}</label>
          {labelAction}
        </div>
      ) : (
        <label htmlFor={id} className={styles.label}>
          {label}
          {optional && <span className={styles.optional}> {t("textInput.optional")}</span>}
        </label>
      )}
      {multiline ? (
        <textarea {...shared} rows={4} className={styles.control} onChange={(event) => onChange(event.target.value)} />
      ) : (
        <div className={styles.iconFrame}>
          {Icon && <Icon size={IconSize.small} className={styles.controlIcon} aria-hidden="true" />}
          <input
            {...shared}
            type={isPassword && isPasswordShown ? "text" : type}
            inputMode={inputMode}
            autoComplete={autoComplete}
            className={[
              styles.control, Icon && styles.controlWithIcon, isPassword && (revealAsText ? styles.controlWithTextAction : styles.controlWithAction),
            ].filter(Boolean).join(" ")}
            onChange={(event) => onChange(event.target.value)}
          />
          {isPassword && (
            <button
              type="button"
              className={revealAsText ? styles.controlTextAction : styles.controlAction}
              aria-label={isPasswordShown ? t("textInput.hidePassword") : t("textInput.showPassword")}
              title={isPasswordShown ? t("textInput.hidePassword") : t("textInput.showPassword")}
              aria-pressed={isPasswordShown}
              onClick={() => setIsPasswordShown((shown) => !shown)}
            >
              {revealAsText
                ? (isPasswordShown ? t("textInput.hide") : t("textInput.show"))
                : isPasswordShown ? <EyeOff size={IconSize.small} aria-hidden="true" /> : <Eye size={IconSize.small} aria-hidden="true" />}
            </button>
          )}
        </div>
      )}
      {(hint || maxLength) && (
        <span id={hintId} className={styles.hint}>
          {hint}
          {maxLength ? ` (${value.length}/${maxLength})` : ""}
        </span>
      )}
      {error && <span id={errorId} className={styles.error} role="alert">{error}</span>}
    </div>
  );
}
