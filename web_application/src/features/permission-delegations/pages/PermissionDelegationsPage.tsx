import { Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import { PermissionCode } from "../../../api-client/generated";
import { Button } from "../../../design-system/Button";
import { ChoiceDialog } from "../../../design-system/ChoiceDialog";
import tableStyles from "../../../design-system/DataTable.module.css";
import { EmptyState } from "../../../design-system/EmptyState";
import { IconButton } from "../../../design-system/IconButton";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TableContainer } from "../../../design-system/TableContainer";
import { useToast } from "../../../design-system/Toasts";
import { useDateFormatting } from "../../../localization/useDateFormatting";
import { useEmployeeAccounts } from "../../user-accounts/hooks/useEmployeeAccounts";
import { useGrantPriorityDelegation, usePermissionDelegations, useRevokeDelegation } from "../hooks/usePermissionDelegations";

/**
 * `/workspace/settings/permission-delegations` (Tenant Admin). Setting a complaint's priority is the
 * tenant admin's; here they let chosen employees do it too, on the complaints assigned to them.
 */
export function PermissionDelegationsPage() {
  const { t } = useTranslation();
  const { formatDateTime } = useDateFormatting();
  const delegations = usePermissionDelegations();
  const employees = useEmployeeAccounts({ enabled: true });
  const grant = useGrantPriorityDelegation();
  const revoke = useRevokeDelegation();
  const [isGranting, setIsGranting] = useState(false);
  const showToast = useToast();
  const nameOf = (accountId: string) => employees.data?.find((item) => item.account_id === accountId)?.display_name ?? "—";
  const priorityDelegations = (delegations.data ?? []).filter((item) => item.permission_code === PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN);
  const delegateIds = new Set(priorityDelegations.map((item) => item.delegate_account_id));

  if (delegations.isPending || employees.isPending) return <LoadingSkeleton shape="table" />;

  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("permissionDelegations.title")}</h1>
          <p className={pageStyles.intro}>{t("permissionDelegations.intro")}</p>
        </div>
        <Button variant="primary" icon={Plus} onClick={() => setIsGranting(true)}>{t("permissionDelegations.add")}</Button>
      </header>

      {revoke.error && <ErrorNotice message={t(`apiErrors.${apiErrorCode(revoke.error)}`)} />}

      {priorityDelegations.length ? (
        <TableContainer>
        <table className={tableStyles.table}>
          <thead>
            <tr>
              <th>{t("permissionDelegations.employee")}</th>
              <th>{t("permissionDelegations.grantedAt")}</th>
              <th><span className="visually-hidden">{t("layout.actions")}</span></th>
            </tr>
          </thead>
          <tbody>
            {priorityDelegations.map((delegation) => (
              <tr key={delegation.permission_delegation_id}>
                <td>{nameOf(delegation.delegate_account_id)}</td>
                <td>{formatDateTime(delegation.granted_at)}</td>
                <td className={tableStyles.rowActions}>
                  <IconButton
                    icon={Trash2}
                    variant="destructive"
                    label={t("permissionDelegations.revoke")}
                    disabled={revoke.isPending}
                    onClick={() =>
                      revoke.mutate(delegation.permission_delegation_id, {
                        onSuccess: () => showToast(t("permissionDelegations.revoked", { name: nameOf(delegation.delegate_account_id) })),
                      })
                    }
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        </TableContainer>
      ) : (
        <EmptyState message={t("permissionDelegations.empty")} />
      )}

      <ChoiceDialog
        isOpen={isGranting}
        title={t("permissionDelegations.add")}
        label={t("permissionDelegations.employee")}
        placeholder={t("assignment.chooseEmployee")}
        confirmLabel={t("classification.save")}
        cancelLabel={t("classification.cancel")}
        options={(employees.data ?? [])
          .filter((item) => !delegateIds.has(item.account_id))
          .map((item) => ({ value: item.account_id, label: item.display_name }))}
        isSending={grant.isPending}
        errorMessage={grant.error ? t(`apiErrors.${apiErrorCode(grant.error)}`) : undefined}
        onConfirm={(employeeId) =>
          grant.mutate(employeeId, {
            onSuccess: () => {
              setIsGranting(false);
              showToast(t("permissionDelegations.granted", { name: nameOf(employeeId) }));
            },
          })
        }
        onClose={() => setIsGranting(false)}
      />
    </section>
  );
}
