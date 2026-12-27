import { Pencil, Plus, Power, PowerOff } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import type { ComplaintTypeDefinitionRequest, ComplaintTypeResponse } from "../../../api-client/generated";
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
import { ComplaintTypeForm } from "../components/ComplaintTypeForm";
import { PriorityLevelBadge } from "../components/PriorityLevelBadge";
import { useComplaintTypes, useDefineComplaintType, useReviseComplaintType } from "../hooks/useComplaintTypes";
import { useDepartments } from "../hooks/useDepartments";
import { usePriorityLevels } from "../hooks/usePriorityLevels";
import { localizedName } from "../localizedName";
import styles from "./ComplaintTypesPage.module.css";

/**
 * `/workspace/settings/complaint-types` (Tenant Admin, D17). The types a customer may choose when submitting a
 * complaint, each in a department with a priority level. Types are stopped, never deleted (complaints keep theirs).
 * A table on wide screens, cards on phones.
 */
type EditorState = { mode: "closed" } | { mode: "define" } | { mode: "revise"; complaintType: ComplaintTypeResponse };

export function ComplaintTypesPage() {
  const { t, i18n } = useTranslation();
  const complaintTypes = useComplaintTypes({ includeInactive: true });
  const departments = useDepartments({ includeInactive: true });
  const priorityLevels = usePriorityLevels({ includeInactive: true });
  const defineComplaintType = useDefineComplaintType();
  const reviseComplaintType = useReviseComplaintType();
  const showToast = useToast();
  const [editor, setEditor] = useState<EditorState>({ mode: "closed" });
  const isNarrow = useMediaQuery(NARROW_SCREEN_QUERY);
  const lastError = defineComplaintType.error ?? reviseComplaintType.error;

  function submitForm(values: ComplaintTypeDefinitionRequest) {
    const closeEditor = {
      onSuccess: () => {
        setEditor({ mode: "closed" });
        showToast(t("complaintTypes.saved"));
      },
    };
    if (editor.mode === "revise") {
      reviseComplaintType.mutate({ complaintTypeId: editor.complaintType.complaint_type_id, requestBody: values }, closeEditor);
    } else {
      defineComplaintType.mutate(values, closeEditor);
    }
  }

  function departmentName(complaintType: ComplaintTypeResponse) {
    return localizedName({ name_ar: complaintType.department_name_ar, name_en: complaintType.department_name_en }, i18n.language);
  }

  function levelBadge(complaintType: ComplaintTypeResponse) {
    const level = priorityLevels.data?.find((item) => item.priority_level_id === complaintType.priority_level_id);
    return level ? <PriorityLevelBadge level={level} /> : "—";
  }

  function rowActions(complaintType: ComplaintTypeResponse) {
    return (
      <>
        <IconButton icon={Pencil} label={t("complaintTypes.edit")} onClick={() => setEditor({ mode: "revise", complaintType })} />
        <IconButton
          icon={complaintType.is_active ? PowerOff : Power}
          label={complaintType.is_active ? t("complaintTypes.deactivate") : t("complaintTypes.activate")}
          onClick={() => reviseComplaintType.mutate({
            complaintTypeId: complaintType.complaint_type_id, requestBody: { is_active: !complaintType.is_active },
          })}
        />
      </>
    );
  }

  if (complaintTypes.isPending || departments.isPending || priorityLevels.isPending) return <LoadingSkeleton shape="table" />;

  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("complaintTypes.title")}</h1>
          <p className={pageStyles.intro}>{t("complaintTypes.intro")}</p>
        </div>
        <Button variant="primary" icon={Plus} onClick={() => setEditor({ mode: "define" })}>{t("complaintTypes.add")}</Button>
      </header>

      {lastError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(lastError)}`)} />}

      {complaintTypes.data?.length ? (isNarrow ? (
        <ul className={styles.cards}>
          {complaintTypes.data.map((complaintType) => (
            <li
              key={complaintType.complaint_type_id}
              className={complaintType.is_active ? styles.card : `${styles.card} ${styles.inactiveCard}`}
              onDoubleClick={() => setEditor({ mode: "revise", complaintType })}
              title={t("complaintTypes.edit")}
            >
              <div className={styles.cardTop}>
                <div>
                  <div className={styles.cardName}>{complaintType.name_ar}</div>
                  <div className={styles.secondaryText}>{complaintType.name_en}</div>
                </div>
                <div className={styles.cardActions}>{rowActions(complaintType)}</div>
              </div>
              <div className={styles.cardMeta}>
                <span className={styles.secondaryText}>{departmentName(complaintType)}</span>
                {levelBadge(complaintType)}
              </div>
            </li>
          ))}
        </ul>
      ) : (
        <TableContainer>
          <table className={tableStyles.table}>
            <thead>
              <tr>
                <th>{t("complaintTypes.nameAr")}</th>
                <th>{t("complaintTypes.nameEn")}</th>
                <th>{t("complaintTypes.department")}</th>
                <th>{t("complaintTypes.priorityLevel")}</th>
                <th><span className="visually-hidden">{t("layout.actions")}</span></th>
              </tr>
            </thead>
            <tbody>
              {complaintTypes.data.map((complaintType) => (
                <tr
                  key={complaintType.complaint_type_id}
                  className={complaintType.is_active ? undefined : tableStyles.inactiveRow}
                  onDoubleClick={() => setEditor({ mode: "revise", complaintType })}
                  title={t("complaintTypes.edit")}
                >
                  <td>{complaintType.name_ar}</td>
                  <td>{complaintType.name_en}</td>
                  <td>{departmentName(complaintType)}</td>
                  <td>{levelBadge(complaintType)}</td>
                  <td className={tableStyles.rowActions}>{rowActions(complaintType)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableContainer>
      )) : (
        <EmptyState message={t("complaintTypes.empty")} />
      )}

      <ModalDialog
        isOpen={editor.mode !== "closed"}
        title={editor.mode === "revise" ? t("complaintTypes.edit") : t("complaintTypes.add")}
        onClose={() => setEditor({ mode: "closed" })}
      >
        <ComplaintTypeForm
          initialComplaintType={editor.mode === "revise" ? editor.complaintType : undefined}
          departments={departments.data ?? []}
          priorityLevels={priorityLevels.data ?? []}
          isSaving={defineComplaintType.isPending || reviseComplaintType.isPending}
          onSubmit={submitForm}
          onCancel={() => setEditor({ mode: "closed" })}
        />
      </ModalDialog>
    </section>
  );
}
