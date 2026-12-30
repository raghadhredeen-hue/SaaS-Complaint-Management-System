import { useTranslation } from "react-i18next";

import pageStyles from "../../../design-system/PageLayout.module.css";
import { ComplaintListing } from "../components/ComplaintListing";

/**
 * `/workspace/complaints` (Employee: the complaints assigned to them; Tenant Admin: all). Search and filters: FR-20, FR-21.
 * The tenant admin exports what the list matches as CSV (FR-33).
 *
 * Sprint 4 (automatic analysis): the list with each complaint's classification, by order and page. Search, filters
 * and the CSV export return with Sprint 6.
 */
export function ComplaintSearchPage() {
  const { t } = useTranslation();
  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("complaints.staffTitle")}</h1>
          <p className={pageStyles.intro}>{t("complaints.staffIntro")}</p>
        </div>
      </header>
      <ComplaintListing emptyMessage={t("complaints.empty")} />
    </section>
  );
}
