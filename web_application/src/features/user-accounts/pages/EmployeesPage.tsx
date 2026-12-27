import { Pencil, UserCheck, UserPlus, UserX } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode, apiErrorDetails } from "../../../api-client/apiErrorCode";
import type {
  DepartmentResponse,
  EmployeeAccountCreationRequest,
  EmployeeAccountResponse,
  RoleResponse,
} from "../../../api-client/generated";
import { Button } from "../../../design-system/Button";
import tableStyles from "../../../design-system/DataTable.module.css";
import { EmptyState } from "../../../design-system/EmptyState";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { IconButton } from "../../../design-system/IconButton";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import { ModalDialog } from "../../../design-system/ModalDialog";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { SearchInput } from "../../../design-system/SearchInput";
import { TableContainer } from "../../../design-system/TableContainer";
import { useToast } from "../../../design-system/Toasts";
import { NARROW_SCREEN_QUERY, useMediaQuery } from "../../../design-system/useMediaQuery";
import { useRoles } from "../../roles-and-permissions/hooks/useRoles";
import { useDepartments } from "../../tenant-setup/hooks/useDepartments";
import { localizedName } from "../../tenant-setup/localizedName";
import { normalizeSearchText } from "../../../localization/normalizeSearchText";
import { EmployeeAccountForm } from "../components/EmployeeAccountForm";
import {
  useCreateEmployeeAccount,
  useDeactivateEmployeeAccount,
  useEmployeeAccounts,
  useReactivateEmployeeAccount,
  useReviseEmployeeAccount,
} from "../hooks/useEmployeeAccounts";
import styles from "./EmployeesPage.module.css";

/**
 * `/workspace/settings/employees` (Tenant Admin, FR-06). The tenant admin adds employees and edits their name,
 * department, role (FR-07) and language. A new employee gets a "set your password" link by email (valid 72 hours); the email
 * is the login name and never changes. The tenant admin also deactivates an employee (after a confirmation; refused
 * while a complaint that is not closed is theirs) and reactivates one. A table on wide screens, cards on phones.
 */
type EditorState = { mode: "closed" } | { mode: "create" } | { mode: "revise"; employee: EmployeeAccountResponse };

const LANGUAGE_NAMES: Record<string, string> = { ar: "العربية", en: "English" };

