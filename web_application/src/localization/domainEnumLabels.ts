import { useTranslation } from "react-i18next";

import arabicLabels from "../../../domain-enum-labels/ar.json";
import englishLabels from "../../../domain-enum-labels/en.json";

/**
 * Labels of the fixed values (statuses, routing and priority states, account types),
 * read from `domain-enum-labels`: the same files the notification emails use,
 * so a screen and an email always name a status with the same words.
 */
type DomainEnumLabels = typeof arabicLabels;
export type DomainEnumKey = keyof DomainEnumLabels;

export function useDomainEnumLabels() {
  const { i18n } = useTranslation();
  const labels: DomainEnumLabels = i18n.language.startsWith("ar") ? arabicLabels : englishLabels;
  return (enumKey: DomainEnumKey, value: string): string =>
    (labels[enumKey] as Record<string, string>)[value] ?? value;
}
