import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  PlatformTenantsService,
  type TenantAccountRevisionRequest,
  type TenantCreationRequest,
} from "../../../api-client/generated";
import { subscriptionPlansKey } from "./useSubscriptionPlans";

/** Data only (SRP): the platform's tenants (FR-01), for the super admin. Plans change it too (their counts, FR-02). */
export const tenantAccountsKey = ["platform-tenants"] as const;

export function useTenantAccounts() {
  return useQuery({ queryKey: tenantAccountsKey, queryFn: () => PlatformTenantsService.listTenantAccounts() });
}

function useRefreshTenantAccounts() {
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: tenantAccountsKey });
    void queryClient.invalidateQueries({ queryKey: subscriptionPlansKey }); // how many organizations each plan has
  };
}

/** A new active tenant with its database; its tenant admin is emailed a link to set their password. */
export function useCreateTenantAccount() {
  const refresh = useRefreshTenantAccounts();
  return useMutation({
    mutationFn: (requestBody: TenantCreationRequest) => PlatformTenantsService.createTenantAccount({ requestBody }),
    onSuccess: refresh,
  });
}

/** The registered name, the access status (approve, suspend, reactivate), or the subscription plan (FR-02). */
export function useReviseTenantAccount() {
  const refresh = useRefreshTenantAccounts();
  return useMutation({
    mutationFn: (variables: { tenantId: string; requestBody: TenantAccountRevisionRequest }) =>
      PlatformTenantsService.reviseTenantAccount(variables),
    onSuccess: refresh,
  });
}

/** Only a pending registration: its tenant admin is emailed the reason, and the tenant and its database are deleted. */
export function useRejectTenantRegistration() {
  const refresh = useRefreshTenantAccounts();
  return useMutation({
    mutationFn: (variables: { tenantId: string; reason: string }) =>
      PlatformTenantsService.rejectTenantRegistration({ tenantId: variables.tenantId, requestBody: { reason: variables.reason } }),
    onSuccess: refresh,
  });
}
