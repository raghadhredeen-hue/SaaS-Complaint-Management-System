import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";

import { apiErrorCode, apiErrorDetails } from "../../../api-client/apiErrorCode";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { Button } from "../../../design-system/Button";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { SelectInput } from "../../../design-system/SelectInput";
import { TextInput } from "../../../design-system/TextInput";
import { useToast } from "../../../design-system/Toasts";
import { formFieldLabel } from "../../../dynamic-form-renderer/formFieldLabel";
import { FormRenderer } from "../../../dynamic-form-renderer/FormRenderer";
import { useComplaintTypes } from "../../tenant-setup/hooks/useComplaintTypes";
import { localizedName } from "../../tenant-setup/localizedName";
import { ComplaintAttachmentsUploader } from "../components/ComplaintAttachmentsUploader";
import { addComplaintAttachment, useComplaintAttachmentRules } from "../hooks/useComplaintAttachments";
import { useComplaintForm } from "../hooks/useComplaintForm";
import { useComplaintSubmission } from "../hooks/useComplaintSubmission";

/**
 * `/my-complaints/new` (Customer, FR-10). Only the customer submits a complaint.
 * A complaint is a title and a description, then the fields of the tenant's published form (FR-09, ADR-017).
 * When the form changed while the customer was filling it, the server refuses; the new form is loaded and the
 * customer checks it and sends again (their answers to the fields that stayed are kept).
 * The complaint type (D17) is optional, grouped by department, and hidden while the tenant has none.
 * The chosen files (FR-30) are sent one by one right after the complaint is saved; a file the
 * server refuses does not undo the complaint: a message names it, and it can be attached again
 * from the complaint's panel.
 */
export function ComplaintSubmissionPage() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const submission = useComplaintSubmission();
  const complaintForm = useComplaintForm();
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [complaintTypeId, setComplaintTypeId] = useState("");
  const complaintTypes = useComplaintTypes();
  const [files, setFiles] = useState<File[]>([]);
  const [isSendingFiles, setIsSendingFiles] = useState(false);
  const attachmentRules = useComplaintAttachmentRules();
  const showToast = useToast();

  function submit(event: FormEvent) {
    event.preventDefault();
    const filled = Object.entries(answers).filter(([, value]) => value.trim() !== "");
    submission.mutate(
      {
        complaint_title: title,
        complaint_description: description,
        form_version_id: complaintForm.data?.complaint_form_version_id ?? null,
        form_answers: Object.fromEntries(filled),
        complaint_type_id: complaintTypeId || null,
      },
      {
        onError: (error) => {
          if (apiErrorCode(error) === "complaint_form_version_outdated") void complaintForm.refetch();
          if (apiErrorCode(error) === "complaint_type_not_selectable") {
            setComplaintTypeId("");
            void complaintTypes.refetch();
          }
        },
        onSuccess: async (submitted) => {
          setIsSendingFiles(true);
          const refused: string[] = [];
          for (const file of files) {
            try {
              await addComplaintAttachment(submitted.complaint_id, file);
            } catch (error) {
              refused.push(t("attachments.notSent", { name: file.name, reason: t(`apiErrors.${apiErrorCode(error)}`) }));
            }
          }
          setIsSendingFiles(false);
          refused.forEach((message) => showToast(message));
          navigate(`/my-complaints?complaint=${submitted.complaint_id}`, { state: { submittedReference: submitted.reference_number } });
        },
      },
    );
  }

  const isSending = submission.isPending || isSendingFiles;
  const complaintTypeOptions = (complaintTypes.data ?? []).map((item) => ({
    value: item.complaint_type_id,
    label: localizedName(item, i18n.language),
    group: localizedName({ name_ar: item.department_name_ar, name_en: item.department_name_en }, i18n.language),
  }));
  const fields = complaintForm.data?.fields ?? [];
  /** "Amount: enter a number" for each refused answer, with the field's label. */
  const answerProblems = Object.entries((apiErrorDetails(submission.error).problems ?? {}) as Record<string, string>).map(
    ([key, reason]) => {
      const field = fields.find((item) => item.key === key);
      return `${field ? formFieldLabel(field, i18n.language) : key}: ${t(`submission.answerProblem.${reason}`)}`;
    },
  );

  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("submission.title")}</h1>
          <p className={pageStyles.intro}>{t("submission.intro")}</p>
        </div>
      </header>
      {submission.error && (
        <ErrorNotice
          message={[t(`apiErrors.${apiErrorCode(submission.error)}`), ...answerProblems].join(" ")}
        />
      )}
      <form className={`${pageStyles.card} ${pageStyles.form}`} onSubmit={submit}>
        <TextInput label={t("submission.complaintTitle")} value={title} onChange={setTitle} maxLength={fieldLimits.complaintTitle} required />
        <TextInput
          label={t("submission.complaintDescription")}
          value={description}
          onChange={setDescription}
          maxLength={fieldLimits.complaintDescription}
          multiline
          required
        />
        {complaintTypeOptions.length > 0 && (
          <SelectInput
            label={t("submission.complaintType")}
            hint={t("submission.complaintTypeHint")}
            value={complaintTypeId}
            onChange={setComplaintTypeId}
            options={complaintTypeOptions}
            placeholder={t("submission.complaintTypePlaceholder")}
          />
        )}
        <FormRenderer fields={fields} values={answers} onChange={(key, value) => setAnswers((current) => ({ ...current, [key]: value }))} />
        {attachmentRules.data && (
          <ComplaintAttachmentsUploader rules={attachmentRules.data} files={files} onChange={setFiles} disabled={isSending} />
        )}
        <div className={pageStyles.formActions}>
          <Button type="submit" variant="primary" disabled={isSending || complaintForm.isPending}>
            {isSendingFiles ? t("attachments.sendingFiles") : t("submission.submit")}
          </Button>
        </div>
      </form>
    </section>
  );
}
