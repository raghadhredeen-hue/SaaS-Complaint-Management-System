import { useTranslation } from "react-i18next";

import { ComplaintFormFieldType, type ComplaintFormFieldResponse } from "../api-client/generated";
import { DateInput } from "../design-system/DateInput";
import { TextInput } from "../design-system/TextInput";
import { formFieldLabel } from "./formFieldLabel";

/** The longest text answer the server keeps (MAXIMUM_TEXT_ANSWER_LENGTH in complaint_form_version.py). */
export const TEXT_ANSWER_MAXIMUM_LENGTH = 500;

interface FormRendererProps {
  fields: ComplaintFormFieldResponse[];
  /** The answers as typed, by field key ("" for none). */
  values: Record<string, string>;
  onChange: (key: string, value: string) => void;
}

/**
 * The fields of the published complaint form (FR-09), after the title and the description, in the form's order.
 * The browser asks for a required field before sending; the server checks every answer again by its type.
 */
export function FormRenderer({ fields, values, onChange }: FormRendererProps) {
  const { i18n } = useTranslation();
  return (
    <>
      {fields.map((field) => {
        const label = formFieldLabel(field, i18n.language);
        const value = values[field.key] ?? "";
        const change = (next: string) => onChange(field.key, next);
        switch (field.field_type) {
          case ComplaintFormFieldType.DATE:
            return <DateInput key={field.key} label={label} value={value} onChange={change} required={field.is_required} optional={!field.is_required} />;
          case ComplaintFormFieldType.NUMBER:
            return <TextInput key={field.key} label={label} value={value} onChange={change} inputMode="decimal" dir="ltr" required={field.is_required} optional={!field.is_required} />;
          default:
            return <TextInput key={field.key} label={label} value={value} onChange={change} maxLength={TEXT_ANSWER_MAXIMUM_LENGTH} required={field.is_required} optional={!field.is_required} />;
        }
      })}
    </>
  );
}
