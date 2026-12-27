import { ArrowLeftRight, Check, Pause, Pencil, Play, Plus, X } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import {
  TenantAccessStatus,
  type TenantAccountResponse,
  type TenantCreationRequest,
} from "../../../api-client/generated";
import { Button } from "../../../design-system/Button";
import tableStyles from "../../../design-system/DataTable.module.css";
import { EmptyState } from "../../../design-system/EmptyState";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { IconButton } from "../../../design-system/IconButton";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import { ModalDialog } from "../../../design-system/ModalDialog";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TableContainer } from "../../../design-system/TableContainer";
import { useToast } from "../../../design-system/Toasts";
import { NARROW_SCREEN_QUERY, useMediaQuery } from "../../../design-system/useMediaQuery";
import { SearchInput } from "../../../design-system/SearchInput";
import { formatDateByLanguage } from "../../../localization/formatDateAndNumberByLanguage";
import { normalizeSearchText } from "../../../localization/normalizeSearchText";
import { TenantAccessStatusBadge } from "../components/TenantAccessStatusBadge";
import { TenantAccountForm } from "../components/TenantAccountForm";
import { TenantNameForm } from "../components/TenantNameForm";
import { TenantPlanForm } from "../components/TenantPlanForm";
import { TenantRejectionForm } from "../components/TenantRejectionForm";
import { useSubscriptionPlans } from "../hooks/useSubscriptionPlans";
import {
  useCreateTenantAccount,
  useRejectTenantRegistration,
  useReviseTenantAccount,
  useTenantAccounts,
} from "../hooks/useTenantAccounts";
import { planName } from "../subscriptionPlanTexts";
import styles from "./TenantAccountsPage.module.css";

/**
 * `/platform/tenants` (Super admin, FR-01). The organizations of the platform, those waiting for approval first.
 * The super admin approves a self-registered organization (its administrator is emailed), suspends an active one
 * (after a confirmation: all its accounts are refused from their next request), reactivates a suspended one,
 * changes the registered name, and creates an organization with its first administrator and time zone.
 * Each organization shows its subscription plan, changed with "Change plan" (FR-02). A pending registration can be
 * rejected with a reason: its administrator is emailed it, and the organization and its database are deleted.
 * A table on wide screens, cards on phones.
 */
type DialogState =
  | { kind: "closed" }
  | { kind: "create" }
  | { kind: "rename"; tenant: TenantAccountResponse }
  | { kind: "suspend"; tenant: TenantAccountResponse }
  | { kind: "changePlan"; tenant: TenantAccountResponse }
  | { kind: "reject"; tenant: TenantAccountResponse };

