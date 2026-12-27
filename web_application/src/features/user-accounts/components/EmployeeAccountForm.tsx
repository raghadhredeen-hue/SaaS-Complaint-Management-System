import { Mail, UserRound } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import {
  InterfaceLanguage,
  type DepartmentResponse,
  type EmployeeAccountCreationRequest,
  type EmployeeAccountResponse,
  type RoleResponse,
} from "../../../api-client/generated";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { Button } from "../../../design-system/Button";
import { InfoNotice } from "../../../design-system/InfoNotice";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { SelectInput } from "../../../design-system/SelectInput";
import { TextInput } from "../../../design-system/TextInput";
import { localizedName } from "../../tenant-setup/localizedName";

/**
 * The form only (SRP): it collects the fields and hands them to `onSubmit`. It never calls the API.
 * A new employee: name, email, department (required), role (the default role preselected, FR-07) and language;
 * a note says the "set your password" link goes to the email. An edit: the same fields, with the email shown but
 * not changeable (it is the login name).
 */
interface EmployeeAccountFormProps {
  initialEmployee?: EmployeeAccountResponse;
  departments: DepartmentResponse[];
  roles: RoleResponse[];
  isSaving: boolean;
  onSubmit: (values: EmployeeAccountCreationRequest) => void;
  onCancel: () => void;
}

export function EmployeeAccountForm({ initialEmployee, departments, roles, isSaving, onSubmit, onCancel }: EmployeeAccountFormProps) {
  const { t, i18n } = useTranslation();
  const isEdit = initialEmployee !== undefined;
  const [displayName, setDisplayName] = useState(initialEmployee?.display_name ?? "");
  const [email, setEmail] = useState(initialEmployee?.email ?? "");
  const [departmentId, setDepartmentId] = useState(initialEmployee?.department_id ?? "");
  const [roleId, setRoleId] = useState(
    initialEmployee?.role_id ?? roles.find((role) => role.is_default)?.role_id ?? "",
  );
  const [preferredLanguage, setPreferredLanguage] = useState<string>(
    initialEmployee?.preferred_language ?? (i18n.language.startsWith("ar") ? InterfaceLanguage.AR : InterfaceLanguage.EN),
  );
  // Active departments, and the employee's own one even if it was deactivated since (it stays until changed).
  const departmentOptions = departments
    .filter((department) => department.is_active || department.department_id === initialEmployee?.department_id)
    .map((department) => ({ value: department.department_id, label: localizedName(department, i18n.language) }));

  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit({
      display_name: displayName,
      email,
      department_id: departmentId,
      role_id: roleId,
      preferred_language: preferredLanguage as InterfaceLanguage,
    });
  }

  return (
    <form className={pageStyles.form} onSubmit={submit}>
      <TextInput
        label={t("employees.displayName")}
        icon={UserRound}
        value={displayName}
        onChange={setDisplayName}
        maxLength={fieldLimits.employeeDisplayName}
        required
      />
      <TextInput
        label={t("employees.email")}
        icon={Mail}
        type="email"
        dir="ltr"
        autoComplete="off"
        value={email}
        onChange={setEmail}
        maxLength={isEdit ? undefined : fieldLimits.email}
        hint={isEdit ? t("employees.emailReadOnlyHint") : t("employees.emailHint")}
        readOnly={isEdit}
        required={!isEdit}
      />
      <div className={pageStyles.formRow}>
        <SelectInput
          label={t("employees.department")}
          value={departmentId}
          onChange={setDepartmentId}
          options={departmentOptions}
          placeholder={t("employees.chooseDepartment")}
          required
        />
        <SelectInput
          label={t("employees.language")}
          value={preferredLanguage}
          onChange={setPreferredLanguage}
          options={[
            { value: InterfaceLanguage.AR, label: "العربية" },
            { value: InterfaceLanguage.EN, label: "English" },
          ]}
        />
      </div>
      <SelectInput
        label={t("employees.role")}
        value={roleId}
        onChange={setRoleId}
        options={roles.map((role) => ({ value: role.role_id, label: localizedName(role, i18n.language) }))}
        hint={t("employees.roleHint")}
      />
      {!isEdit && <InfoNotice message={t("employees.invitationNotice")} />}
      <div className={pageStyles.formActions}>
        <Button variant="secondary" onClick={onCancel}>{t("employees.cancel")}</Button>
        <Button type="submit" variant="primary" disabled={isSaving}>
          {isEdit ? t("employees.save") : t("employees.createAndSendLink")}
        </Button>
      </div>
    </form>
  );
}
