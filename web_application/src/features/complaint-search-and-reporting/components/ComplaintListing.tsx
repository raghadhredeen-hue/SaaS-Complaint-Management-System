import { useEffect } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import { EmptyState } from "../../../design-system/EmptyState";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import { Pagination } from "../../../design-system/Pagination";
import { NARROW_SCREEN_QUERY, useMediaQuery } from "../../../design-system/useMediaQuery";
import { useComplaintListingCriteria } from "../complaintListingCriteria";
import { useComplaintListing } from "../hooks/useComplaintListing";
import { ComplaintListingCards } from "./ComplaintListingCards";
import { ComplaintListingTable } from "./ComplaintListingTable";
import styles from "./ComplaintListing.module.css";

interface ComplaintListingProps {
  /** Shown when the account has no complaint at all (different for staff and customers). */
  emptyMessage: string;
}

/**
 * The complaints list of both areas (FR-20, FR-21, FR-37): search and filters, the number found, one page of
 * complaints (a table on wide screens, cards on phones) and the page navigation. Everything is kept in the address.
 *
 * Sprint 3 (complaint submission): the customer's list (FR-37), by order and page. Search, filters and their chips
 * return with Sprint 6, the staff's list with Sprint 5.
 */
export function ComplaintListing({ emptyMessage }: ComplaintListingProps) {
  const { t } = useTranslation();
  const isNarrow = useMediaQuery(NARROW_SCREEN_QUERY);
  const { criteria, setOrder, setPageNumber } = useComplaintListingCriteria();
  const listing = useComplaintListing(criteria);
  const page = listing.data;
  const lastPage = page ? Math.max(1, Math.ceil(page.total_count / page.page_size)) : 1;

  // A page past the end (fewer complaints since the link was made): show the last page instead.
  useEffect(() => {
    if (page && page.total_count > 0 && page.complaints.length === 0 && criteria.pageNumber > lastPage) setPageNumber(lastPage);
  }, [page, criteria.pageNumber, lastPage]); // setPageNumber is a new function each render, not a reason to run again

  if (page && page.total_count === 0) return <EmptyState message={emptyMessage} />;

  return (
    <div className={styles.listing} aria-busy={listing.isFetching}>
      {listing.isPending && <LoadingSkeleton shape="table" />}
      {listing.isError && !page && <ErrorNotice message={t(`apiErrors.${apiErrorCode(listing.error)}`)} />}
      {page && (
        <>
          <div className={listing.isPlaceholderData ? styles.refreshing : undefined}>
            {isNarrow ? (
              <ComplaintListingCards complaints={page.complaints} />
            ) : (
              <ComplaintListingTable complaints={page.complaints} order={criteria.order} onOrderChange={setOrder} />
            )}
          </div>
          <Pagination
            pageNumber={criteria.pageNumber}
            pageSize={page.page_size}
            totalCount={page.total_count}
            onPageChange={setPageNumber}
            compact={isNarrow}
          />
        </>
      )}
    </div>
  );
}
