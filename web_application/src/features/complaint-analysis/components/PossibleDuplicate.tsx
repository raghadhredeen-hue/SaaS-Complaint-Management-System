import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import type { PossibleDuplicateOfResponse } from "../../../api-client/generated";
import badgeStyles from "../../complaint-lifecycle/components/ComplaintStatusBadge.module.css";
import styles from "./PossibleDuplicate.module.css";

/**
 * "Possible duplicate" next to a complaint's status, for the staff: its text is at least 0.90 similar to an earlier
 * complaint of the same customer (the server decides, when the embedding arrives). Nothing clears it.
 */
export function PossibleDuplicateBadge() {
  const { t } = useTranslation();
  return (
    <span className={`${badgeStyles.badge} ${badgeStyles.warning}`} title={t("possibleDuplicate.hint")}>
      {t("possibleDuplicate.badge")}
    </span>
  );
}

/** The badge and the earlier complaint, opened in the list by its reference number (as the similar complaints are). */
export function PossibleDuplicateOf({ original }: { original: PossibleDuplicateOfResponse }) {
  const { t } = useTranslation();
  return (
    <span className={styles.duplicate}>
      <PossibleDuplicateBadge />
      <span>
        {t("possibleDuplicate.of")}{" "}
        <Link
          className={styles.link}
          to={`/workspace/complaints?search=${encodeURIComponent(original.reference_number)}&complaint=${original.complaint_id}`}
        >
          {original.reference_number}
        </Link>
      </span>
    </span>
  );
}
