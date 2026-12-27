import { useQuery } from "@tanstack/react-query";

import { DepartmentsService } from "../../../api-client/generated";

/**
 * Data only (SRP): reading the tenant's departments (FR-05).
 *
 * Sprint 1 (account management): reading only, for an employee's department (FR-06). Defining and revising a
 * department return with the departments page (FR-05, Sprint 2).
 */

const departmentsKey = (includeInactive: boolean) => ["departments", { includeInactive }] as const;

export function useDepartments(options: { includeInactive: boolean; enabled?: boolean } = { includeInactive: false }) {
  return useQuery({
    queryKey: departmentsKey(options.includeInactive),
    queryFn: () => DepartmentsService.listDepartments({ includeInactive: options.includeInactive }),
    enabled: options.enabled ?? true,
  });
}