export function EmployeesPage() {
  const { t, i18n } = useTranslation();
  const isNarrow = useMediaQuery(NARROW_SCREEN_QUERY);
  const employees = useEmployeeAccounts({ enabled: true, includeInactive: true });
  const departments = useDepartments({ includeInactive: true });
  const roles = useRoles();
  const createEmployee = useCreateEmployeeAccount();
  const reviseEmployee = useReviseEmployeeAccount();
  const deactivateEmployee = useDeactivateEmployeeAccount();
  const reactivateEmployee = useReactivateEmployeeAccount();
  const showToast = useToast();
  const [editor, setEditor] = useState<EditorState>({ mode: "closed" });
  const [searchText, setSearchText] = useState("");
  const [pendingDeactivation, setPendingDeactivation] = useState<EmployeeAccountResponse | null>(null);
  const lastError = createEmployee.error ?? reviseEmployee.error;

  function departmentName(departmentId: string | null | undefined): string {
    const department = departments.data?.find((item: DepartmentResponse) => item.department_id === departmentId);
    return department ? localizedName(department, i18n.language) : "—";
  }

  function roleName(roleId: string | null | undefined): string {
    const role = roles.data?.find((item: RoleResponse) => item.role_id === roleId);
    return role ? localizedName(role, i18n.language) : "—";
  }

  // A refused reactivation is shown until the tenant admin does something else on the page.
  function openEditor(next: EditorState) {
    createEmployee.reset();
    reviseEmployee.reset();
    reactivateEmployee.reset();
    setEditor(next);
  }

  function submitForm(values: EmployeeAccountCreationRequest) {
    if (editor.mode === "revise") {
      const { display_name, department_id, role_id, preferred_language } = values;
      reviseEmployee.mutate(
        { employeeAccountId: editor.employee.account_id, requestBody: { display_name, department_id, role_id, preferred_language } },
        { onSuccess: () => { setEditor({ mode: "closed" }); showToast(t("employees.saved")); } },
      );
    } else {
      createEmployee.mutate(values, {
        onSuccess: (created) => {
          setEditor({ mode: "closed" });
          showToast(t("employees.created", { name: created.display_name, email: created.email }));
        },
      });
    }
  }

  function openDeactivation(employee: EmployeeAccountResponse) {
    deactivateEmployee.reset();
    reactivateEmployee.reset();
    setPendingDeactivation(employee);
  }

  function search(text: string) {
    reactivateEmployee.reset();
    setSearchText(text);
  }

  function deactivate(employee: EmployeeAccountResponse) {
    deactivateEmployee.mutate(employee.account_id, {
      onSuccess: () => {
        setPendingDeactivation(null);
        showToast(t("employees.deactivated", { name: employee.display_name }));
      },
    });
  }

  function reactivate(employee: EmployeeAccountResponse) {
    reactivateEmployee.mutate(employee.account_id, {
      onSuccess: () => showToast(t("employees.reactivated", { name: employee.display_name })),
    });
  }

  if (employees.isPending || departments.isPending || roles.isPending) return <LoadingSkeleton shape="table" />;

  const errorCode = lastError ? apiErrorCode(lastError) : null;
  // The registration text speaks to a customer; here the tenant admin chose an email that is taken.
  // The plan's limit (step 7b) names its maximum: `details.maximum`.
  const errorMessage = errorCode === "email_already_registered"
    ? t("employees.emailTaken")
    : errorCode && t(`apiErrors.${errorCode}`, apiErrorDetails(lastError));
  // An inactive employee is not edited; they are reactivated first.
  const rowActions = (employee: EmployeeAccountResponse) => employee.is_active ? (
    <>
      <IconButton icon={Pencil} label={t("employees.edit")} onClick={() => openEditor({ mode: "revise", employee })} />
      <IconButton icon={UserX} variant="destructive" label={t("employees.deactivate")} onClick={() => openDeactivation(employee)} />
    </>
  ) : (
    <IconButton
      icon={UserCheck}
      label={t("employees.reactivate")}
      disabled={reactivateEmployee.isPending}
      onClick={() => reactivate(employee)}
    />
  );
  const editOnDoubleClick = (employee: EmployeeAccountResponse) =>
    employee.is_active ? () => openEditor({ mode: "revise", employee }) : undefined;
  const statusLabel = (employee: EmployeeAccountResponse) =>
    employee.is_active ? t("employees.active") : t("employees.inactive");
  const deactivationRefusal = deactivateEmployee.error && pendingDeactivation
    ? apiErrorCode(deactivateEmployee.error) === "employee_has_unclosed_assigned_complaints"
      ? t("employees.deactivateRefused", {
        name: pendingDeactivation.display_name,
        count: Number(apiErrorDetails(deactivateEmployee.error).unclosed_assigned_complaint_count ?? 0),
      })
      : t(`apiErrors.${apiErrorCode(deactivateEmployee.error)}`)
    : null;
  const normalizedSearch = normalizeSearchText(searchText);
  const filteredEmployees = employees.data?.filter((employee) => {
    if (!normalizedSearch) return true;
    return [
      employee.display_name,
      employee.email,
      departmentName(employee.department_id),
      roleName(employee.role_id),
      LANGUAGE_NAMES[employee.preferred_language],
    ].some((value) => normalizeSearchText(value ?? "").includes(normalizedSearch));
  }) ?? [];

  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("employees.title")}</h1>
          <p className={pageStyles.intro}>{t("employees.intro")}</p>
        </div>
        <Button variant="primary" icon={UserPlus} onClick={() => openEditor({ mode: "create" })}>{t("employees.add")}</Button>
      </header>

      {employees.isError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(employees.error)}`)} />}
      {reactivateEmployee.isError && (
        <ErrorNotice message={t(`apiErrors.${apiErrorCode(reactivateEmployee.error)}`, apiErrorDetails(reactivateEmployee.error))} />
      )}
      {(employees.data?.length ?? 0) > 0 && (
        <SearchInput label={t("search.employees")} value={searchText} onChange={search} focusShortcut />
      )}

      {!employees.data?.length ? (
        <EmptyState message={t("employees.empty")} />
      ) : filteredEmployees.length === 0 ? (
        <EmptyState message={t("search.noResults")} />
      ) : isNarrow ? (
        <ul className={styles.cards}>
          {filteredEmployees.map((employee) => (
            <li
              key={employee.account_id}
              className={employee.is_active ? styles.card : `${styles.card} ${styles.inactiveCard}`}
              onDoubleClick={editOnDoubleClick(employee)}
              title={employee.is_active ? t("employees.edit") : undefined}
            >
              <div className={styles.cardTop}>
                <div>
                  <div className={styles.cardName}>{employee.display_name}</div>
                  <div><span dir="ltr" className={styles.email}>{employee.email}</span></div>
                </div>
                <div className={styles.cardActions}>{rowActions(employee)}</div>
              </div>
              <div className={styles.cardDetails}>
                <span>{statusLabel(employee)}</span>
                <span>{departmentName(employee.department_id)}</span>
                <span>{roleName(employee.role_id)}</span>
                <span>{LANGUAGE_NAMES[employee.preferred_language]}</span>
              </div>
            </li>
          ))}
        </ul>
      ) : (
        <TableContainer>
          <table className={tableStyles.table}>
            <thead>
              <tr>
                <th>{t("employees.displayName")}</th>
                <th>{t("employees.email")}</th>
                <th>{t("employees.department")}</th>
                <th>{t("employees.role")}</th>
                <th>{t("employees.languageColumn")}</th>
                <th>{t("employees.status")}</th>
                <th><span className="visually-hidden">{t("layout.actions")}</span></th>
              </tr>
            </thead>
            <tbody>
              {filteredEmployees.map((employee) => (
                <tr
                  key={employee.account_id}
                  className={employee.is_active ? undefined : tableStyles.inactiveRow}
                  onDoubleClick={editOnDoubleClick(employee)}
                  title={employee.is_active ? t("employees.edit") : undefined}
                >
                  <td><strong>{employee.display_name}</strong></td>
                  <td><span dir="ltr" className={styles.email}>{employee.email}</span></td>
                  <td>{departmentName(employee.department_id)}</td>
                  <td>{roleName(employee.role_id)}</td>
                  <td>{LANGUAGE_NAMES[employee.preferred_language]}</td>
                  <td>{statusLabel(employee)}</td>
                  <td className={tableStyles.rowActions}>{rowActions(employee)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableContainer>
      )}

      <ModalDialog
        isOpen={editor.mode !== "closed"}
        title={editor.mode === "revise" ? t("employees.edit") : t("employees.add")}
        onClose={() => setEditor({ mode: "closed" })}
      >
        {errorMessage && <ErrorNotice message={errorMessage} />}
        <EmployeeAccountForm
          key={editor.mode === "revise" ? editor.employee.account_id : editor.mode}
          initialEmployee={editor.mode === "revise" ? editor.employee : undefined}
          departments={departments.data ?? []}
          roles={roles.data ?? []}
          isSaving={createEmployee.isPending || reviseEmployee.isPending}
          onSubmit={submitForm}
          onCancel={() => setEditor({ mode: "closed" })}
        />
      </ModalDialog>

      <ModalDialog
        isOpen={pendingDeactivation !== null}
        title={t("employees.deactivateConfirmTitle")}
        onClose={() => setPendingDeactivation(null)}
      >
        {pendingDeactivation && (
          <>
            {deactivationRefusal && <ErrorNotice message={deactivationRefusal} />}
            <p className={styles.confirmText}>
              {t("employees.deactivateConfirm", { name: pendingDeactivation.display_name })}
            </p>
            <div className={pageStyles.formActions}>
              <Button variant="secondary" onClick={() => setPendingDeactivation(null)}>{t("employees.cancel")}</Button>
              <Button
                variant="destructive"
                icon={UserX}
                disabled={deactivateEmployee.isPending}
                onClick={() => deactivate(pendingDeactivation)}
              >
                {t("employees.deactivate")}
              </Button>
            </div>
          </>
        )}
      </ModalDialog>
    </section>
  );
}
