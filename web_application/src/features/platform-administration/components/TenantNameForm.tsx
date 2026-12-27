import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import { fieldLimits } from "../../../api-client/schemaLimits";
import { Button } from "../../../design-system/Button";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TextInput } from "../../../design-system/TextInput";

/** The form only (SRP): an organization's registered name (FR-01). Its address never changes. */
export function TenantNameForm({ initialName, isSaving, onSubmit, onCancel }: {
  initialName: string;
  isSaving: boolean;
  onSubmit: (displayName: string) => void;
  onCancel: () => void;
}) {
  const { t } = useTranslation();
  const [displayName, setDisplayName] = useState(initialName);

  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit(displayName);
  }

  return (
    <form className={pageStyles.form} onSubmit={submit}>
      <TextInput label={t("platform.tenantName")} value={displayName} onChange={setDisplayName} maxLength={fieldLimits.tenantName} required />
      <div className={pageStyles.formActions}>
        <Button variant="secondary" onClick={onCancel}>{t("platform.cancel")}</Button>
        <Button type="submit" variant="primary" disabled={isSaving}>{t("platform.save")}</Button>
      </div>
    </form>
  );
}
