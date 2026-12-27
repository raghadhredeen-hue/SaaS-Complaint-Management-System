import { Moon, Sun } from "lucide-react";
import { useTranslation } from "react-i18next";

import { IconButton } from "../design-system/IconButton";
import { useTheme } from "./useTheme";

/** Switches between the light theme (default) and the dark theme; the choice is kept in this browser. */
export function ThemeSwitch() {
  const { t } = useTranslation();
  const { theme, toggleTheme } = useTheme();
  return (
    <IconButton
      icon={theme === "dark" ? Sun : Moon}
      label={theme === "dark" ? t("layout.switchToLightTheme") : t("layout.switchToDarkTheme")}
      onClick={toggleTheme}
    />
  );
}
