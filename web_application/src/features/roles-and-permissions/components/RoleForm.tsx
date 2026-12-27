import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import type { PermissionCode, RoleDefinitionRequest, RoleResponse } from "../../../api-client/generated";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { Button } from "../../../design-system/Button";
import { InfoNotice } from "../../../design-system/InfoNotice";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TextInput } from "../../../design-system/TextInput";
import { ROLE_PERMISSION_TEXT_KEYS } from "../rolePermissionTexts";
import styles from "./RoleForm.module.css";

/**
 * The form only (SRP): the two names and the permissions the role holds, chosen among the employee's own
 * (`permissionCodes`, from the server). A new role starts with all of them. It never calls the API.
 */
interface RoleFormProps {
  initialRole?: RoleResponse;
  permissionCodes: PermissionCode[];
  isSaving: boolean;
  onSubmit: (values: RoleDefinitionRequest) => void;
  onCancel: () => void;
}

export function RoleForm({ initialRole, permissionCodes, isSaving, onSubmit, onCancel }: RoleFormProps) {
  const { t } = useTranslation();
  const [nameAr, setNameAr] = useState(initialRole?.name_ar ?? "");
  const [nameEn, setNameEn] = useState(initialRole?.name_en ?? "");
  const [heldCodes, setHeldCodes] = useState<ReadonlySet<PermissionCode>>(
    new Set(initialRole?.permission_codes ?? permissionCodes),
  );

  function toggle(code: PermissionCode, isHeld: boolean) {
    const next = new Set(heldCodes);
    if (isHeld) next.add(code);
    else next.delete(code);
    setHeldCodes(next);
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit({ name_ar: nameAr, name_en: nameEn, permission_codes: permissionCodes.filter((code) => heldCodes.has(code)) });
  }

  return (
    <form className={pageStyles.form} onSubmit={submit}>
      <div className={pageStyles.formRow}>
        <TextInput label={t("roles.nameAr")} value={nameAr} onChange={setNameAr} maxLength={fieldLimits.roleName} required />
        <TextInput label={t("roles.nameEn")} value={nameEn} onChange={setNameEn} maxLength={fieldLimits.roleName} required />
      </div>
      <fieldset className={styles.permissions}>
        <legend className={styles.legend}>{t("roles.permissionsLegend")}</legend>
        {permissionCodes.map((code) => {
          const textKey = ROLE_PERMISSION_TEXT_KEYS[code];
          return (
            <label key={code} className={styles.permission}>
              <input
                type="checkbox"
                className={styles.checkbox}
                checked={heldCodes.has(code)}
                onChange={(event) => toggle(code, event.target.checked)}
              />
              <span>
                <span className={styles.permissionName}>{t(`roles.permissions.${textKey}`)}</span>
                <span className={styles.permissionHint}>{t(`roles.permissions.${textKey}Hint`)}</span>
              </span>
            </label>
          );
        })}
      </fieldset>
      <InfoNotice message={t("roles.formNotice")} />
      <div className={pageStyles.formActions}>
        <Button variant="secondary" onClick={onCancel}>{t("roles.cancel")}</Button>
        <Button type="submit" variant="primary" disabled={isSaving}>{t("roles.save")}</Button>
      </div>
    </form>
  );
}
