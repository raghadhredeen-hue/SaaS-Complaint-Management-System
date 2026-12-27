import { useQuery } from "@tanstack/react-query";

import { ComplaintStatusTransitionsService } from "../../../api-client/generated";

/**
 * Data only (SRP): the status transitions of one complaint, and recording a transition (FR-16, FR-29).
 *
 * Sprint 3 (complaint submission): reading the customer's timeline (FR-37). Recording a transition returns with the
 * complaint handling (Sprint 5).
 */

export const complaintStatusTransitionsKey = (complaintId: string) =>
  ["complaints", complaintId, "status-transitions"] as const;

export function useComplaintStatusTransitions(complaintId: string) {
  return useQuery({
    queryKey: complaintStatusTransitionsKey(complaintId),
    queryFn: () => ComplaintStatusTransitionsService.listComplaintStatusTransitions({ complaintId }),
  });
}
