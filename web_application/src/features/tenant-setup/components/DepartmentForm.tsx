import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import type { DepartmentDefinitionRequest, DepartmentResponse } from "../../../api-client/generated";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { Button } from "../../../design-system/Button";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TextInput } from "../../../design-system/TextInput";

/** The form only (SRP): it collects the fields and hands them to `onSubmit`. It never calls the API. */
interface DepartmentFormProps {
  initialDepartment?: DepartmentResponse;
  isSaving: boolean;
  onSubmit: (values: DepartmentDefinitionRequest) => void;
  onCancel: () => void;
}

export function DepartmentForm({ initialDepartment, isSaving, onSubmit, onCancel }: DepartmentFormProps) {
  const { t } = useTranslation();
  const [nameAr, setNameAr] = useState(initialDepartment?.name_ar ?? "");
  const [nameEn, setNameEn] = useState(initialDepartment?.name_en ?? "");
  const [description, setDescription] = useState(initialDepartment?.description ?? "");

  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit({ name_ar: nameAr, name_en: nameEn, description });
  }

  return (
    <form className={pageStyles.form} onSubmit={submit}>
      <div className={pageStyles.formRow}>
        <TextInput label={t("departments.nameAr")} value={nameAr} onChange={setNameAr} maxLength={fieldLimits.departmentName} required />
        <TextInput label={t("departments.nameEn")} value={nameEn} onChange={setNameEn} maxLength={fieldLimits.departmentName} required />
      </div>
      <TextInput
        label={t("departments.description")}
        hint={t("departments.descriptionHint")}
        value={description}
        onChange={setDescription}
        maxLength={fieldLimits.departmentDescription}
        multiline
      />
      <div className={pageStyles.formActions}>
        <Button variant="secondary" onClick={onCancel}>{t("departments.cancel")}</Button>
        <Button type="submit" variant="primary" disabled={isSaving}>{t("departments.save")}</Button>
      </div>
    </form>
  );
}
