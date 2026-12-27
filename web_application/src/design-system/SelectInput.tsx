import { Fragment, useId } from "react";

import styles from "./TextInput.module.css";
import { useInterfaceLanguageValidity } from "./useInterfaceLanguageValidity";

interface SelectInputProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  /** Options with a `group` are shown under that group's heading (`optgroup`), in the order the groups first appear. */
  options: ReadonlyArray<{ value: string; label: string; group?: string }>;
  /** The empty choice ("all", "choose…"); without it one of the options is always chosen. */
  placeholder?: string;
  hint?: string;
  /** With a placeholder: the form cannot be sent while the empty choice is selected. */
  required?: boolean;
}

export function SelectInput({ label, value, onChange, options, placeholder, hint, required }: SelectInputProps) {
  const id = useId();
  const hintId = `${id}-hint`;
  const validity = useInterfaceLanguageValidity(value);
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>{label}</label>
      <select
        id={id}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className={styles.control}
        aria-describedby={hint ? hintId : undefined}
        required={required}
        ref={validity.ref}
        onInvalid={validity.onInvalid}
      >
        {placeholder !== undefined && <option value="">{placeholder}</option>}
        {groupsOf(options).map(({ group, members }, index) => {
          const rendered = members.map((option) => <option key={option.value} value={option.value}>{option.label}</option>);
          return group === undefined
            ? <Fragment key={`ungrouped-${index}`}>{rendered}</Fragment>
            : <optgroup key={group} label={group}>{rendered}</optgroup>;
        })}
      </select>
      {hint && <span id={hintId} className={styles.hint}>{hint}</span>}
    </div>
  );
}

function groupsOf<Option extends { group?: string }>(options: ReadonlyArray<Option>) {
  const groups: Array<{ group: string | undefined; members: Option[] }> = [];
  for (const option of options) {
    const last = groups.at(-1);
    const existing = option.group === undefined ? (last?.group === undefined ? last : undefined)
      : groups.find((item) => item.group === option.group);
    if (existing) existing.members.push(option);
    else groups.push({ group: option.group, members: [option] });
  }
  return groups;
}
