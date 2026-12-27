import type { AuthenticatedAccountResponse } from "../api-client/generated";

/**
 * The stored authentication: the access token, the tenant it was issued for, and the
 * account (type, name, permission codes). Kept in localStorage so a reload keeps
 * it; `GET /me` confirms it on start. The server checks every call,
 * so the permission codes here only decide what the UI shows.
 */
export interface StoredAuthentication {
  accessToken: string;
  tenantSlug: string;
  account: AuthenticatedAccountResponse;
}

const STORAGE_KEY = "complaint-management.stored-authentication";
const listeners = new Set<() => void>();

function readStoredAuthentication(): StoredAuthentication | null {
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    return stored ? (JSON.parse(stored) as StoredAuthentication) : null;
  } catch {
    return null;
  }
}

function writeStoredAuthentication(authentication: StoredAuthentication | null): void {
  try {
    if (authentication) window.localStorage.setItem(STORAGE_KEY, JSON.stringify(authentication));
    else window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Storage can be unavailable (private mode); the authentication then lasts until the page closes.
  }
}

let currentAuthentication: StoredAuthentication | null = readStoredAuthentication();
// Why the last session ended, when the server ended it (the organization was suspended, FR-01); the login page says it once.
let lastLogOutReason: Record<string, unknown> | null = null;

function replaceStoredAuthentication(authentication: StoredAuthentication | null): void {
  currentAuthentication = authentication;
  writeStoredAuthentication(authentication);
  listeners.forEach((listener) => listener());
}

export const authenticatedAccountStore = {
  current: (): StoredAuthentication | null => currentAuthentication,
  storeAfterLogin: (authentication: StoredAuthentication): void => replaceStoredAuthentication(authentication),
  refreshAccount: (account: AuthenticatedAccountResponse): void => {
    if (currentAuthentication) replaceStoredAuthentication({ ...currentAuthentication, account });
  },
  /** After a password change: the old token stopped working, this device continues with the new one (FR-27). */
  replaceAccessToken: (accessToken: string): void => {
    if (currentAuthentication) replaceStoredAuthentication({ ...currentAuthentication, accessToken });
  },
  logOut: (): void => replaceStoredAuthentication(null),
  /** The organization stopped being usable (`tenant_access_refused`, with its status): the session ends, and the login page says why. */
  endBecauseTenantIsRefused: (details: Record<string, unknown>): void => {
    if (!currentAuthentication) return;
    lastLogOutReason = details;
    replaceStoredAuthentication(null);
  },
  takeLogOutReason: (): Record<string, unknown> | null => {
    const reason = lastLogOutReason;
    lastLogOutReason = null;
    return reason;
  },
  subscribe: (listener: () => void): (() => void) => {
    listeners.add(listener);
    return () => listeners.delete(listener);
  },
};
