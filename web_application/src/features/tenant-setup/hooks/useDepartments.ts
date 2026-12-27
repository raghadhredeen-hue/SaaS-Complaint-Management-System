import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  DepartmentsService,
  type DepartmentDefinitionRequest,
  type DepartmentRevisionRequest,
} from "../../../api-client/generated";

/** Data only (SRP): reading and changing the tenant's departments (FR-05). */

const departmentsKey = (includeInactive: boolean) => ["departments", { includeInactive }] as const;

export function useDepartments(options: { includeInactive: boolean; enabled?: boolean } = { includeInactive: false }) {
  return useQuery({
    queryKey: departmentsKey(options.includeInactive),
    queryFn: () => DepartmentsService.listDepartments({ includeInactive: options.includeInactive }),
    enabled: options.enabled ?? true,
  });
}

function useRefreshDepartments() {
  const queryClient = useQueryClient();
  return () => void queryClient.invalidateQueries({ queryKey: ["departments"] });
}

export function useDefineDepartment() {
  const refreshDepartments = useRefreshDepartments();
  return useMutation({
    mutationFn: (requestBody: DepartmentDefinitionRequest) => DepartmentsService.defineDepartment({ requestBody }),
    onSuccess: refreshDepartments,
  });
}

export function useReviseDepartment() {
  const refreshDepartments = useRefreshDepartments();
  return useMutation({
    mutationFn: (variables: { departmentId: string; requestBody: DepartmentRevisionRequest }) =>
      DepartmentsService.reviseDepartment(variables),
    onSuccess: refreshDepartments,
  });
}
