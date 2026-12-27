import { useSearchParams } from "react-router-dom";

import { ComplaintListingOrder } from "../../api-client/generated";

/**
 * Search, filters, order and page of the complaints list (FR-20, FR-21), kept in the address so a reload,
 * Back, or a shared link shows the same list. The server applies them inside the account's visibility.
 *
 * Sprint 3 (complaint submission): the order and the page of the customer's list (FR-37). Search and filters, their
 * days in the organization's calendar and the CSV export's query return with Sprint 6.
 */
const ORDER_KEY = "order";
const PAGE_KEY = "page";

export interface ComplaintListingCriteria {
  order: ComplaintListingOrder;
  pageNumber: number;
}

function criteriaFrom(address: URLSearchParams): ComplaintListingCriteria {
  const pageNumber = Number.parseInt(address.get(PAGE_KEY) ?? "1", 10);
  return {
    order: address.get(ORDER_KEY) === ComplaintListingOrder.OLDEST_FIRST ? ComplaintListingOrder.OLDEST_FIRST : ComplaintListingOrder.NEWEST_FIRST,
    pageNumber: Number.isFinite(pageNumber) && pageNumber > 1 ? pageNumber : 1,
  };
}

/** Reading and changing the criteria in the address. A change of order goes back to page 1. */
export function useComplaintListingCriteria() {
  const [address, setAddress] = useSearchParams();
  const criteria = criteriaFrom(address);

  function change(values: Record<string, string | null>) {
    setAddress(
      (current) => {
        const next = new URLSearchParams(current);
        for (const [key, value] of Object.entries(values)) {
          if (value) next.set(key, value);
          else next.delete(key);
        }
        return next;
      },
      { replace: true },
    );
  }

  return {
    criteria,
    setOrder: (order: ComplaintListingOrder) =>
      change({ [ORDER_KEY]: order === ComplaintListingOrder.NEWEST_FIRST ? null : order, [PAGE_KEY]: null }),
    setPageNumber: (pageNumber: number) => change({ [PAGE_KEY]: pageNumber > 1 ? String(pageNumber) : null }),
  };
}

/** The query of `GET /complaints` for these criteria. */
export function listingRequestFor({ order, pageNumber }: ComplaintListingCriteria) {
  return { order, pageNumber };
}
