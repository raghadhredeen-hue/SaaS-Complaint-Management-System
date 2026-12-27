import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  AuthenticationService,
  PlatformSetupService,
  type LoginRequest,
  type PlatformSetupRequest,
} from "../../../api-client/generated";
import { platformSessionStore } from "../platformSessionStore";

/** Data only (SRP): the platform setup (once, FR-01) and the super admin's login; both store the platform session. */
const setupStatusKey = ["platform-setup"] as const;

export function usePlatformSetupStatus() {
  return useQuery({ queryKey: setupStatusKey, queryFn: () => PlatformSetupService.getPlatformSetupStatus() });
}

export function useSetUpPlatform() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (requestBody: PlatformSetupRequest) => PlatformSetupService.setUpPlatform({ requestBody }),
    onSuccess: (session) => {
      platformSessionStore.storeAfterLogin(session);
      void queryClient.invalidateQueries({ queryKey: setupStatusKey });
    },
    onError: () => void queryClient.invalidateQueries({ queryKey: setupStatusKey }),
  });
}

export function usePlatformLogin() {
  return useMutation({
    mutationFn: (requestBody: LoginRequest) => AuthenticationService.logInSuperAdmin({ requestBody }),
    onSuccess: (session) => platformSessionStore.storeAfterLogin(session),
  });
}
