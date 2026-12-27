/**
 * The name of a tenant entry (priority level, department) in the interface language (FR-28).
 * Names are tenant data with an Arabic and an English version, not ui-text.
 */
export function localizedName(entry: { name_ar: string; name_en: string }, language: string): string {
  return language.startsWith("ar") ? entry.name_ar : entry.name_en;
}
