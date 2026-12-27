import { useSyncExternalStore } from "react";

import type { PlatformLoginResponse } from "../../api-client/generated";

/**
 * The super admin's session (FR-01): the platform token and who holds it. Kept apart from a tenant account's
 * (`authenticatedAccountStore`), in its own localStorage key: the platform token works on `/api/v1/platform` only,
 * and a tenant's token never does.
 */
export interface PlatformSession {
  accessToken: string;
  displayName: string;
  email: string;
}

const STORAGE_KEY = "complaint-management.platform-session";
const listeners = new Set<() => void>();

function readPlatformSession(): PlatformSession | null {
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    return stored ? (JSON.parse(stored) as PlatformSession) : null;
  } catch {
    return null;
  }
}

let currentSession: PlatformSession | null = readPlatformSession();

function replacePlatformSession(session: PlatformSession | null): void {
  currentSession = session;
  try {
    if (session) window.localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
    else window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Storage can be unavailable (private mode); the session then lasts until the page closes.
  }
  listeners.forEach((listener) => listener());
}

export const platformSessionStore = {
  current: (): PlatformSession | null => currentSession,
  storeAfterLogin: ({ access_token, display_name, email }: PlatformLoginResponse): void =>
    replacePlatformSession({ accessToken: access_token, displayName: display_name, email }),
  logOut: (): void => replacePlatformSession(null),
  subscribe: (listener: () => void): (() => void) => {
    listeners.add(listener);
    return () => listeners.delete(listener);
  },
};

export function usePlatformSession(): PlatformSession | null {
  return useSyncExternalStore(platformSessionStore.subscribe, platformSessionStore.current);
}

/** The platform's own routes: they take the platform token, and no tenant. */
export function isPlatformApiUrl(url: string): boolean {
  return url.startsWith("/api/v1/platform/");
}
