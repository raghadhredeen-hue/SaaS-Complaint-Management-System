import { useState } from "react";

const STORAGE_KEY = "complaint-management.navigation-collapsed";

function readStoredChoice(): boolean {
  try {
    return window.localStorage.getItem(STORAGE_KEY) === "true";
  } catch {
    return false;
  }
}

/** Whether the side navigation is folded to its icons (wide screens). Kept in this browser, like the theme. */
export function useNavigationCollapsed(): [boolean, () => void] {
  const [collapsed, setCollapsed] = useState(readStoredChoice);
  function toggle() {
    setCollapsed((current) => {
      try {
        window.localStorage.setItem(STORAGE_KEY, String(!current));
      } catch {
        // Storage can be unavailable (private mode); the choice then lasts until the page closes.
      }
      return !current;
    });
  }
  return [collapsed, toggle];
}
