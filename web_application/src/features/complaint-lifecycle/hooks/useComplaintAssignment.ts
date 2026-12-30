import { useMutation, useQueryClient } from "@tanstack/react-query";

import { ComplaintAssignmentService } from "../../../api-client/generated";

/** Data only (SRP): the tenant admin assigns a complaint to one employee (FR-17). */
export function useComplaintAssignment(complaintId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (employeeAccountId: string) =>
      ComplaintAssignmentService.assignComplaint({ complaintId, requestBody: { assigned_employee_account_id: employeeAccountId } }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["complaints"] }),
  });
}
