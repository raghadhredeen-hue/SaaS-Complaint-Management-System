import { useQuery } from "@tanstack/react-query";

import { SimilarComplaintsService } from "../../../api-client/generated";

/** Data only (SRP): the complaints nearest to one complaint, for the staff (FR-35). */
export function useSimilarComplaints(complaintId: string) {
  return useQuery({
    queryKey: ["complaints", complaintId, "similar-complaints"],
    queryFn: () => SimilarComplaintsService.listSimilarComplaints({ complaintId }),
  });
}
