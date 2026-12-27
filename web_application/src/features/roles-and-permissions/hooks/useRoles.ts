import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { RolesService, type RoleDefinitionRequest, type RoleRevisionRequest } from "../../../api-client/generated";

/**
 * Data only (SRP): the tenant's roles (FR-07), with how many employees have each. The tenant admin manages
 * them on the roles page, and picks one for each employee on the employees page.
 */
export const rolesKey = ["roles"] as const;

export function useRoles() {
  return useQuery({ queryKey: rolesKey, queryFn: () => RolesService.listRoles() });
}

/** The permissions a role may hold: the employee's own. */
export function useRolePermissionCodes() {
  return useQuery({ queryKey: [...rolesKey, "permission-codes"], queryFn: () => RolesService.listPermissionCodes() });
}

function useRefreshRoles() {
  const queryClient = useQueryClient();
  return () => void queryClient.invalidateQueries({ queryKey: rolesKey });
}

export function useDefineRole() {
  const refreshRoles = useRefreshRoles();
  return useMutation({
    mutationFn: (requestBody: RoleDefinitionRequest) => RolesService.defineRole({ requestBody }),
    onSuccess: refreshRoles,
  });
}

export function useReviseRole() {
  const refreshRoles = useRefreshRoles();
  return useMutation({
    mutationFn: (variables: { roleId: string; requestBody: RoleRevisionRequest }) => RolesService.reviseRole(variables),
    onSuccess: refreshRoles,
  });
}

/** Refused while employees have the role (`role_has_employees`, with their number) and for the default role. */
export function useDeleteRole() {
  const refreshRoles = useRefreshRoles();
  return useMutation({
    mutationFn: (roleId: string) => RolesService.deleteRole({ roleId }),
    onSuccess: refreshRoles,
  });
}
