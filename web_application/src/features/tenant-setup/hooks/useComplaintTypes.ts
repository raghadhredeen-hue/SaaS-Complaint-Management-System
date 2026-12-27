import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  ComplaintTypesService,
  type ComplaintTypeDefinitionRequest,
  type ComplaintTypeRevisionRequest,
} from "../../../api-client/generated";

/**
 * Data only (SRP): reading and changing the tenant's complaint types (D17).
 * Without `includeInactive`: the types a customer may choose (active, in an active department).
 */

const complaintTypesKey = (includeInactive: boolean) => ["complaint-types", { includeInactive }] as const;

export function useComplaintTypes(options: { includeInactive: boolean; enabled?: boolean } = { includeInactive: false }) {
  return useQuery({
    queryKey: complaintTypesKey(options.includeInactive),
    queryFn: () => ComplaintTypesService.listComplaintTypes({ includeInactive: options.includeInactive }),
    enabled: options.enabled ?? true,
  });
}

function useRefreshComplaintTypes() {
  const queryClient = useQueryClient();
  return () => void queryClient.invalidateQueries({ queryKey: ["complaint-types"] });
}

export function useDefineComplaintType() {
  const refreshComplaintTypes = useRefreshComplaintTypes();
  return useMutation({
    mutationFn: (requestBody: ComplaintTypeDefinitionRequest) => ComplaintTypesService.defineComplaintType({ requestBody }),
    onSuccess: refreshComplaintTypes,
  });
}

export function useReviseComplaintType() {
  const refreshComplaintTypes = useRefreshComplaintTypes();
  return useMutation({
    mutationFn: (variables: { complaintTypeId: string; requestBody: ComplaintTypeRevisionRequest }) =>
      ComplaintTypesService.reviseComplaintType(variables),
    onSuccess: refreshComplaintTypes,
  });
}
