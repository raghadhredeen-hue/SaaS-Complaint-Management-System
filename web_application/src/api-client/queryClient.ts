import { MutationCache, QueryCache, QueryClient } from "@tanstack/react-query";

import { authenticatedAccountStore } from "../authentication/authenticatedAccountStore";
import { isPlatformApiUrl, platformSessionStore } from "../features/platform-administration/platformSessionStore";
import { apiErrorCode, apiErrorDetails, isAuthenticationRequired } from "./apiErrorCode";
import { ApiError } from "./generated";

/**
 * An expired token or a deactivated account clears its session wherever the 401 comes from: the super admin's
 * for a platform route, the tenant account's otherwise. A suspended organization (403 `tenant_access_refused`)
 * ends its account's session too, and the login page then says why.
 */
function logOutWhenAuthenticationIsRequired(error: unknown): void {
  if (isAuthenticationRequired(error)) {
    if (error instanceof ApiError && isPlatformApiUrl(new URL(error.url, window.location.origin).pathname)) platformSessionStore.logOut();
    else authenticatedAccountStore.logOut();
  } else if (apiErrorCode(error) === "tenant_access_refused") {
    authenticatedAccountStore.endBecauseTenantIsRefused(apiErrorDetails(error));
  }
}

export const queryClient = new QueryClient({
  queryCache: new QueryCache({ onError: logOutWhenAuthenticationIsRequired }),
  mutationCache: new MutationCache({ onError: logOutWhenAuthenticationIsRequired }),
  defaultOptions: {
    queries: { retry: (failureCount, error) => !isAuthenticationRequired(error) && failureCount < 2, staleTime: 30_000 },
  },
});
