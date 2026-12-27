import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import type {
  ComplaintTypeDefinitionRequest,
  ComplaintTypeResponse,
  DepartmentResponse,
  PriorityLevelResponse,
} from "../../../api-client/generated";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { Button } from "../../../design-system/Button";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { SelectInput } from "../../../design-system/SelectInput";
import { TextInput } from "../../../design-system/TextInput";
import { localizedName } from "../localizedName";

/**
 * The form only (SRP): it collects the fields and hands them to `onSubmit`. It never calls the API (D17).
 * The lists offer the active departments and levels, plus the type's own current ones when they were stopped since.
 */
interface ComplaintTypeFormProps {
  initialComplaintType?: ComplaintTypeResponse;
  departments: DepartmentResponse[];
  priorityLevels: PriorityLevelResponse[];
  isSaving: boolean;
  onSubmit: (values: ComplaintTypeDefinitionRequest) => void;
  onCancel: () => void;
}

export function ComplaintTypeForm({
  initialComplaintType, departments, priorityLevels, isSaving, onSubmit, onCancel,
}: ComplaintTypeFormProps) {
  const { t, i18n } = useTranslation();
  const [nameAr, setNameAr] = useState(initialComplaintType?.name_ar ?? "");
  const [nameEn, setNameEn] = useState(initialComplaintType?.name_en ?? "");
  const [departmentId, setDepartmentId] = useState(initialComplaintType?.department_id ?? "");
  const [priorityLevelId, setPriorityLevelId] = useState(initialComplaintType?.priority_level_id ?? "");

  const optionLabel = (entry: { name_ar: string; name_en: string; is_active: boolean }) =>
    entry.is_active ? localizedName(entry, i18n.language) : `${localizedName(entry, i18n.language)} ${t("complaintTypes.inactiveSuffix")}`;
  const departmentOptions = departments
    .filter((item) => item.is_active || item.department_id === initialComplaintType?.department_id)
    .map((item) => ({ value: item.department_id, label: optionLabel(item) }));
  const levelOptions = priorityLevels
    .filter((item) => item.is_active || item.priority_level_id === initialComplaintType?.priority_level_id)
    .map((item) => ({ value: item.priority_level_id, label: optionLabel(item) }));

  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit({ name_ar: nameAr, name_en: nameEn, department_id: departmentId, priority_level_id: priorityLevelId });
  }

  return (
    <form className={pageStyles.form} onSubmit={submit}>
      <div className={pageStyles.formRow}>
        <TextInput label={t("complaintTypes.nameAr")} value={nameAr} onChange={setNameAr} maxLength={fieldLimits.complaintTypeName} required />
        <TextInput label={t("complaintTypes.nameEn")} value={nameEn} onChange={setNameEn} maxLength={fieldLimits.complaintTypeName} required />
      </div>
      <div className={pageStyles.formRow}>
        <SelectInput
          label={t("complaintTypes.department")}
          value={departmentId}
          onChange={setDepartmentId}
          options={departmentOptions}
          placeholder={t("complaintTypes.chooseDepartment")}
          required
        />
        <SelectInput
          label={t("complaintTypes.priorityLevel")}
          value={priorityLevelId}
          onChange={setPriorityLevelId}
          options={levelOptions}
          placeholder={t("complaintTypes.choosePriorityLevel")}
          required
        />
      </div>
      <div className={pageStyles.formActions}>
        <Button variant="secondary" onClick={onCancel}>{t("complaintTypes.cancel")}</Button>
        <Button type="submit" variant="primary" disabled={isSaving}>{t("complaintTypes.save")}</Button>
      </div>
    </form>
  );
}
