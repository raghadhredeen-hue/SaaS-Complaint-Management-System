import { X } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import type { TenantAccountResponse } from "../../../api-client/generated";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { Button } from "../../../design-system/Button";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TextInput } from "../../../design-system/TextInput";
import styles from "../pages/TenantAccountsPage.module.css";

/**
 * The form only (SRP): rejecting a pending registration, with its required reason. It never calls the API. It says
 * what rejecting does: the organization and its database are deleted, its address is free again, and its
 * administrator is emailed the reason as written. It cannot be undone.
 */
export function TenantRejectionForm({ tenant, isSending, onSubmit, onCancel }: {
  tenant: TenantAccountResponse;
  isSending: boolean;
  onSubmit: (reason: string) => void;
  onCancel: () => void;
}) {
  const { t } = useTranslation();
  const [reason, setReason] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit(reason);
  }

  return (
    <form className={pageStyles.form} onSubmit={submit}>
      <p className={styles.confirmText}>{t("platform.rejectConfirm", { name: tenant.display_name, slug: tenant.tenant_slug })}</p>
      <TextInput
        label={t("platform.rejectionReason")}
        hint={t("platform.rejectionReasonHint")}
        value={reason}
        onChange={setReason}
        maxLength={fieldLimits.rejectionReason}
        multiline
        required
      />
      <div className={pageStyles.formActions}>
        <Button variant="secondary" onClick={onCancel}>{t("platform.cancel")}</Button>
        <Button type="submit" variant="destructive" icon={X} disabled={isSending || !reason.trim()}>{t("platform.rejectSubmit")}</Button>
      </div>
    </form>
  );
}
