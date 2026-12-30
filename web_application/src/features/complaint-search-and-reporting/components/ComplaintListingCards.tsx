import { ChevronDown, ChevronUp } from "lucide-react";
import { useTranslation } from "react-i18next";

import type { ComplaintForCustomerResponse, ComplaintForStaffResponse } from "../../../api-client/generated";
import { useDateFormatting } from "../../../localization/useDateFormatting";
import { ComplaintClassificationSummary } from "../../complaint-lifecycle/components/ComplaintClassificationSummary";
import { PossibleDuplicateBadge } from "../../complaint-analysis/components/PossibleDuplicate";
import { ComplaintOverdueBadge } from "../../complaint-lifecycle/components/ComplaintOverdueBadge";
import { ComplaintStatusBadge } from "../../complaint-lifecycle/components/ComplaintStatusBadge";
import { ComplaintTimelinePanel } from "../../complaint-lifecycle/components/ComplaintTimelinePanel";
import { isStaffComplaint } from "../../complaint-lifecycle/isStaffComplaint";
import { useOpenComplaint } from "../hooks/useOpenComplaint";
import styles from "./ComplaintListing.module.css";

/**
 * The complaints list on phones: one card per complaint (number, status, title, classification, day).
 * Pressing a card opens its timeline and actions under it, like a row of the table on wide screens.
 */
export function ComplaintListingCards({ complaints }: { complaints: Array<ComplaintForStaffResponse | ComplaintForCustomerResponse> }) {
  const { t } = useTranslation();
  const { formatDate } = useDateFormatting();
  const { openComplaintId, toggle } = useOpenComplaint();

  return (
    <ul className={styles.cards}>
      {complaints.map((complaint) => {
        const isOpen = openComplaintId === complaint.complaint_id;
        const panelId = `complaint-panel-${complaint.complaint_id}`;
        return (
          <li key={complaint.complaint_id} className={styles.card}>
            <button
              type="button"
              className={styles.cardSummary}
              aria-expanded={isOpen}
              aria-controls={panelId}
              aria-label={`${complaint.complaint_title} · ${isOpen ? t("complaints.closeTimeline") : t("complaints.openTimeline")}`}
              onClick={() => toggle(complaint.complaint_id)}
            >
              <span className={styles.cardTop}>
                <span>{complaint.reference_number}</span>
                <span className={styles.cardBadges}>
                  {isStaffComplaint(complaint) && complaint.is_overdue && <ComplaintOverdueBadge />}
                  {isStaffComplaint(complaint) && complaint.possible_duplicate_of && <PossibleDuplicateBadge />}
                  <ComplaintStatusBadge status={complaint.status} />
                </span>
              </span>
              <span className={styles.cardTitle}>{complaint.complaint_title}</span>
              <span className={styles.cardBottom}>
                {isStaffComplaint(complaint) ? <ComplaintClassificationSummary complaint={complaint} compact /> : <span />}
                <span className={styles.cardDate}>
                  {formatDate(complaint.submitted_at)}
                  {isOpen ? <ChevronUp size={16} aria-hidden="true" /> : <ChevronDown size={16} aria-hidden="true" />}
                </span>
              </span>
            </button>
            {isOpen && <div className={styles.cardPanel}><ComplaintTimelinePanel complaint={complaint} /></div>}
          </li>
        );
      })}
    </ul>
  );
}
