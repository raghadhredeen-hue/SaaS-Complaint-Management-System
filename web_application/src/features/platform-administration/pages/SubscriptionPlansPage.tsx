import { Building2, Pencil, Plus, Star, Trash2 } from "lucide-react";
import { useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";

import { apiErrorCode, apiErrorDetails } from "../../../api-client/apiErrorCode";
import type { SubscriptionPlanDefinitionRequest, SubscriptionPlanResponse } from "../../../api-client/generated";
import { Button } from "../../../design-system/Button";
import tableStyles from "../../../design-system/DataTable.module.css";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { IconButton } from "../../../design-system/IconButton";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import { ModalDialog } from "../../../design-system/ModalDialog";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TableContainer } from "../../../design-system/TableContainer";
import { useToast } from "../../../design-system/Toasts";
import { NARROW_SCREEN_QUERY, useMediaQuery } from "../../../design-system/useMediaQuery";
import { formatNumberByLanguage } from "../../../localization/formatDateAndNumberByLanguage";
import { SubscriptionPlanForm } from "../components/SubscriptionPlanForm";
import {
  useDefineSubscriptionPlan,
  useDeleteSubscriptionPlan,
  useReviseSubscriptionPlan,
  useSubscriptionPlans,
} from "../hooks/useSubscriptionPlans";
import { planName } from "../subscriptionPlanTexts";
import styles from "./SubscriptionPlansPage.module.css";

/**
 * `/platform/subscription-plans` (Super admin, FR-02). Each plan limits an organization's active employees and its
 * complaints a month, or not ("No limit"). One plan is the default, given to every new organization; another becomes
 * the default with the star. Deleting asks first; the default plan cannot be deleted, nor a plan organizations are
 * on: the refusal says how many and leads to the organizations page. A table on wide screens, cards on phones.
 */
type EditorState = { mode: "closed" } | { mode: "define" } | { mode: "revise"; plan: SubscriptionPlanResponse };
type RefusedDeletion = { plan: SubscriptionPlanResponse; tenantCount: number } | null;

