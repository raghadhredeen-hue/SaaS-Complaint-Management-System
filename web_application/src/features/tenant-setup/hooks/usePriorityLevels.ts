import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  PriorityLevelsService,
  type PriorityLevelDefinitionRequest,
  type PriorityLevelResponse,
  type PriorityLevelRevisionRequest,
} from "../../../api-client/generated";

/** Data only (SRP): reading and changing the tenant's priority levels (ADR-016). */

const priorityLevelsKey = (includeInactive: boolean) => ["priority-levels", { includeInactive }] as const;

export function usePriorityLevels(options: { includeInactive: boolean; enabled?: boolean } = { includeInactive: false }) {
  return useQuery({
    queryKey: priorityLevelsKey(options.includeInactive),
    queryFn: () => PriorityLevelsService.listPriorityLevels({ includeInactive: options.includeInactive }),
    enabled: options.enabled ?? true,
  });
}

/**
 * Every change returns the whole saved set: one change can move the fallback flag
 * or the urgency order of other levels, so the cache is replaced, not patched.
 */
function useReplaceCachedPriorityLevels() {
  const queryClient = useQueryClient();
  return (savedLevels: PriorityLevelResponse[]) => {
    queryClient.setQueryData(priorityLevelsKey(true), savedLevels);
    queryClient.setQueryData(
      priorityLevelsKey(false),
      savedLevels.filter((level) => level.is_active),
    );
  };
}

export function useDefinePriorityLevel() {
  const replaceCachedPriorityLevels = useReplaceCachedPriorityLevels();
  return useMutation({
    mutationFn: (requestBody: PriorityLevelDefinitionRequest) => PriorityLevelsService.definePriorityLevel({ requestBody }),
    onSuccess: replaceCachedPriorityLevels,
  });
}

export function useRevisePriorityLevel() {
  const replaceCachedPriorityLevels = useReplaceCachedPriorityLevels();
  return useMutation({
    mutationFn: (variables: { priorityLevelId: string; requestBody: PriorityLevelRevisionRequest }) =>
      PriorityLevelsService.revisePriorityLevel(variables),
    onSuccess: replaceCachedPriorityLevels,
  });
}
