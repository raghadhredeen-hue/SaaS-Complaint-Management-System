import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import { ComplaintStatusBadge } from "../../complaint-lifecycle/components/ComplaintStatusBadge";
import { useSimilarComplaints } from "../hooks/useSimilarComplaints";
import styles from "./SimilarComplaints.module.css";

/**
 * The nearest complaints to this one (FR-35), in the staff's panel: at most three, nearest first, among the
 * complaints this account sees. Each opens in the list by its reference number. The similarity compares the
 * words of the title and description (the current encoder), so it is shown as a percentage, not a verdict.
 */
export function SimilarComplaints({ complaintId }: { complaintId: string }) {
  const { t, i18n } = useTranslation();
  const similar = useSimilarComplaints(complaintId);
  const titleId = `similar-complaints-title-${complaintId}`;
  const percent = new Intl.NumberFormat(i18n.language.startsWith("ar") ? "ar" : "en", { style: "percent", maximumFractionDigits: 0 });

  return (
    <section className={styles.section} aria-labelledby={titleId}>
      <h2 id={titleId} className={styles.title}>{t("similarComplaints.title")}</h2>
      {similar.isPending ? (
        <LoadingSkeleton shape="lines" rows={2} />
      ) : similar.isError ? (
        <ErrorNotice message={t(`apiErrors.${apiErrorCode(similar.error)}`)} />
      ) : !similar.data.is_embedding_available ? (
        <p className={styles.none}>{t("similarComplaints.notYet")}</p>
      ) : similar.data.similar_complaints.length === 0 ? (
        <p className={styles.none}>{t("similarComplaints.none")}</p>
      ) : (
        <ol className={styles.list}>
          {similar.data.similar_complaints.map((item) => (
            <li key={item.complaint_id} className={styles.item}>
              <Link
                className={styles.link}
                to={`/workspace/complaints?search=${encodeURIComponent(item.reference_number)}&complaint=${item.complaint_id}`}
              >
                <span className={styles.reference}>{item.reference_number}</span>
                <span className={styles.itemTitle}>{item.complaint_title}</span>
              </Link>
              <ComplaintStatusBadge status={item.status} />
              <span className={styles.similarity} title={t("similarComplaints.similarityHint")}>
                {t("similarComplaints.similarity", { value: percent.format(item.similarity) })}
              </span>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
