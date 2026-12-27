import { useQuery } from "@tanstack/react-query";

import { SubscriptionPlansService } from "../../../api-client/generated";

/**
 * Data only (SRP): the platform's subscription plans (FR-02), the default first, each with how many organizations
 * are on it.
 *
 * Sprint 1 (account management): reading only, for an organization's plan (FR-01). Defining, revising and deleting
 * a plan return with the plans page (FR-02, Sprint 2).
 */
export const subscriptionPlansKey = ["platform-subscription-plans"] as const;

export function useSubscriptionPlans() {
  return useQuery({ queryKey: subscriptionPlansKey, queryFn: () => SubscriptionPlansService.listSubscriptionPlans() });
}
