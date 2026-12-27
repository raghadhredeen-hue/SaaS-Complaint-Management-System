/**
 * The interface theme: light (the default) or dark. Kept per browser in localStorage
 * and applied as `data-theme` on <html>, where `styles/design_tokens.css` switches
 * every color. Applied on import, before the first render, so the page never
 * flashes in the wrong theme.
 */
export type Theme = "light" | "dark";

const STORAGE_KEY = "complaint-management.theme";
const listeners = new Set<() => void>();

function readStoredTheme(): Theme {
  try {
    return window.localStorage.getItem(STORAGE_KEY) === "dark" ? "dark" : "light";
  } catch {
    return "light";
  }
}

function applyThemeToDocument(theme: Theme): void {
  document.documentElement.dataset.theme = theme;
}

let currentTheme: Theme = readStoredTheme();
applyThemeToDocument(currentTheme);

export const themeStore = {
  current: (): Theme => currentTheme,
  choose: (theme: Theme): void => {
    currentTheme = theme;
    applyThemeToDocument(theme);
    try {
      window.localStorage.setItem(STORAGE_KEY, theme);
    } catch {
      // Storage can be unavailable (private mode); the choice then lasts until the page closes.
    }
    listeners.forEach((listener) => listener());
  },
  subscribe: (listener: () => void): (() => void) => {
    listeners.add(listener);
    return () => listeners.delete(listener);
  },
};
