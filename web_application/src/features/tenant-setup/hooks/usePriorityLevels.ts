import { useQuery } from "@tanstack/react-query";

import { PriorityLevelsService } from "../../../api-client/generated";

/**
 * Data only (SRP): reading the tenant's priority levels (ADR-016).
 *
 * Sprint 2 (platform administration and tenant setup): reading only, for a complaint type's level (FR-31). Defining
 * and revising a level return with the priority levels page (Sprint 4).
 */

const priorityLevelsKey = (includeInactive: boolean) => ["priority-levels", { includeInactive }] as const;

export function usePriorityLevels(options: { includeInactive: boolean; enabled?: boolean } = { includeInactive: false }) {
  return useQuery({
    queryKey: priorityLevelsKey(options.includeInactive),
    queryFn: () => PriorityLevelsService.listPriorityLevels({ includeInactive: options.includeInactive }),
    enabled: options.enabled ?? true,
  });
}
