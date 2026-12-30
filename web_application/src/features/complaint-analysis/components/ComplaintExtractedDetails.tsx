import { useTranslation } from "react-i18next";

import type { ExtractedComplaintDetailResponse } from "../../../api-client/generated";
import styles from "./ComplaintExtractedDetails.module.css";

const DETAIL_KINDS = ["date", "amount", "number"] as const;

/**
 * The dates, amounts and numbers the analysis found in the complaint's text (FR-40), for the staff, each kind on
 * its own line and each detail as the customer wrote it. Nothing is shown before the analysis or when it found none.
 */
export function ComplaintExtractedDetails({ details }: { details: Array<ExtractedComplaintDetailResponse> }) {
  const { t } = useTranslation();
  return (
    <dl className={styles.details}>
      {DETAIL_KINDS.map((kind) => {
        const texts = details.filter((detail) => detail.detail_kind === kind).map((detail) => detail.detail_text);
        return texts.length === 0 ? null : (
          <div key={kind} className={styles.row}>
            <dt className={styles.kind}>{t(`extractedDetails.${kind}`)}</dt>
            <dd className={styles.values}>
              {texts.map((text) => (
                <bdi key={text} className={styles.value}>{text}</bdi>
              ))}
            </dd>
          </div>
        );
      })}
    </dl>
  );
}
