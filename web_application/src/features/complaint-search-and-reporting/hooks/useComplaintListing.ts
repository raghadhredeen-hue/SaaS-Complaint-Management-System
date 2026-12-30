import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { ComplaintsService } from "../../../api-client/generated";
import { listingRequestFor, type ComplaintListingCriteria } from "../complaintListingCriteria";

/**
 * One page of the complaints list for the customer and for staff: the server returns only what the account
 * may see (FR-20, FR-21, FR-37). While a new page or filter loads, the previous page stays on screen.
 *
 * Sprint 3 (complaint submission): the customer's list, by order and page. The organization's time zone for the
 * date filters returns with Sprint 6.
 */
export function useComplaintListing(criteria: ComplaintListingCriteria) {
  const request = listingRequestFor(criteria);
  return useQuery({
    queryKey: ["complaints", "listing", request],
    queryFn: () => ComplaintsService.listComplaints(request),
    placeholderData: keepPreviousData,
  });
}