export function SubscriptionPlansPage() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const isNarrow = useMediaQuery(NARROW_SCREEN_QUERY);
  const plans = useSubscriptionPlans();
  const definePlan = useDefineSubscriptionPlan();
  const revisePlan = useReviseSubscriptionPlan();
  const deletePlan = useDeleteSubscriptionPlan();
  const showToast = useToast();
  const [editor, setEditor] = useState<EditorState>({ mode: "closed" });
  const [pendingDeletion, setPendingDeletion] = useState<SubscriptionPlanResponse | null>(null);
  const [refusedDeletion, setRefusedDeletion] = useState<RefusedDeletion>(null);
  const formError = definePlan.error ?? (editor.mode === "closed" ? null : revisePlan.error);
  const number = (value: number) => formatNumberByLanguage(value, i18n.language);
  const nameOf = (plan: SubscriptionPlanResponse) => planName(plan, i18n.language);

  function openEditor(next: EditorState) {
    definePlan.reset();
    revisePlan.reset();
    setEditor(next);
  }

  function submitForm(values: SubscriptionPlanDefinitionRequest) {
    const closeEditor = { onSuccess: () => { setEditor({ mode: "closed" }); showToast(t("subscriptionPlans.saved")); } };
    if (editor.mode === "revise") {
      revisePlan.mutate({ subscriptionPlanId: editor.plan.subscription_plan_id, requestBody: values }, closeEditor);
    } else {
      definePlan.mutate(values, closeEditor);
    }
  }

  function makeDefault(plan: SubscriptionPlanResponse) {
    revisePlan.reset();
    revisePlan.mutate(
      { subscriptionPlanId: plan.subscription_plan_id, requestBody: { is_default: true } },
      { onSuccess: () => showToast(t("subscriptionPlans.madeDefault", { name: nameOf(plan) })) },
    );
  }

  function removePlan(plan: SubscriptionPlanResponse) {
    setPendingDeletion(null);
    deletePlan.mutate(plan.subscription_plan_id, {
      onSuccess: () => showToast(t("subscriptionPlans.deleted", { name: nameOf(plan) })),
      onError: (error) => {
        if (apiErrorCode(error) === "subscription_plan_in_use") {
          setRefusedDeletion({ plan, tenantCount: Number(apiErrorDetails(error).tenant_count ?? plan.tenant_count) });
          deletePlan.reset();
        }
      },
    });
  }

  if (plans.isPending) return <LoadingSkeleton shape="table" />;

  const pageError = plans.error ?? deletePlan.error ?? (editor.mode === "closed" ? revisePlan.error : null);
  const limit = (maximum: number | null): ReactNode =>
    maximum === null ? <span className={styles.unlimited}>{t("subscriptionPlans.unlimited")}</span> : number(maximum);
  const tenantCount = (plan: SubscriptionPlanResponse) =>
    t("subscriptionPlans.tenantCount", { count: plan.tenant_count, number: number(plan.tenant_count) });
  const defaultBadge = <span className={styles.defaultBadge}>{t("subscriptionPlans.defaultBadge")}</span>;
  const actions = (plan: SubscriptionPlanResponse) => (
    <>
      <IconButton icon={Pencil} label={t("subscriptionPlans.edit")} onClick={() => openEditor({ mode: "revise", plan })} />
      {!plan.is_default && (
        <>
          <IconButton icon={Star} label={t("subscriptionPlans.makeDefault")} disabled={revisePlan.isPending} onClick={() => makeDefault(plan)} />
          <IconButton icon={Trash2} label={t("subscriptionPlans.delete")} disabled={deletePlan.isPending} onClick={() => setPendingDeletion(plan)} />
        </>
      )}
    </>
  );

  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("subscriptionPlans.title")}</h1>
          <p className={pageStyles.intro}>{t("subscriptionPlans.intro")}</p>
        </div>
        <Button variant="primary" icon={Plus} onClick={() => openEditor({ mode: "define" })}>{t("subscriptionPlans.add")}</Button>
      </header>

      {pageError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(pageError)}`)} />}

      {isNarrow ? (
        <ul className={styles.cards}>
          {plans.data?.map((plan) => (
            <li
              key={plan.subscription_plan_id}
              className={styles.card}
              onDoubleClick={() => openEditor({ mode: "revise", plan })}
              title={t("subscriptionPlans.edit")}
            >
              <div className={styles.cardTop}>
                <span className={styles.cardName}>{nameOf(plan)}</span>
                {plan.is_default && defaultBadge}
              </div>
              <div className={styles.cardDetails}>
                <span>{t("subscriptionPlans.employeesLabel")} {limit(plan.max_active_employee_accounts)}</span>
                <span>{t("subscriptionPlans.complaintsLabel")} {limit(plan.max_complaints_per_month)}</span>
                <span>{tenantCount(plan)}</span>
              </div>
              <div className={styles.cardActions}>{actions(plan)}</div>
            </li>
          ))}
        </ul>
      ) : (
        <TableContainer>
          <table className={tableStyles.table}>
            <thead>
              <tr>
                <th>{t("subscriptionPlans.plan")}</th>
                <th>{t("subscriptionPlans.employeesColumn")}</th>
                <th>{t("subscriptionPlans.complaintsColumn")}</th>
                <th>{t("subscriptionPlans.tenantsColumn")}</th>
                <th><span className="visually-hidden">{t("layout.actions")}</span></th>
              </tr>
            </thead>
            <tbody>
              {plans.data?.map((plan) => (
                <tr
                  key={plan.subscription_plan_id}
                  onDoubleClick={() => openEditor({ mode: "revise", plan })}
                  title={t("subscriptionPlans.edit")}
                >
                  <td><strong>{nameOf(plan)}</strong> {plan.is_default && defaultBadge}</td>
                  <td>{limit(plan.max_active_employee_accounts)}</td>
                  <td>{limit(plan.max_complaints_per_month)}</td>
                  <td>{tenantCount(plan)}</td>
                  <td className={tableStyles.rowActions}>{actions(plan)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableContainer>
      )}

      <ModalDialog
        isOpen={editor.mode !== "closed"}
        title={editor.mode === "revise" ? t("subscriptionPlans.edit") : t("subscriptionPlans.add")}
        onClose={() => setEditor({ mode: "closed" })}
      >
        {formError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(formError)}`)} />}
        <SubscriptionPlanForm
          key={editor.mode === "revise" ? editor.plan.subscription_plan_id : editor.mode}
          initialPlan={editor.mode === "revise" ? editor.plan : undefined}
          isSaving={definePlan.isPending || revisePlan.isPending}
          onSubmit={submitForm}
          onCancel={() => setEditor({ mode: "closed" })}
        />
      </ModalDialog>

      <ModalDialog isOpen={pendingDeletion !== null} title={t("subscriptionPlans.deleteConfirmTitle")} onClose={() => setPendingDeletion(null)}>
        {pendingDeletion && (
          <>
            <p className={styles.confirmText}>{t("subscriptionPlans.deleteConfirm", { name: nameOf(pendingDeletion) })}</p>
            <div className={pageStyles.formActions}>
              <Button variant="secondary" onClick={() => setPendingDeletion(null)}>{t("subscriptionPlans.cancel")}</Button>
              <Button variant="destructive" icon={Trash2} onClick={() => removePlan(pendingDeletion)}>{t("subscriptionPlans.delete")}</Button>
            </div>
          </>
        )}
      </ModalDialog>

      <ModalDialog isOpen={refusedDeletion !== null} title={t("subscriptionPlans.deleteRefusedTitle")} onClose={() => setRefusedDeletion(null)}>
        {refusedDeletion && (
          <div className={pageStyles.form}>
            <ErrorNotice
              message={t("subscriptionPlans.deleteRefused", {
                name: nameOf(refusedDeletion.plan),
                count: refusedDeletion.tenantCount,
                number: number(refusedDeletion.tenantCount),
              })}
            />
            <div className={pageStyles.formActions}>
              <Button variant="secondary" onClick={() => setRefusedDeletion(null)}>{t("subscriptionPlans.close")}</Button>
              <Button variant="primary" icon={Building2} onClick={() => navigate("/platform/tenants")}>
                {t("subscriptionPlans.goToTenants")}
              </Button>
            </div>
          </div>
        )}
      </ModalDialog>
    </section>
  );
}
