import { useEffect } from "react";
import { useTranslation } from "react-i18next";

import { useStoredAuthentication } from "../authentication/useStoredAuthentication";
import { rememberInterfaceLanguage } from "./i18nInitialization";

/**
 * After login, the interface follows the account's preferred language (FR-28, NFR-I3): at login, when `GET /me`
 * confirms the account, and when the profile saves another language. Before login the browser's choice stays.
 */
export function useAccountPreferredLanguage(): void {
  const { i18n } = useTranslation();
  const preferredLanguage = useStoredAuthentication()?.account.preferred_language;

  useEffect(() => {
    if (!preferredLanguage || i18n.language === preferredLanguage) return;
    rememberInterfaceLanguage(preferredLanguage);
    void i18n.changeLanguage(preferredLanguage);
  }, [preferredLanguage]); // only a change of the account's language, not each change of the interface language
}
