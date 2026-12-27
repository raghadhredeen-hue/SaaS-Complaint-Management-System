import { useTranslation } from "react-i18next";

import { AuthenticationService, InterfaceLanguage } from "../api-client/generated";
import { authenticatedAccountStore } from "../authentication/authenticatedAccountStore";
import { rememberInterfaceLanguage } from "./i18nInitialization";

/**
 * Switching between Arabic and English (FR-28), shared by the login page switch and the account menu.
 * `nextLanguageName` is the other language, written in that language ("English" / "العربية").
 * After login the choice is also saved as the account's preferred language (`PATCH /me`), so the next login
 * and the emails use it; the interface changes at once, without waiting for the answer.
 */
export function useLanguageSwitch() {
  const { t, i18n } = useTranslation();
  const nextLanguage = i18n.language.startsWith("ar") ? InterfaceLanguage.EN : InterfaceLanguage.AR;
  return {
    nextLanguage,
    nextLanguageName: t("layout.switchLanguage"),
    switchLanguage: () => {
      rememberInterfaceLanguage(nextLanguage);
      void i18n.changeLanguage(nextLanguage);
      if (authenticatedAccountStore.current()) {
        AuthenticationService.reviseOwnProfile({ requestBody: { preferred_language: nextLanguage } })
          .then((account) => authenticatedAccountStore.refreshAccount(account))
          .catch(() => undefined); // the interface already changed; the account keeps its language until the next switch
      }
    },
  };
}
