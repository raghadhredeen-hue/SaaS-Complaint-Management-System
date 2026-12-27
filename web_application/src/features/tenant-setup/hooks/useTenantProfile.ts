import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { TenantProfileService, type TenantProfileRevisionRequest } from "../../../api-client/generated";
import { publicTenantBrandingKey } from "../../../tenant-branding/usePublicTenantBranding";

/** Data only (SRP): the organization's profile (FR-08). Every account reads it; only the tenant admin saves it. */
const tenantProfileKey = ["tenant-profile"] as const;

export function useTenantProfile(enabled = true) {
  return useQuery({ queryKey: tenantProfileKey, queryFn: () => TenantProfileService.getTenantProfile(), enabled });
}

export function useReviseTenantProfile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (requestBody: TenantProfileRevisionRequest) => TenantProfileService.reviseTenantProfile({ requestBody }),
    onSuccess: (saved) => {
      queryClient.setQueryData(tenantProfileKey, saved);
      void queryClient.invalidateQueries({ queryKey: publicTenantBrandingKey }); // the header shows the new name
    },
  });
}
