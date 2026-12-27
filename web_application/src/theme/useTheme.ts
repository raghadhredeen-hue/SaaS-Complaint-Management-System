import { useSyncExternalStore } from "react";

import { themeStore, type Theme } from "./themeStore";

/** The current theme and a way to switch it; every component using it re-renders on a switch. */
export function useTheme(): { theme: Theme; toggleTheme: () => void } {
  const theme = useSyncExternalStore(themeStore.subscribe, themeStore.current);
  return { theme, toggleTheme: () => themeStore.choose(theme === "dark" ? "light" : "dark") };
}
