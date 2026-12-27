import { useMutation } from "@tanstack/react-query";

import { sendNextRequestsToTenant } from "../../api-client/apiHttpClient";
import { AuthenticationService } from "../../api-client/generated";

/**
 * FR-27, step 1: asks for a reset link. Core Service answers the same whether the email exists or not: when the next
 * link may be asked for ("I did not get any email") and how many links are left, or 429 when it is too soon.
 */
export function useRequestPasswordReset() {
  return useMutation({
    mutationFn: ({ tenantSlug, email }: { tenantSlug: string; email: string }) => {
      sendNextRequestsToTenant(tenantSlug);
      return AuthenticationService.requestPasswordReset({ requestBody: { email } });
    },
  });
}

/** FR-27, step 2: sets the new password with the token of the emailed link (it works once). */
export function useResetPassword() {
  return useMutation({
    mutationFn: ({ tenantSlug, passwordResetToken, newPassword }: { tenantSlug: string; passwordResetToken: string; newPassword: string }) => {
      sendNextRequestsToTenant(tenantSlug);
      return AuthenticationService.resetPassword({
        requestBody: { password_reset_token: passwordResetToken, new_password: newPassword },
      });
    },
  });
}
