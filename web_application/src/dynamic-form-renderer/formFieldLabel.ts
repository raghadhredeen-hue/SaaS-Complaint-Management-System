/** A form field's label in the interface language (FR-09: every field has an Arabic and an English label). */
export function formFieldLabel(field: { label_ar: string; label_en: string }, language: string): string {
  return language.startsWith("ar") ? field.label_ar : field.label_en;
}
