import type { ComplaintForCustomerResponse } from "../../../api-client/generated";
import { ComplaintAttachmentList } from "../../complaint-intake/components/ComplaintAttachmentList";
import { ComplaintFormAnswerList } from "../../complaint-intake/components/ComplaintFormAnswerList";
import { ComplaintStatusTransitionTimeline } from "./ComplaintStatusTransitionTimeline";
import styles from "./ComplaintTimelinePanel.module.css";

/**
 * Everything about one complaint, opened under its row in the list (there is no separate details page):
 * its text and form answers (FR-09), the rating of its resolution (FR-32), the actions this account may take on it,
 * the details found in its text (FR-40) and its possible duplicate, for the staff,
 * its files (FR-30), the staff's internal notes and escalations (FR-18, FR-39) and the similar complaints (FR-35),
 * neither for the customer, and its timeline (FR-16, FR-37).
 * Each action button appears only for the permission it needs; the server checks every call again.
 *
 * Sprint 3 (complaint submission): the customer's complaint: its text, form answers, files and timeline. The
 * resolution and its rating, the staff's facts and actions, notes, similar complaints and audit log return with
 * Sprints 4 to 6.
 */
export function ComplaintTimelinePanel({ complaint }: { complaint: ComplaintForCustomerResponse }) {
  return (
    <div className={styles.panel} id={`complaint-panel-${complaint.complaint_id}`}>
      <p>{complaint.complaint_description}</p>
      <ComplaintFormAnswerList complaintId={complaint.complaint_id} />
      <ComplaintAttachmentList complaintId={complaint.complaint_id} status={complaint.status} />
      <ComplaintStatusTransitionTimeline complaintId={complaint.complaint_id} />
    </div>
  );
}
