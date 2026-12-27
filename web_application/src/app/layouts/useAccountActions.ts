import { Languages, LogOut, Moon, Sun, UserRound, type LucideIcon } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";

import { AccountType } from "../../api-client/generated";
import { authenticatedAccountStore } from "../../authentication/authenticatedAccountStore";
import { useStoredAuthentication } from "../../authentication/useStoredAuthentication";
import { platformSessionStore } from "../../features/platform-administration/platformSessionStore";
import { useLanguageSwitch } from "../../localization/useLanguageSwitch";
import { useTheme } from "../../theme/useTheme";

export interface AccountAction {
  id: "profile" | "theme" | "language" | "logOut";
  icon: LucideIcon;
  label: string;
  /** The language the label is written in, when it is not the interface language ("English" / "العربية"). */
  lang?: string;
  onSelect: () => void;
}

/** Where "My profile" is: inside the customer area for customers, inside the workspace for staff. */
export const PROFILE_PATH = { customer: "/my-profile", staff: "/workspace/profile" } as const;

/**
 * The account actions after login: my profile, the dark or light theme, the other language, log-out.
 * One list, shown by the account menu on wide screens and at the bottom of the navigation drawer on phones
 * (both read it from the area's identity, `areaIdentity.tsx`).
 */
export function useAccountActions(): AccountAction[] {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const accountType = useStoredAuthentication()?.account.account_type;
  const [themeAction, languageAction] = useThemeAndLanguageActions();
  const profilePath = accountType === AccountType.CUSTOMER ? PROFILE_PATH.customer : PROFILE_PATH.staff;
  return [
    { id: "profile", icon: UserRound, label: t("layout.myProfile"), onSelect: () => navigate(profilePath) },
    themeAction,
    languageAction,
    { id: "logOut", icon: LogOut, label: t("layout.logOut"), onSelect: () => authenticatedAccountStore.logOut() },
  ];
}

/** The super admin's actions (FR-01): the same, without a profile; log-out ends the platform session. */
export function usePlatformAccountActions(): AccountAction[] {
  const { t } = useTranslation();
  const [themeAction, languageAction] = useThemeAndLanguageActions();
  return [
    themeAction,
    languageAction,
    { id: "logOut", icon: LogOut, label: t("layout.logOut"), onSelect: () => platformSessionStore.logOut() },
  ];
}

function useThemeAndLanguageActions(): [AccountAction, AccountAction] {
  const { t } = useTranslation();
  const { theme, toggleTheme } = useTheme();
  const { nextLanguage, nextLanguageName, switchLanguage } = useLanguageSwitch();
  return [
    {
      id: "theme",
      icon: theme === "dark" ? Sun : Moon,
      label: theme === "dark" ? t("layout.lightTheme") : t("layout.darkTheme"),
      onSelect: toggleTheme,
    },
    { id: "language", icon: Languages, label: nextLanguageName, lang: nextLanguage, onSelect: switchLanguage },
  ];
}
