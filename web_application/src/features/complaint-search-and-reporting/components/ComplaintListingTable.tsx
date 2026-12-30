import { ArrowDown, ArrowUp, ChevronDown, ChevronUp } from "lucide-react";
import { Fragment } from "react";
import { useTranslation } from "react-i18next";

import { ComplaintListingOrder, type ComplaintForCustomerResponse, type ComplaintForStaffResponse } from "../../../api-client/generated";
import tableStyles from "../../../design-system/DataTable.module.css";
import { IconButton } from "../../../design-system/IconButton";
import { TableContainer } from "../../../design-system/TableContainer";
import { useDateFormatting } from "../../../localization/useDateFormatting";
import { ComplaintClassificationSummary } from "../../complaint-lifecycle/components/ComplaintClassificationSummary";
import { PossibleDuplicateBadge } from "../../complaint-analysis/components/PossibleDuplicate";
import { ComplaintOverdueBadge } from "../../complaint-lifecycle/components/ComplaintOverdueBadge";
import { ComplaintStatusBadge } from "../../complaint-lifecycle/components/ComplaintStatusBadge";
import { ComplaintTimelinePanel } from "../../complaint-lifecycle/components/ComplaintTimelinePanel";
import { isStaffComplaint } from "../../complaint-lifecycle/isStaffComplaint";
import { useOpenComplaint } from "../hooks/useOpenComplaint";

interface ComplaintListingTableProps {
  complaints: Array<ComplaintForStaffResponse | ComplaintForCustomerResponse>;
  order: ComplaintListingOrder;
  onOrderChange: (order: ComplaintListingOrder) => void;
}

/**
 * The complaints list on wide screens. A row opens in place to show the complaint's timeline and actions
 * (`useOpenComplaint`). The submission date header switches the order (newest or oldest first).
 * Staff rows also show the department and priority; customer rows never receive them.
 */
export function ComplaintListingTable({ complaints, order, onOrderChange }: ComplaintListingTableProps) {
  const { t } = useTranslation();
  const { formatDateTime } = useDateFormatting();
  const { openComplaintId, toggle } = useOpenComplaint();
  const showsClassification = complaints.some(isStaffComplaint);
  const columnCount = showsClassification ? 6 : 5;
  const newestFirst = order === ComplaintListingOrder.NEWEST_FIRST;

  return (
    <TableContainer>
    <table className={tableStyles.table}>
      <thead>
        <tr>
          <th>{t("complaints.referenceNumber")}</th>
          <th>{t("complaints.complaintTitle")}</th>
          <th>{t("complaints.status")}</th>
          {showsClassification && <th>{t("complaints.classification")}</th>}
          <th aria-sort={newestFirst ? "descending" : "ascending"}>
            <button
              type="button"
              className={tableStyles.sortButton}
              title={newestFirst ? t("complaintFilters.showOldestFirst") : t("complaintFilters.showNewestFirst")}
              onClick={() => onOrderChange(newestFirst ? ComplaintListingOrder.OLDEST_FIRST : ComplaintListingOrder.NEWEST_FIRST)}
            >
              {t("complaints.submittedAt")}
              {newestFirst ? <ArrowDown size={15} aria-hidden="true" /> : <ArrowUp size={15} aria-hidden="true" />}
            </button>
          </th>
          <th><span className="visually-hidden">{t("layout.actions")}</span></th>
        </tr>
      </thead>
      <tbody>
        {complaints.map((complaint) => {
          const isOpen = openComplaintId === complaint.complaint_id;
          return (
            <Fragment key={complaint.complaint_id}>
              <tr
                onDoubleClick={() => {
                  if (!isOpen) toggle(complaint.complaint_id);
                }}
              >
                <td className={tableStyles.nowrapCell}>{complaint.reference_number}</td>
                <td>{complaint.complaint_title}</td>
                <td>
                  <span className={tableStyles.badges}>
                    <ComplaintStatusBadge status={complaint.status} />
                    {isStaffComplaint(complaint) && complaint.is_overdue && <ComplaintOverdueBadge />}
                    {isStaffComplaint(complaint) && complaint.possible_duplicate_of && <PossibleDuplicateBadge />}
                  </span>
                </td>
                {showsClassification && (
                  <td>{isStaffComplaint(complaint) && <ComplaintClassificationSummary complaint={complaint} />}</td>
                )}
                <td>{formatDateTime(complaint.submitted_at)}</td>
                <td className={tableStyles.rowActions}>
                  <IconButton
                    icon={isOpen ? ChevronUp : ChevronDown}
                    label={isOpen ? t("complaints.closeTimeline") : t("complaints.openTimeline")}
                    aria-expanded={isOpen}
                    aria-controls={`complaint-panel-${complaint.complaint_id}`}
                    onClick={() => toggle(complaint.complaint_id)}
                  />
                </td>
              </tr>
              {isOpen && (
                <tr>
                  <td colSpan={columnCount}><ComplaintTimelinePanel complaint={complaint} /></td>
                </tr>
              )}
            </Fragment>
          );
        })}
      </tbody>
    </table>
    </TableContainer>
  );
}
