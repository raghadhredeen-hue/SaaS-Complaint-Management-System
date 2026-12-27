import { Package } from "lucide-react";
import { useTranslation } from "react-i18next";

import { IconSize } from "./iconSize";
import styles from "./Notice.module.css";

/** The one empty state: a faded icon and a message. Without a message, the general "no data found". */
export function EmptyState({ message }: { message?: string }) {
  const { t } = useTranslation();
  return (
    <div className={styles.empty}>
      <Package size={IconSize.emptyState} className={styles.emptyIcon} aria-hidden="true" />
      <p>{message ?? t("emptyState.noData")}</p>
    </div>
  );
}
