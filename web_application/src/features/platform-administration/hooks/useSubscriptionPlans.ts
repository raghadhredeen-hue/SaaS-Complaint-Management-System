import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  SubscriptionPlansService,
  type SubscriptionPlanDefinitionRequest,
  type SubscriptionPlanRevisionRequest,
} from "../../../api-client/generated";
import { tenantAccountsKey } from "./useTenantAccounts";

/**
 * Data only (SRP): the platform's subscription plans (FR-02), the default first, each with how many organizations
 * are on it. Every change also refreshes the organizations, whose page names each one's plan.
 */
export const subscriptionPlansKey = ["platform-subscription-plans"] as const;

export function useSubscriptionPlans() {
  return useQuery({ queryKey: subscriptionPlansKey, queryFn: () => SubscriptionPlansService.listSubscriptionPlans() });
}

function useRefreshSubscriptionPlans() {
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: subscriptionPlansKey });
    void queryClient.invalidateQueries({ queryKey: tenantAccountsKey });
  };
}

export function useDefineSubscriptionPlan() {
  const refresh = useRefreshSubscriptionPlans();
  return useMutation({
    mutationFn: (requestBody: SubscriptionPlanDefinitionRequest) => SubscriptionPlansService.defineSubscriptionPlan({ requestBody }),
    onSuccess: refresh,
  });
}

/** Names and limits (a null limit is "no limit"), or `{ is_default: true }` to make it the default plan. */
export function useReviseSubscriptionPlan() {
  const refresh = useRefreshSubscriptionPlans();
  return useMutation({
    mutationFn: (variables: { subscriptionPlanId: string; requestBody: SubscriptionPlanRevisionRequest }) =>
      SubscriptionPlansService.reviseSubscriptionPlan(variables),
    onSuccess: refresh,
  });
}

/** Refused for the default plan, and while organizations are on it (`subscription_plan_in_use`, with their number). */
export function useDeleteSubscriptionPlan() {
  const refresh = useRefreshSubscriptionPlans();
  return useMutation({
    mutationFn: (subscriptionPlanId: string) => SubscriptionPlansService.deleteSubscriptionPlan({ subscriptionPlanId }),
    onSuccess: refresh,
  });
}
