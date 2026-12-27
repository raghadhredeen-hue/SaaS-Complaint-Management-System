import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import ar from "./ui-text/ar.json";
import en from "./ui-text/en.json";

/**
 * Interface text in Arabic and English (FR-28). Arabic is the default; the
 * choice is kept per browser until the account's preferred language arrives
 * from the server after log-in.
 */
const LANGUAGE_STORAGE_KEY = "complaint-management.interface-language";

function storedLanguage(): string {
  try {
    return window.localStorage.getItem(LANGUAGE_STORAGE_KEY) ?? "ar";
  } catch {
    return "ar";
  }
}

export function rememberInterfaceLanguage(language: string): void {
  try {
    window.localStorage.setItem(LANGUAGE_STORAGE_KEY, language);
  } catch {
    // The choice then lasts until the page closes.
  }
}

void i18n.use(initReactI18next).init({
  resources: { ar: { translation: ar }, en: { translation: en } },
  lng: storedLanguage(),
  fallbackLng: "ar",
  interpolation: { escapeValue: false }, // React escapes
});

export { i18n };
