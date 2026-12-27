import { Pencil, Plus, Trash2, Users } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";

import { apiErrorCode, apiErrorDetails } from "../../../api-client/apiErrorCode";
import type { RoleDefinitionRequest, RoleResponse } from "../../../api-client/generated";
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
import { localizedName } from "../../tenant-setup/localizedName";
import { PermissionMark } from "../components/PermissionMark";
import { RoleForm } from "../components/RoleForm";
import { useDefineRole, useDeleteRole, useReviseRole, useRolePermissionCodes, useRoles } from "../hooks/useRoles";
import { ROLE_PERMISSION_TEXT_KEYS, orderedRolePermissionCodes } from "../rolePermissionTexts";
import styles from "./RolesAndPermissionsPage.module.css";

/**
 * `/workspace/settings/roles` (Tenant Admin, FR-07). A role is a named choice among the employee's permissions;
 * each employee has one, chosen on the employees page. Deleting a role asks first. The default role cannot be
 * deleted, nor a role that employees still have: the refusal says how many, and leads to the employees page.
 * A table on wide screens, cards on phones.
 */
type EditorState = { mode: "closed" } | { mode: "define" } | { mode: "revise"; role: RoleResponse };
type RefusedDeletion = { role: RoleResponse; employeeCount: number } | null;

