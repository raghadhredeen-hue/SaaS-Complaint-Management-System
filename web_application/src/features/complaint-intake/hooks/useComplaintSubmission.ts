import { useMutation, useQueryClient } from "@tanstack/react-query";

import { ComplaintsService, type ComplaintSubmissionRequest } from "../../../api-client/generated";

/** Data only (SRP): the customer submits a complaint (FR-10). */
export function useComplaintSubmission() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (requestBody: ComplaintSubmissionRequest) => ComplaintsService.submitComplaint({ requestBody }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["complaints"] }),
  });
}
