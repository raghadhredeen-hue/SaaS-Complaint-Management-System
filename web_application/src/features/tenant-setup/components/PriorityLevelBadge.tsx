import type { CSSProperties } from "react";
import { useTranslation } from "react-i18next";

import type { PriorityLevelResponse } from "../../../api-client/generated";
import { localizedName } from "../localizedName";
import styles from "./PriorityLevelBadge.module.css";

/**
 * Shows a tenant priority level (ADR-016): its name in the interface language and
 * the color of its urgency rank. Open/Closed: a new level needs no change here.
 */
interface PriorityLevelBadgeProps {
  level: Pick<PriorityLevelResponse, "name_ar" | "name_en" | "urgency_rank">;
}

export function PriorityLevelBadge({ level }: PriorityLevelBadgeProps) {
  const { i18n } = useTranslation();
  const rankColor = level.urgency_rank ? `var(--priority-rank-${level.urgency_rank})` : "var(--priority-rank-inactive)";

  return (
    <span className={styles.badge} style={{ "--priority-badge-color": rankColor } as CSSProperties}>
      {localizedName(level, i18n.language)}
    </span>
  );
}
