import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { ComplaintEscalationsService } from "../../../api-client/generated";

/** Data only (SRP): the escalations of one complaint to the tenant admin (FR-39), and escalating it again. */

export const complaintEscalationsKey = (complaintId: string) => ["complaints", complaintId, "escalations"] as const;

export function useComplaintEscalations(complaintId: string) {
  return useQuery({
    queryKey: complaintEscalationsKey(complaintId),
    queryFn: () => ComplaintEscalationsService.listComplaintEscalations({ complaintId }),
  });
}

export function useEscalateComplaint(complaintId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (escalationReason: string) =>
      ComplaintEscalationsService.escalateComplaint({ complaintId, requestBody: { escalation_reason: escalationReason } }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: complaintEscalationsKey(complaintId) }),
  });
}
