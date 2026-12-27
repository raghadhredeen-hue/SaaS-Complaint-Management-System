import { useMutation } from "@tanstack/react-query";

import { sendNextRequestsToTenant } from "../../api-client/apiHttpClient";
import { AuthenticationService, type CustomerRegistrationRequest } from "../../api-client/generated";
import { storeLoginResponse } from "./useLogin";

/**
 * A customer creates their own account in one tenant (FR-38). The server logs it in at once (no email
 * confirmation; a welcome email goes to the address), so the answer is stored like a login.
 */
export function useCustomerRegistration() {
  return useMutation({
    mutationFn: async ({ tenantSlug, form }: { tenantSlug: string; form: CustomerRegistrationRequest }) => {
      sendNextRequestsToTenant(tenantSlug);
      return { tenantSlug, loginResult: await AuthenticationService.registerCustomer({ requestBody: form }) };
    },
    onSuccess: ({ tenantSlug, loginResult }) => storeLoginResponse(tenantSlug, loginResult),
  });
}
