import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  EmployeesService,
  type EmployeeAccountCreationRequest,
  type EmployeeAccountRevisionRequest,
} from "../../../api-client/generated";
import { permissionDelegationsKey } from "../../permission-delegations/hooks/usePermissionDelegations";
import { rolesKey } from "../../roles-and-permissions/hooks/useRoles";

/**
 * Data only (SRP): the tenant's active employees (FR-06). The tenant admin manages them on the employees page
 * (with the deactivated ones, `includeInactive`), and picks from the active ones when assigning a complaint (FR-17)
 * or delegating a permission.
 */
const employeesKey = ["employees"] as const;

export function useEmployeeAccounts({ enabled, includeInactive = false }: { enabled: boolean; includeInactive?: boolean }) {
  return useQuery({
    queryKey: [...employeesKey, { includeInactive }],
    queryFn: () => EmployeesService.listEmployeeAccounts({ includeInactive }),
    enabled,
  });
}

/** Also the roles: their employee counts change when an employee is added or moved (FR-07). */
function useRefreshEmployees() {
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: employeesKey });
    void queryClient.invalidateQueries({ queryKey: rolesKey });
  };
}

/** A new employee: a link to set their password is emailed to them. */
export function useCreateEmployeeAccount() {
  const refreshEmployees = useRefreshEmployees();
  return useMutation({
    mutationFn: (requestBody: EmployeeAccountCreationRequest) => EmployeesService.createEmployeeAccount({ requestBody }),
    onSuccess: refreshEmployees,
  });
}

/** The name, the department, the role or the language; the email never changes. */
export function useReviseEmployeeAccount() {
  const refreshEmployees = useRefreshEmployees();
  return useMutation({
    mutationFn: (variables: { employeeAccountId: string; requestBody: EmployeeAccountRevisionRequest }) =>
      EmployeesService.reviseEmployeeAccount(variables),
    onSuccess: refreshEmployees,
  });
}

/** They are logged out at once and lose their delegations; refused while a complaint that is not closed is theirs. */
export function useDeactivateEmployeeAccount() {
  const refreshEmployees = useRefreshEmployees();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (employeeAccountId: string) => EmployeesService.deactivateEmployeeAccount({ employeeAccountId }),
    onSuccess: () => {
      refreshEmployees();
      void queryClient.invalidateQueries({ queryKey: permissionDelegationsKey });
    },
  });
}

/** They log in again with their old password; refused when the plan's active employees are full. */
export function useReactivateEmployeeAccount() {
  const refreshEmployees = useRefreshEmployees();
  return useMutation({
    mutationFn: (employeeAccountId: string) => EmployeesService.reactivateEmployeeAccount({ employeeAccountId }),
    onSuccess: refreshEmployees,
  });
}
