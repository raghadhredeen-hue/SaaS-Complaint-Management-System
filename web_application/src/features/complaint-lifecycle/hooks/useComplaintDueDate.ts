import { useMutation, useQueryClient } from "@tanstack/react-query";

import { ComplaintDueDateService } from "../../../api-client/generated";

/** Data only (SRP): setting or clearing a complaint's due date (FR-34). The listing carries the date and "overdue". */
export function useSetComplaintDueDate(complaintId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (dueDate: string | null) =>
      ComplaintDueDateService.setComplaintDueDate({ complaintId, requestBody: { due_date: dueDate } }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["complaints", "listing"] }),
  });
}
