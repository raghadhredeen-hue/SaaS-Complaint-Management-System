import { useQuery } from "@tanstack/react-query";
import { useEffect } from "react";

import { AuthenticationService } from "../../api-client/generated";
import { authenticatedAccountStore } from "../authenticatedAccountStore";
import { useStoredAuthentication } from "../useStoredAuthentication";

/**
 * On start, the stored authentication is confirmed with `GET /me`: the account type,
 * department and permissions come fresh from the server, and an expired token or
 * a deactivated account clears it (the 401 handler in `queryClient.ts`).
 */
export function useAuthenticatedAccountConfirmation(): void {
  const authentication = useStoredAuthentication();
  const confirmed = useQuery({
    queryKey: ["authenticated-account", authentication?.accessToken],
    queryFn: () => AuthenticationService.getAuthenticatedAccount(),
    enabled: authentication !== null,
    staleTime: Infinity,
  });

  useEffect(() => {
    if (confirmed.data) authenticatedAccountStore.refreshAccount(confirmed.data);
  }, [confirmed.data]);
}
