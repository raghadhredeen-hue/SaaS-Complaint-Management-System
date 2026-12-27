import { useSyncExternalStore } from "react";

/** Phones and narrow windows. The CSS modules use the same width in their `@media (max-width: 768px)` rules. */
export const NARROW_SCREEN_QUERY = "(max-width: 768px)";

/** Whether a media query matches now; the component re-renders when it starts or stops matching. */
export function useMediaQuery(query: string): boolean {
  return useSyncExternalStore(
    (onChange) => {
      const list = window.matchMedia(query);
      list.addEventListener("change", onChange);
      return () => list.removeEventListener("change", onChange);
    },
    () => window.matchMedia(query).matches,
  );
}
