import { useMutation, useQueryClient } from "@tanstack/react-query";

import { ComplaintDepartmentRoutingService } from "../../../api-client/generated";

/** Data only (SRP): the tenant admin routes a complaint to an active department by hand (FR-14). */
export function useComplaintDepartmentRouting(complaintId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (departmentId: string) =>
      ComplaintDepartmentRoutingService.routeComplaintToDepartment({ complaintId, requestBody: { department_id: departmentId } }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["complaints"] }),
  });
}
