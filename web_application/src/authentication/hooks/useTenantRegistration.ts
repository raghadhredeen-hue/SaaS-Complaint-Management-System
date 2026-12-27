import { useMutation } from "@tanstack/react-query";

import { TenantRegistrationsService, type TenantRegistrationRequest } from "../../api-client/generated";

/** An organization registers itself and its tenant admin (FR-01); it waits for the super admin's approval. */
export function useTenantRegistration() {
  return useMutation({
    mutationFn: (requestBody: TenantRegistrationRequest) => TenantRegistrationsService.registerTenant({ requestBody }),
  });
}