export function RolesAndPermissionsPage() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const isNarrow = useMediaQuery(NARROW_SCREEN_QUERY);
  const roles = useRoles();
  const offeredCodes = useRolePermissionCodes();
  const defineRole = useDefineRole();
  const reviseRole = useReviseRole();
  const deleteRole = useDeleteRole();
  const showToast = useToast();
  const [editor, setEditor] = useState<EditorState>({ mode: "closed" });
  const [pendingDeletion, setPendingDeletion] = useState<RoleResponse | null>(null);
  const [refusedDeletion, setRefusedDeletion] = useState<RefusedDeletion>(null);
  const formError = defineRole.error ?? reviseRole.error;

  function openEditor(next: EditorState) {
    defineRole.reset();
    reviseRole.reset();
    setEditor(next);
  }

  function submitForm(values: RoleDefinitionRequest) {
    const closeEditor = { onSuccess: () => { setEditor({ mode: "closed" }); showToast(t("roles.saved")); } };
    if (editor.mode === "revise") {
      reviseRole.mutate({ roleId: editor.role.role_id, requestBody: values }, closeEditor);
    } else {
      defineRole.mutate(values, closeEditor);
    }
  }

  function removeRole(role: RoleResponse) {
    setPendingDeletion(null);
    deleteRole.mutate(role.role_id, {
      onSuccess: () => showToast(t("roles.deleted", { name: localizedName(role, i18n.language) })),
      onError: (error) => {
        if (apiErrorCode(error) === "role_has_employees") {
          setRefusedDeletion({ role, employeeCount: Number(apiErrorDetails(error).employee_count ?? role.employee_count) });
          deleteRole.reset();
        }
      },
    });
  }

  if (roles.isPending || offeredCodes.isPending) return <LoadingSkeleton shape="table" />;

  const permissionCodes = orderedRolePermissionCodes(offeredCodes.data ?? []);
  const defaultRole = roles.data?.find((role) => role.is_default);
  const permissionName = (code: string) => t(`roles.permissions.${ROLE_PERMISSION_TEXT_KEYS[code as keyof typeof ROLE_PERMISSION_TEXT_KEYS]}`);
  const pageError = roles.error ?? offeredCodes.error ?? deleteRole.error;
  const defaultBadge = <span className={styles.defaultBadge}>{t("roles.defaultBadge")}</span>;
  const actions = (role: RoleResponse) => (
    <>
      <IconButton icon={Pencil} label={t("roles.edit")} onClick={() => openEditor({ mode: "revise", role })} />
      {!role.is_default && <IconButton icon={Trash2} label={t("roles.delete")} disabled={deleteRole.isPending} onClick={() => setPendingDeletion(role)} />}
    </>
  );

  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("roles.title")}</h1>
          <p className={pageStyles.intro}>
            {t("roles.intro", { defaultRole: defaultRole ? localizedName(defaultRole, i18n.language) : "" })}
          </p>
        </div>
        <Button variant="primary" icon={Plus} onClick={() => openEditor({ mode: "define" })}>{t("roles.add")}</Button>
      </header>

      {pageError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(pageError)}`)} />}

      {isNarrow ? (
        <ul className={styles.cards}>
          {roles.data?.map((role) => (
            <li
              key={role.role_id}
              className={styles.card}
              onDoubleClick={() => openEditor({ mode: "revise", role })}
              title={t("roles.edit")}
            >
              <div className={styles.cardTop}>
                <div>
                  <div><span className={styles.cardName}>{role.name_ar}</span> {role.is_default && defaultBadge}</div>
                  <div className={styles.cardDetails}>
                    <span>{role.name_en}</span>
                    <span>{t("roles.employeeCountInline", { count: role.employee_count })}</span>
                  </div>
                </div>
                <div className={styles.cardActions}>{actions(role)}</div>
              </div>
              <ul className={styles.cardPermissions}>
                {permissionCodes.map((code) => (
                  <li key={code}><PermissionMark isHeld={role.permission_codes.includes(code)} /> {permissionName(code)}</li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
      ) : (
        <TableContainer>
          <table className={tableStyles.table}>
            <thead>
              <tr>
                <th>{t("roles.nameAr")}</th>
                <th>{t("roles.nameEn")}</th>
                {permissionCodes.map((code) => <th key={code} className={styles.centered}>{permissionName(code)}</th>)}
                <th className={styles.centered}>{t("roles.employeeCount")}</th>
                <th><span className="visually-hidden">{t("layout.actions")}</span></th>
              </tr>
            </thead>
            <tbody>
              {roles.data?.map((role) => (
                <tr
                  key={role.role_id}
                  onDoubleClick={() => openEditor({ mode: "revise", role })}
                  title={t("roles.edit")}
                >
                  <td><strong>{role.name_ar}</strong> {role.is_default && defaultBadge}</td>
                  <td>{role.name_en}</td>
                  {permissionCodes.map((code) => (
                    <td key={code} className={styles.centered}><PermissionMark isHeld={role.permission_codes.includes(code)} /></td>
                  ))}
                  <td className={styles.centered}>{role.employee_count}</td>
                  <td className={tableStyles.rowActions}>{actions(role)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableContainer>
      )}

      <ModalDialog
        isOpen={editor.mode !== "closed"}
        title={editor.mode === "revise" ? t("roles.edit") : t("roles.add")}
        onClose={() => setEditor({ mode: "closed" })}
      >
        {formError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(formError)}`)} />}
        <RoleForm
          key={editor.mode === "revise" ? editor.role.role_id : editor.mode}
          initialRole={editor.mode === "revise" ? editor.role : undefined}
          permissionCodes={permissionCodes}
          isSaving={defineRole.isPending || reviseRole.isPending}
          onSubmit={submitForm}
          onCancel={() => setEditor({ mode: "closed" })}
        />
      </ModalDialog>

      <ModalDialog isOpen={pendingDeletion !== null} title={t("roles.deleteConfirmTitle")} onClose={() => setPendingDeletion(null)}>
        {pendingDeletion && (
          <>
            <p className={styles.confirmText}>
              {t("roles.deleteConfirm", { name: localizedName(pendingDeletion, i18n.language) })}
            </p>
            <div className={pageStyles.formActions}>
              <Button variant="secondary" onClick={() => setPendingDeletion(null)}>{t("roles.cancel")}</Button>
              <Button variant="destructive" icon={Trash2} onClick={() => removeRole(pendingDeletion)}>{t("roles.delete")}</Button>
            </div>
          </>
        )}
      </ModalDialog>

      <ModalDialog isOpen={refusedDeletion !== null} title={t("roles.deleteRefusedTitle")} onClose={() => setRefusedDeletion(null)}>
        {refusedDeletion && (
          <div className={pageStyles.form}>
            <ErrorNotice
              message={t("roles.deleteRefused", {
                name: localizedName(refusedDeletion.role, i18n.language),
                count: refusedDeletion.employeeCount,
              })}
            />
            <div className={pageStyles.formActions}>
              <Button variant="secondary" onClick={() => setRefusedDeletion(null)}>{t("roles.close")}</Button>
              <Button variant="primary" icon={Users} onClick={() => navigate("/workspace/settings/employees")}>
                {t("roles.goToEmployees")}
              </Button>
            </div>
          </div>
        )}
      </ModalDialog>
    </section>
  );
}
