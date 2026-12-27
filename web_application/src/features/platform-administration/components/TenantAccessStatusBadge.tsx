import { useTranslation } from "react-i18next";

import { TenantAccessStatus } from "../../../api-client/generated";
import styles from "./TenantAccessStatusBadge.module.css";

/** The one place that gives each access status its tone; a new status fails type-checking until it gets one. */
const TONE_OF_STATUS: Record<TenantAccessStatus, "success" | "warning" | "danger" | "neutral"> = {
  [TenantAccessStatus.ACTIVE]: "success",
  [TenantAccessStatus.PENDING_APPROVAL]: "warning",
  [TenantAccessStatus.SUSPENDED]: "danger",
  [TenantAccessStatus.SUBSCRIPTION_EXPIRED]: "neutral",
};

export function TenantAccessStatusBadge({ status }: { status: TenantAccessStatus }) {
  const { t } = useTranslation();
  return <span className={`${styles.badge} ${styles[TONE_OF_STATUS[status]]}`}>{t(`platform.accessStatus.${status}`)}</span>;
}
