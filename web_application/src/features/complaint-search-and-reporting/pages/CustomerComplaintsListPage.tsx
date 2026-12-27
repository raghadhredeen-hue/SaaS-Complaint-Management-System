import { FilePlus } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useLocation } from "react-router-dom";

import { ButtonLink } from "../../../design-system/ButtonLink";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { ComplaintListing } from "../components/ComplaintListing";

/**
 * `/my-complaints` (Customer, FR-37): only the customer's own complaints, with search, status and date filters.
 *
 * Sprint 3 (complaint submission): the list by order and page; search and filters return with Sprint 6.
 */
export function CustomerComplaintsListPage() {
  const { t } = useTranslation();
  const location = useLocation();
  const submittedReference = (location.state as { submittedReference?: string } | null)?.submittedReference;

  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <h1>{t("complaints.customerTitle")}</h1>
        <ButtonLink to="/my-complaints/new" variant="primary" icon={FilePlus}>{t("layout.newComplaint")}</ButtonLink>
      </header>
      {submittedReference && (
        <p role="status" className={pageStyles.statusMessage}>{t("submission.received", { reference: submittedReference })}</p>
      )}
      <ComplaintListing emptyMessage={t("complaints.customerEmpty")} />
    </section>
  );
}
