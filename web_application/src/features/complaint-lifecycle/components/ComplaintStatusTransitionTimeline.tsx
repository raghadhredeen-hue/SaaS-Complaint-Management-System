import { useTranslation } from "react-i18next";

import type {
  ComplaintStatusTransitionForCustomerResponse,
  ComplaintStatusTransitionForStaffResponse,
} from "../../../api-client/generated";
import { EmptyState } from "../../../design-system/EmptyState";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import { useDateFormatting } from "../../../localization/useDateFormatting";
import { useDomainEnumLabels } from "../../../localization/domainEnumLabels";
import { useComplaintStatusTransitions } from "../hooks/useComplaintStatusTransitions";
import styles from "./ComplaintStatusTransitionTimeline.module.css";

/**
 * The complaint timeline: its status transitions, oldest first (FR-16, FR-37). Used on the
 * staff page and the customer page: the server decides which fields each one
 * receives (staff: who and why), and this component shows what is there.
 */
interface ComplaintStatusTransitionTimelineProps {
  complaintId: string;
}

type VisibleTransition = ComplaintStatusTransitionForStaffResponse | ComplaintStatusTransitionForCustomerResponse;

function isStaffView(transition: VisibleTransition): transition is ComplaintStatusTransitionForStaffResponse {
  return "changed_by_account_id" in transition;
}

export function ComplaintStatusTransitionTimeline({ complaintId }: ComplaintStatusTransitionTimelineProps) {
  const { t } = useTranslation();
  const { formatDateTime } = useDateFormatting();
  const domainEnumLabel = useDomainEnumLabels();
  const transitions = useComplaintStatusTransitions(complaintId);

  if (transitions.isPending) return <LoadingSkeleton shape="lines" rows={3} />;
  if (!transitions.data?.length) return <EmptyState message={t("statusTransitions.empty")} />;

  return (
    <section aria-labelledby="complaint-timeline-title">
      <h2 id="complaint-timeline-title">{t("statusTransitions.timelineTitle")}</h2>
      <ol className={styles.timeline}>
        {transitions.data.map((transition: VisibleTransition) => (
          <li key={transition.complaint_status_transition_id} className={styles.entry}>
            <span className={styles.dot} aria-hidden="true" />
            <div>
              <p className={styles.statusChange}>
                {transition.previous_status
                  ? t("statusTransitions.changed", {
                      previous: domainEnumLabel("complaint_status", transition.previous_status),
                      next: domainEnumLabel("complaint_status", transition.new_status),
                    })
                  : t("statusTransitions.registered")}
              </p>
              <p className={styles.meta}>
                <time dateTime={transition.changed_at}>{formatDateTime(transition.changed_at)}</time>
                {isStaffView(transition) && transition.changed_by_display_name && (
                  <> · {t("statusTransitions.changedBy", { name: transition.changed_by_display_name })}</>
                )}
              </p>
              {isStaffView(transition) && transition.transition_reason && (
                <blockquote className={styles.reason}>
                  <span className={styles.reasonLabel}>{t("statusTransitions.reason")}</span>
                  {transition.transition_reason}
                </blockquote>
              )}
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
