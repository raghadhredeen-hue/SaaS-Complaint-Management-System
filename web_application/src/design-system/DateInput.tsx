import { useId } from "react";
import { useTranslation } from "react-i18next";

import styles from "./TextInput.module.css";

interface DateInputProps {
  label: string;
  /** A day as YYYY-MM-DD, or "" for none. */
  value: string;
  onChange: (value: string) => void;
  min?: string;
  max?: string;
  required?: boolean;
  /** Shows "(optional)" after the label, like `TextInput`. */
  optional?: boolean;
}

/** A labelled day picker (the browser's own calendar), in the field style of the app. */
export function DateInput({ label, value, onChange, min, max, required, optional }: DateInputProps) {
  const { t } = useTranslation();
  const id = useId();
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>
        {label}
        {optional && <span className={styles.optional}> {t("textInput.optional")}</span>}
      </label>
      <input
        id={id}
        type="date"
        value={value}
        min={min}
        max={max}
        required={required}
        onChange={(event) => onChange(event.target.value)}
        className={styles.control}
      />
    </div>
  );
}
