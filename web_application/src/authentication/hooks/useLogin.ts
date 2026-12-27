import { useMutation } from "@tanstack/react-query";

import { sendNextRequestsToTenant } from "../../api-client/apiHttpClient";
import { AuthenticationService, type LoginPortal, type LoginResponse } from "../../api-client/generated";
import { authenticatedAccountStore } from "../authenticatedAccountStore";
import { rememberLoginPage } from "../lastLoginPage";
import { portalOfAccountType } from "../loginPortals";

/**
 * Stores what a login answers (the token, the tenant, the account), and the login page of the account, where logging
 * out returns. Also used after a customer registers (FR-38).
 */
export function storeLoginResponse(tenantSlug: string, loginResponse: LoginResponse): void {
  const { access_token: accessToken, ...account } = loginResponse;
  authenticatedAccountStore.storeAfterLogin({ accessToken, tenantSlug, account });
  rememberLoginPage(tenantSlug, portalOfAccountType(account.account_type));
}

/** Logs in to one tenant on one of its login pages (FR-25); the server refuses an account of another page. */
export function useLogin() {
  return useMutation({
    mutationFn: async ({ tenantSlug, portal, credentials }: {
      tenantSlug: string;
      portal: LoginPortal;
      credentials: { email: string; password: string };
    }) => {
      sendNextRequestsToTenant(tenantSlug);
      const loginResult = await AuthenticationService.logIn({ requestBody: { ...credentials, login_portal: portal } });
      return { tenantSlug, loginResult };
    },
    onSuccess: ({ tenantSlug, loginResult }) => storeLoginResponse(tenantSlug, loginResult),
  });
}
