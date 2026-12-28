import { useMutation, useQueryClient } from "@tanstack/react-query";

import { ComplaintPriorityAssignmentService } from "../../../api-client/generated";

/** Data only (SRP): the tenant admin, or an employee they delegated, sets a complaint's priority level (FR-13, FR-14). */
export function useComplaintPriorityLevelAssignment(complaintId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (priorityLevelId: string) =>
      ComplaintPriorityAssignmentService.assignComplaintPriorityLevel({ complaintId, requestBody: { priority_level_id: priorityLevelId } }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["complaints"] }),
  });
}
