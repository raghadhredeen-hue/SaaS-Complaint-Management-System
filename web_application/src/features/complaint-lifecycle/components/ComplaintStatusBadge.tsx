import { ComplaintStatus } from "../../../api-client/generated";
import { useDomainEnumLabels } from "../../../localization/domainEnumLabels";
import styles from "./ComplaintStatusBadge.module.css";

/** The one place that gives each status its tone; a new status fails type-checking until it gets one. */
const TONE_OF_STATUS: Record<ComplaintStatus, "info" | "warning" | "success" | "neutral"> = {
  [ComplaintStatus.NEW]: "info",
  [ComplaintStatus.IN_PROGRESS]: "warning",
  [ComplaintStatus.RESOLVED]: "success",
  [ComplaintStatus.CLOSED]: "neutral",
};

export function ComplaintStatusBadge({ status }: { status: ComplaintStatus }) {
  const domainEnumLabel = useDomainEnumLabels();
  return <span className={`${styles.badge} ${styles[TONE_OF_STATUS[status]]}`}>{domainEnumLabel("complaint_status", status)}</span>;
}