export function TenantAccountsPage() {
  const { t, i18n } = useTranslation();
  const isNarrow = useMediaQuery(NARROW_SCREEN_QUERY);
  const tenants = useTenantAccounts();
  const createTenant = useCreateTenantAccount();
  const reviseTenant = useReviseTenantAccount();
  const rejectTenant = useRejectTenantRegistration();
  const plans = useSubscriptionPlans();
  const showToast = useToast();
  const [dialog, setDialog] = useState<DialogState>({ kind: "closed" });
  const [searchText, setSearchText] = useState("");

  function openDialog(next: DialogState) {
    createTenant.reset();
    reviseTenant.reset();
    rejectTenant.reset();
    setDialog(next);
  }

  function changeStatus(tenant: TenantAccountResponse, accessStatus: TenantAccessStatus, message: string) {
    reviseTenant.mutate(
      { tenantId: tenant.tenant_id, requestBody: { access_status: accessStatus } },
      { onSuccess: () => { setDialog({ kind: "closed" }); showToast(t(message, { name: tenant.display_name })); } },
    );
  }

  function create(values: TenantCreationRequest) {
    createTenant.mutate(values, {
      onSuccess: (created) => {
        setDialog({ kind: "closed" });
        showToast(t("platform.created", { name: created.display_name, email: values.tenant_admin_email }));
      },
    });
  }

  function rename(tenant: TenantAccountResponse, displayName: string) {
    reviseTenant.mutate(
      { tenantId: tenant.tenant_id, requestBody: { display_name: displayName } },
      { onSuccess: () => { setDialog({ kind: "closed" }); showToast(t("platform.renamed")); } },
    );
  }

  function changePlan(tenant: TenantAccountResponse, subscriptionPlanId: string) {
    const plan = plans.data?.find((candidate) => candidate.subscription_plan_id === subscriptionPlanId);
    reviseTenant.mutate(
      { tenantId: tenant.tenant_id, requestBody: { subscription_plan_id: subscriptionPlanId } },
      {
        onSuccess: () => {
          setDialog({ kind: "closed" });
          showToast(t("platform.planChanged", { name: tenant.display_name, plan: plan ? planName(plan, i18n.language) : "" }));
        },
      },
    );
  }

  function reject(tenant: TenantAccountResponse, reason: string) {
    rejectTenant.mutate(
      { tenantId: tenant.tenant_id, reason },
      { onSuccess: () => { setDialog({ kind: "closed" }); showToast(t("platform.rejected")); } },
    );
  }

  if (tenants.isPending || plans.isPending) return <LoadingSkeleton shape="table" />;

  const dialogError = createTenant.error ?? reviseTenant.error ?? rejectTenant.error;
  const defaultPlan = plans.data?.find((plan) => plan.is_default);
  const planOf = (tenant: TenantAccountResponse) => {
    const plan = plans.data?.find((candidate) => candidate.subscription_plan_id === tenant.subscription_plan_id);
    return plan ? planName(plan, i18n.language) : "—";
  };
  const registeredOn = (tenant: TenantAccountResponse) =>
    tenant.registered_at ? formatDateByLanguage(tenant.registered_at, i18n.language) : "—";
  const createdBy = (tenant: TenantAccountResponse) =>
    t(`platform.source.${tenant.registration_source}`);
  const normalizedSearch = normalizeSearchText(searchText);
  const filteredTenants = tenants.data?.filter((tenant) => {
    if (!normalizedSearch) return true;
    return [
      tenant.display_name,
      tenant.tenant_slug,
      planOf(tenant),
      t(`platform.accessStatus.${tenant.access_status}`),
      registeredOn(tenant),
      createdBy(tenant),
    ].some((value) => normalizeSearchText(value ?? "").includes(normalizedSearch));
  }) ?? [];
  const actions = (tenant: TenantAccountResponse) => {
    const renameButton = <IconButton icon={Pencil} label={t("platform.rename")} onClick={() => openDialog({ kind: "rename", tenant })} />;
    const changePlanButton = (
      <IconButton icon={ArrowLeftRight} label={t("platform.changePlan")} onClick={() => openDialog({ kind: "changePlan", tenant })} />
    );
    switch (tenant.access_status) {
      case TenantAccessStatus.PENDING_APPROVAL:
        return (
          <>
            {changePlanButton}
            <Button variant="secondary" icon={X} onClick={() => openDialog({ kind: "reject", tenant })}>{t("platform.reject")}</Button>
            <Button variant="primary" icon={Check} disabled={reviseTenant.isPending}
              onClick={() => changeStatus(tenant, TenantAccessStatus.ACTIVE, "platform.approved")}>
              {t("platform.approve")}
            </Button>
          </>
        );
      case TenantAccessStatus.ACTIVE:
        return (
          <>
            {changePlanButton}
            {renameButton}
            <IconButton icon={Pause} label={t("platform.suspend")} onClick={() => openDialog({ kind: "suspend", tenant })} />
          </>
        );
      case TenantAccessStatus.SUSPENDED:
        return (
          <>
            {changePlanButton}
            {renameButton}
            <IconButton icon={Play} label={t("platform.reactivate")} disabled={reviseTenant.isPending}
              onClick={() => changeStatus(tenant, TenantAccessStatus.ACTIVE, "platform.reactivated")} />
          </>
        );
      default:
        return <>{changePlanButton}{renameButton}</>;
    }
  };
  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("platform.tenantsTitle")}</h1>
          <p className={pageStyles.intro}>{t("platform.tenantsIntro")}</p>
        </div>
        <Button variant="primary" icon={Plus} onClick={() => openDialog({ kind: "create" })}>{t("platform.addTenant")}</Button>
      </header>

      {tenants.isError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(tenants.error)}`)} />}
      {plans.isError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(plans.error)}`)} />}
      {dialog.kind === "closed" && reviseTenant.error && <ErrorNotice message={t(`apiErrors.${apiErrorCode(reviseTenant.error)}`)} />}
      {(tenants.data?.length ?? 0) > 0 && (
        <SearchInput label={t("search.tenants")} value={searchText} onChange={setSearchText} focusShortcut />
      )}

      {!tenants.data?.length ? (
        <EmptyState message={t("platform.empty")} />
      ) : filteredTenants.length === 0 ? (
        <EmptyState message={t("search.noResults")} />
      ) : isNarrow ? (
        <ul className={styles.cards}>
          {filteredTenants.map((tenant) => (
            <li
              key={tenant.tenant_id}
              className={styles.card}
              onDoubleClick={() => openDialog({ kind: "rename", tenant })}
              title={t("platform.rename")}
            >
              <div className={styles.cardTop}>
                <div>
                  <div className={styles.cardName}>{tenant.display_name}</div>
                  <div><span className={styles.slug} dir="ltr">{tenant.tenant_slug}</span></div>
                </div>
                <TenantAccessStatusBadge status={tenant.access_status} />
              </div>
              <div className={styles.cardBottom}>
                <span>{t("platform.planInline", { plan: planOf(tenant) })} · {registeredOn(tenant)} · {createdBy(tenant)}</span>
                <span className={styles.cardActions}>{actions(tenant)}</span>
              </div>
            </li>
          ))}
        </ul>
      ) : (
        <TableContainer>
          <table className={tableStyles.table}>
            <thead>
              <tr>
                <th>{t("platform.registeredName")}</th>
                <th>{t("platform.address")}</th>
                <th>{t("platform.status")}</th>
                <th>{t("platform.plan")}</th>
                <th>{t("platform.registeredAt")}</th>
                <th>{t("platform.createdBy")}</th>
                <th><span className="visually-hidden">{t("layout.actions")}</span></th>
              </tr>
            </thead>
            <tbody>
              {filteredTenants.map((tenant) => (
                <tr
                  key={tenant.tenant_id}
                  onDoubleClick={() => openDialog({ kind: "rename", tenant })}
                  title={t("platform.rename")}
                >
                  <td><strong>{tenant.display_name}</strong></td>
                  <td className={tableStyles.nowrapCell}><span className={styles.slug} dir="ltr">{tenant.tenant_slug}</span></td>
                  <td><TenantAccessStatusBadge status={tenant.access_status} /></td>
                  <td>{planOf(tenant)}</td>
                  <td>{registeredOn(tenant)}</td>
                  <td className={tableStyles.nowrapCell}>{createdBy(tenant)}</td>
                  <td className={tableStyles.rowActions}>{actions(tenant)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableContainer>
      )}

      <ModalDialog isOpen={dialog.kind === "create"} title={t("platform.addTenant")} onClose={() => setDialog({ kind: "closed" })}>
        {dialogError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(dialogError)}`)} />}
        <TenantAccountForm
          defaultPlanName={defaultPlan ? planName(defaultPlan, i18n.language) : undefined}
          isSaving={createTenant.isPending}
          onSubmit={create}
          onCancel={() => setDialog({ kind: "closed" })}
        />
      </ModalDialog>

      <ModalDialog isOpen={dialog.kind === "rename"} title={t("platform.rename")} onClose={() => setDialog({ kind: "closed" })}>
        {dialogError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(dialogError)}`)} />}
        {dialog.kind === "rename" && (
          <TenantNameForm
            key={dialog.tenant.tenant_id}
            initialName={dialog.tenant.display_name}
            isSaving={reviseTenant.isPending}
            onSubmit={(displayName) => rename(dialog.tenant, displayName)}
            onCancel={() => setDialog({ kind: "closed" })}
          />
        )}
      </ModalDialog>

      <ModalDialog isOpen={dialog.kind === "changePlan"} title={t("platform.changePlan")} onClose={() => setDialog({ kind: "closed" })}>
        {dialogError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(dialogError)}`)} />}
        {dialog.kind === "changePlan" && (
          <TenantPlanForm
            key={dialog.tenant.tenant_id}
            plans={plans.data ?? []}
            initialPlanId={dialog.tenant.subscription_plan_id}
            isSaving={reviseTenant.isPending}
            onSubmit={(subscriptionPlanId) => changePlan(dialog.tenant, subscriptionPlanId)}
            onCancel={() => setDialog({ kind: "closed" })}
          />
        )}
      </ModalDialog>

      <ModalDialog
        isOpen={dialog.kind === "reject"}
        title={dialog.kind === "reject" ? t("platform.rejectTitle", { name: dialog.tenant.display_name }) : ""}
        onClose={() => setDialog({ kind: "closed" })}
      >
        {dialogError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(dialogError)}`)} />}
        {dialog.kind === "reject" && (
          <TenantRejectionForm
            key={dialog.tenant.tenant_id}
            tenant={dialog.tenant}
            isSending={rejectTenant.isPending}
            onSubmit={(reason) => reject(dialog.tenant, reason)}
            onCancel={() => setDialog({ kind: "closed" })}
          />
        )}
      </ModalDialog>

      <ModalDialog isOpen={dialog.kind === "suspend"} title={t("platform.suspendConfirmTitle")} onClose={() => setDialog({ kind: "closed" })}>
        {dialogError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(dialogError)}`)} />}
        {dialog.kind === "suspend" && (
          <>
            <p className={styles.confirmText}>{t("platform.suspendConfirm", { name: dialog.tenant.display_name })}</p>
            <div className={pageStyles.formActions}>
              <Button variant="secondary" onClick={() => setDialog({ kind: "closed" })}>{t("platform.cancel")}</Button>
              <Button variant="destructive" icon={Pause} disabled={reviseTenant.isPending}
                onClick={() => changeStatus(dialog.tenant, TenantAccessStatus.SUSPENDED, "platform.suspended")}>
                {t("platform.suspend")}
              </Button>
            </div>
          </>
        )}
      </ModalDialog>
    </section>
  );
}
