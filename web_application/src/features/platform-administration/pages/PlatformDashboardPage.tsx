import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import tableStyles from "../../../design-system/DataTable.module.css";
import { EmptyState } from "../../../design-system/EmptyState";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TableContainer } from "../../../design-system/TableContainer";
import { NARROW_SCREEN_QUERY, useMediaQuery } from "../../../design-system/useMediaQuery";
import { formatNumberByLanguage } from "../../../localization/formatDateAndNumberByLanguage";
import { usePlatformDashboard } from "../hooks/usePlatformDashboard";
import { useSubscriptionPlans } from "../hooks/useSubscriptionPlans";
import { planName } from "../subscriptionPlanTexts";
import styles from "./PlatformDashboardPage.module.css";

/**
 * `/platform/dashboard` (Super admin, FR-03), the first page after logging in. Two figures: the active
 * organizations (out of all registered), and their complaints since they began; then the active organizations,
 * most complaints first, each with its plan and its complaints (the rows add up to the figure). Complaints are
 * counted, never read. A table on wide screens, cards on phones.
 */
export function PlatformDashboardPage() {
  const { t, i18n } = useTranslation();
  const isNarrow = useMediaQuery(NARROW_SCREEN_QUERY);
  const dashboard = usePlatformDashboard();
  const plans = useSubscriptionPlans();
  const number = (value: number) => formatNumberByLanguage(value, i18n.language);

  if (dashboard.isPending) return <LoadingSkeleton shape="table" />;

  const data = dashboard.data;
  const planOf = (subscriptionPlanId: string | null) => {
    const plan = plans.data?.find((candidate) => candidate.subscription_plan_id === subscriptionPlanId);
    return plan ? planName(plan, i18n.language) : "—";
  };

  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("platformDashboard.title")}</h1>
          <p className={pageStyles.intro}>{t("platformDashboard.intro")}</p>
        </div>
      </header>

      {dashboard.isError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(dashboard.error)}`)} />}

      {data && (
        <>
          <div className={styles.figures}>
            <div className={`${styles.figure} ${styles.activeTenantsFigure}`}>
              <span className={styles.figureLabel}>{t("platformDashboard.activeTenants")}</span>
              <strong className={styles.figureValue}>{number(data.active_tenant_count)}</strong>
              <span className={styles.figureNote}>
                {t("platformDashboard.ofRegistered", { count: data.registered_tenant_count, number: number(data.registered_tenant_count) })}
              </span>
            </div>
            <div className={`${styles.figure} ${styles.complaintsFigure}`}>
              <span className={styles.figureLabel}>{t("platformDashboard.complaints")}</span>
              <strong className={styles.figureValue}>{number(data.complaint_count)}</strong>
              <span className={styles.figureNote}>{t("platformDashboard.complaintsNote")}</span>
            </div>
          </div>

          <h2 className={styles.sectionTitle}>{t("platformDashboard.activeTenantsTitle")}</h2>
          {data.active_tenants.length === 0 ? (
            <EmptyState message={t("platformDashboard.empty")} />
          ) : isNarrow ? (
            <ul className={styles.cards}>
              {data.active_tenants.map((tenant) => (
                <li key={tenant.tenant_id} className={styles.card}>
                  <div className={styles.cardText}>
                    <span className={styles.cardName}>{tenant.display_name}</span>
                    <span dir="ltr" className={styles.slug}>{tenant.tenant_slug}</span>
                    <span className={styles.cardPlan}>{t("platform.planInline", { plan: planOf(tenant.subscription_plan_id) })}</span>
                  </div>
                  <div className={styles.cardCount}>
                    <strong>{number(tenant.complaint_count)}</strong>
                    <span>{t("platformDashboard.complaintsUnit", { count: tenant.complaint_count })}</span>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <TableContainer>
              <table className={tableStyles.table}>
                <thead>
                  <tr>
                    <th>{t("platformDashboard.tenant")}</th>
                    <th>{t("platform.address")}</th>
                    <th>{t("platform.plan")}</th>
                    <th>{t("platformDashboard.complaints")}</th>
                  </tr>
                </thead>
                <tbody>
                  {data.active_tenants.map((tenant) => (
                    <tr key={tenant.tenant_id}>
                      <td><strong>{tenant.display_name}</strong></td>
                      <td><span dir="ltr" className={styles.slug}>{tenant.tenant_slug}</span></td>
                      <td>{planOf(tenant.subscription_plan_id)}</td>
                      <td>{number(tenant.complaint_count)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </TableContainer>
          )}
        </>
      )}
    </section>
  );
}
