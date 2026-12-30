import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { ComplaintFormService, type ComplaintFormFieldInput } from "../../../api-client/generated";

/** Data only (SRP): the published complaint form (FR-09), publishing a new version, and a complaint's answers. */

export const complaintFormKey = ["complaint-form"] as const;

export function useComplaintForm() {
  return useQuery({ queryKey: complaintFormKey, queryFn: () => ComplaintFormService.getComplaintForm() });
}

export function usePublishComplaintForm() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (fields: ComplaintFormFieldInput[]) => ComplaintFormService.publishComplaintForm({ requestBody: { fields } }),
    onSuccess: (published) => queryClient.setQueryData(complaintFormKey, published),
  });
}

export function useComplaintFormAnswers(complaintId: string) {
  return useQuery({
    queryKey: ["complaints", complaintId, "form-answers"],
    queryFn: () => ComplaintFormService.listComplaintFormAnswers({ complaintId }),
  });
}
