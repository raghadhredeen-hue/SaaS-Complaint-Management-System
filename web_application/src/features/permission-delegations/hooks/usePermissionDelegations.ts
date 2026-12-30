import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { PermissionCode, PermissionDelegationsService } from "../../../api-client/generated";

export const permissionDelegationsKey = ["permission-delegations"];

/** Data only (SRP): who the tenant admin delegated priority setting to; grant and revoke. */
export function usePermissionDelegations() {
  return useQuery({ queryKey: permissionDelegationsKey, queryFn: () => PermissionDelegationsService.listPermissionDelegations() });
}

export function useGrantPriorityDelegation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (delegateAccountId: string) =>
      PermissionDelegationsService.grantDelegatedPermission({
        requestBody: { delegate_account_id: delegateAccountId, permission_code: PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN },
      }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: permissionDelegationsKey }),
  });
}

export function useRevokeDelegation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (permissionDelegationId: string) => PermissionDelegationsService.revokeDelegatedPermission({ permissionDelegationId }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: permissionDelegationsKey }),
  });
}
