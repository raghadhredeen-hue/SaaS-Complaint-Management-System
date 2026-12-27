import { useMutation } from "@tanstack/react-query";

import {
  AuthenticationService,
  type OwnProfileRevisionRequest,
  type PasswordChangeRequest,
} from "../../../api-client/generated";
import { authenticatedAccountStore } from "../../../authentication/authenticatedAccountStore";

/**
 * Data only (SRP): the signed-in account changes itself (FR-26, FR-27), whatever its type.
 * The stored account is replaced by the server's answer, so the header and the menu show the new name at once.
 */
export function useReviseOwnProfile() {
  return useMutation({
    mutationFn: (requestBody: OwnProfileRevisionRequest) => AuthenticationService.reviseOwnProfile({ requestBody }),
    onSuccess: (account) => authenticatedAccountStore.refreshAccount(account),
  });
}

/** The other devices are logged out by the server; this one keeps working with the token it answers. */
export function useChangeOwnPassword() {
  return useMutation({
    mutationFn: (requestBody: PasswordChangeRequest) => AuthenticationService.changeOwnPassword({ requestBody }),
    onSuccess: ({ access_token: accessToken }) => authenticatedAccountStore.replaceAccessToken(accessToken),
  });
}
