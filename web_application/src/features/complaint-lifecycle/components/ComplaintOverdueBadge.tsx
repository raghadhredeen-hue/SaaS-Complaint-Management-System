import { useTranslation } from "react-i18next";

import styles from "./ComplaintStatusBadge.module.css";

/** "Overdue" next to a complaint's status, for the staff (FR-34): the server says when (`is_overdue`). */
export function ComplaintOverdueBadge() {
  const { t } = useTranslation();
  return <span className={`${styles.badge} ${styles.danger}`}>{t("complaints.overdue")}</span>;
}
