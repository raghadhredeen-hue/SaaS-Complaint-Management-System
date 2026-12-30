import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  ComplaintStatusTransitionsService,
  type ComplaintStatusTransitionRequest,
} from "../../../api-client/generated";

/** Data only (SRP): the status transitions of one complaint, and recording a transition (FR-16, FR-29). */

export const complaintStatusTransitionsKey = (complaintId: string) =>
  ["complaints", complaintId, "status-transitions"] as const;

export function useComplaintStatusTransitions(complaintId: string) {
  return useQuery({
    queryKey: complaintStatusTransitionsKey(complaintId),
    queryFn: () => ComplaintStatusTransitionsService.listComplaintStatusTransitions({ complaintId }),
  });
}

export function useRecordComplaintStatusTransition(complaintId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (requestBody: ComplaintStatusTransitionRequest) =>
      ComplaintStatusTransitionsService.recordComplaintStatusTransition({ complaintId, requestBody }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["complaints"] }), // the listing and the transitions; lists
  });
}
