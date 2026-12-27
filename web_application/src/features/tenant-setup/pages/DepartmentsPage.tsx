import { Pencil, Plus, Power, PowerOff } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import type { DepartmentDefinitionRequest, DepartmentResponse } from "../../../api-client/generated";
import { Button } from "../../../design-system/Button";
import tableStyles from "../../../design-system/DataTable.module.css";
import { EmptyState } from "../../../design-system/EmptyState";
import { IconButton } from "../../../design-system/IconButton";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import { ModalDialog } from "../../../design-system/ModalDialog";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TableContainer } from "../../../design-system/TableContainer";
import { useToast } from "../../../design-system/Toasts";
import { NARROW_SCREEN_QUERY, useMediaQuery } from "../../../design-system/useMediaQuery";
import { SearchInput } from "../../../design-system/SearchInput";
import { normalizeSearchText } from "../../../localization/normalizeSearchText";
import { DepartmentForm } from "../components/DepartmentForm";
import { useDefineDepartment, useDepartments, useReviseDepartment } from "../hooks/useDepartments";
import styles from "./DepartmentsPage.module.css";

/**
 * `/workspace/settings/departments` (Tenant Admin, FR-05). Departments are the complaint
 * categories: the classifier chooses among the active ones, using their descriptions. A table on wide screens, cards
 * on phones.
 */
type EditorState = { mode: "closed" } | { mode: "define" } | { mode: "revise"; department: DepartmentResponse };

export function DepartmentsPage() {
  const { t } = useTranslation();
  const departments = useDepartments({ includeInactive: true });
  const defineDepartment = useDefineDepartment();
  const reviseDepartment = useReviseDepartment();
  const showToast = useToast();
  const [editor, setEditor] = useState<EditorState>({ mode: "closed" });
  const [searchText, setSearchText] = useState("");
  const isNarrow = useMediaQuery(NARROW_SCREEN_QUERY);
  const lastError = defineDepartment.error ?? reviseDepartment.error;
  const normalizedSearch = normalizeSearchText(searchText);
  const filteredDepartments = departments.data?.filter((department) => {
    if (!normalizedSearch) return true;
    return [department.name_ar, department.name_en, department.description]
      .some((value) => normalizeSearchText(value ?? "").includes(normalizedSearch));
  }) ?? [];

  function submitForm(values: DepartmentDefinitionRequest) {
    const closeEditor = {
      onSuccess: () => {
        setEditor({ mode: "closed" });
        showToast(t("departments.saved"));
      },
    };
    if (editor.mode === "revise") {
      reviseDepartment.mutate({ departmentId: editor.department.department_id, requestBody: values }, closeEditor);
    } else {
      defineDepartment.mutate(values, closeEditor);
    }
  }

  function rowActions(department: DepartmentResponse) {
    return (
      <>
        <IconButton icon={Pencil} label={t("departments.edit")} onClick={() => setEditor({ mode: "revise", department })} />
        <IconButton
          icon={department.is_active ? PowerOff : Power}
          label={department.is_active ? t("departments.deactivate") : t("departments.activate")}
          onClick={() => reviseDepartment.mutate({
            departmentId: department.department_id, requestBody: { is_active: !department.is_active },
          })}
        />
      </>
    );
  }

  if (departments.isPending) return <LoadingSkeleton shape="table" />;

  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("departments.title")}</h1>
          <p className={pageStyles.intro}>{t("departments.intro")}</p>
        </div>
        <Button variant="primary" icon={Plus} onClick={() => setEditor({ mode: "define" })}>{t("departments.add")}</Button>
      </header>

      {lastError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(lastError)}`)} />}
      {(departments.data?.length ?? 0) > 0 && (
        <SearchInput label={t("search.departments")} value={searchText} onChange={setSearchText} focusShortcut />
      )}

      {!departments.data?.length ? (
        <EmptyState message={t("departments.empty")} />
      ) : filteredDepartments.length === 0 ? (
        <EmptyState message={t("search.noResults")} />
      ) : isNarrow ? (
        <ul className={styles.cards}>
          {filteredDepartments.map((department) => (
            <li
              key={department.department_id}
              className={department.is_active ? styles.card : `${styles.card} ${styles.inactiveCard}`}
              onDoubleClick={() => setEditor({ mode: "revise", department })}
              title={t("departments.edit")}
            >
              <div className={styles.cardTop}>
                <div>
                  <div className={styles.cardName}>{department.name_ar}</div>
                  <div className={styles.secondaryName}>{department.name_en}</div>
                </div>
                <div className={styles.cardActions}>{rowActions(department)}</div>
              </div>
              <p className={styles.description}>{department.description}</p>
            </li>
          ))}
        </ul>
      ) : (
        <TableContainer>
        <table className={tableStyles.table}>
          <thead>
            <tr>
              <th>{t("departments.nameAr")}</th>
              <th>{t("departments.nameEn")}</th>
              <th>{t("departments.description")}</th>
              <th><span className="visually-hidden">{t("layout.actions")}</span></th>
            </tr>
          </thead>
          <tbody>
            {filteredDepartments.map((department) => (
              <tr
                key={department.department_id}
                className={department.is_active ? undefined : tableStyles.inactiveRow}
                onDoubleClick={() => setEditor({ mode: "revise", department })}
                title={t("departments.edit")}
              >
                <td>{department.name_ar}</td>
                <td>{department.name_en}</td>
                <td>{department.description}</td>
                <td className={tableStyles.rowActions}>{rowActions(department)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        </TableContainer>
      )}

      <ModalDialog
        isOpen={editor.mode !== "closed"}
        title={editor.mode === "revise" ? t("departments.edit") : t("departments.add")}
        onClose={() => setEditor({ mode: "closed" })}
      >
        <DepartmentForm
          initialDepartment={editor.mode === "revise" ? editor.department : undefined}
          isSaving={defineDepartment.isPending || reviseDepartment.isPending}
          onSubmit={submitForm}
          onCancel={() => setEditor({ mode: "closed" })}
        />
      </ModalDialog>
    </section>
  );
}
