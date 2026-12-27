import { useEffect } from "react";
import { useTranslation } from "react-i18next";

/** `<html lang="ar" dir="rtl">` or `<html lang="en" dir="ltr">`, following the interface language (FR-28). */
export function useDocumentDirection(): void {
  const { i18n } = useTranslation();
  useEffect(() => {
    const language = i18n.language.startsWith("ar") ? "ar" : "en";
    document.documentElement.lang = language;
    document.documentElement.dir = language === "ar" ? "rtl" : "ltr";
  }, [i18n.language]);
}
