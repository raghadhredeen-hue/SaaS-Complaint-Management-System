import { useMutation, useQueryClient } from "@tanstack/react-query";

import { ComplaintResolutionService } from "../../../api-client/generated";

/** Data only (SRP): documenting the resolution moves the complaint to `resolved` (FR-19). */
export function useComplaintResolution(complaintId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (resolutionSummary: string) =>
      ComplaintResolutionService.resolveComplaint({ complaintId, requestBody: { resolution_summary: resolutionSummary } }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["complaints"] }),
  });
}
