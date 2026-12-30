import { ListPlus, Send } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode, apiErrorDetails } from "../../../api-client/apiErrorCode";
import { Button } from "../../../design-system/Button";
import { EmptyState } from "../../../design-system/EmptyState";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { useToast } from "../../../design-system/Toasts";
import { useDateFormatting } from "../../../localization/useDateFormatting";
import { ComplaintFormBuilder } from "../form-builder/ComplaintFormBuilder";
import { draftOf, isDraftChanged, newDraftField, publicationOf, type DraftFormField } from "../form-builder/complaintFormDraft";
import { useComplaintForm, usePublishComplaintForm } from "../hooks/useComplaintForm";
import styles from "./ComplaintFormBuilderPage.module.css";

/**
 * `/workspace/settings/complaint-form` (tenant admin, FR-09, ADR-017). The title and the description are in every
 * complaint; here the admin adds the fields that follow them. Saving publishes the whole form as a new version:
 * new complaints use it, and earlier complaints keep the version they were submitted with.
 */
export function ComplaintFormBuilderPage() {
  const { t } = useTranslation();
  const { formatDateTime } = useDateFormatting();
  const form = useComplaintForm();
  const publish = usePublishComplaintForm();
  const showToast = useToast();
  const [draft, setDraft] = useState<DraftFormField[]>([]);

  useEffect(() => {
    if (form.data) setDraft(draftOf(form.data.fields));
  }, [form.data]);

  if (form.isPending) return <LoadingSkeleton shape="lines" rows={4} />;
  if (form.isError) return <ErrorNotice message={t(`apiErrors.${apiErrorCode(form.error)}`)} />;
  const published = form.data;
  const isChanged = isDraftChanged(draft, published.fields);
  const isFull = draft.length >= published.maximum_fields;

  function save(event: FormEvent) {
    event.preventDefault();
    publish.mutate(publicationOf(draft), {
      onSuccess: (saved) => showToast(t("complaintForm.published", { version: saved.version_number ?? 0 })),
    });
  }

  const refusedRule = String(apiErrorDetails(publish.error).reason ?? "");
  const refusal = publish.error
    ? t(`apiErrors.${apiErrorCode(publish.error)}`, { reason: refusedRule ? t(`complaintForm.rules.${refusedRule}`) : "" })
    : null;

  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("complaintForm.title")}</h1>
          <p className={pageStyles.intro}>{t("complaintForm.intro")}</p>
          <p className={styles.version}>
            {published.version_number && published.published_at
              ? t("complaintForm.currentVersion", { version: published.version_number, date: formatDateTime(published.published_at) })
              : t("complaintForm.noVersion")}
          </p>
        </div>
      </header>

      {refusal && <ErrorNotice message={refusal} />}
      <form className={styles.form} onSubmit={save}>
        <div className={styles.fixedFields}>
          <span className={styles.fixedFieldsLabel}>{t("complaintForm.fixedFields")}</span>
          <span>{t("submission.complaintTitle")} · {t("submission.complaintDescription")}</span>
        </div>
        {draft.length === 0 ? (
          <EmptyState message={t("complaintForm.empty")} />
        ) : (
          <ComplaintFormBuilder fields={draft} onChange={setDraft} />
        )}
        <div className={styles.actions}>
          <Button variant="secondary" icon={ListPlus} disabled={isFull} onClick={() => setDraft([...draft, newDraftField()])}>
            {t("complaintForm.add")}
          </Button>
          {isFull && <span className={styles.hint}>{t("complaintForm.full", { count: published.maximum_fields })}</span>}
          <span className={styles.spacer} />
          {isChanged && <span className={styles.hint}>{t("complaintForm.unsaved")}</span>}
          <Button type="submit" variant="primary" icon={Send} disabled={!isChanged || publish.isPending}>
            {t("complaintForm.publish")}
          </Button>
        </div>
      </form>
    </section>
  );
}
