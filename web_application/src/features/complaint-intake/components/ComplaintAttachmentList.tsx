import { Download, Paperclip, Trash2 } from "lucide-react";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import { ComplaintStatus, type ComplaintAttachmentResponse } from "../../../api-client/generated";
import { Button } from "../../../design-system/Button";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { IconButton } from "../../../design-system/IconButton";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import { ModalDialog } from "../../../design-system/ModalDialog";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { useToast } from "../../../design-system/Toasts";
import { formatFileSizeByLanguage } from "../../../localization/formatDateAndNumberByLanguage";
import { useDateFormatting } from "../../../localization/useDateFormatting";
import {
  attachmentFileProblem,
  downloadComplaintAttachment,
  useAddComplaintAttachment,
  useComplaintAttachmentRules,
  useComplaintAttachments,
  useRemoveComplaintAttachment,
} from "../hooks/useComplaintAttachments";
import { ComplaintAttachmentFileIcon } from "./ComplaintAttachmentFileIcon";
import styles from "./ComplaintAttachments.module.css";
import { attachmentRulesHint } from "./ComplaintAttachmentsUploader";

interface ComplaintAttachmentListProps {
  complaintId: string;
  status: ComplaintStatus;
}

/**
 * The files of one complaint, in its panel (FR-30), for the customer and the staff alike: the server sends
 * each account the files it may see. While the complaint is not closed, a party can attach more files and
 * remove the files they attached (after confirming).
 */
export function ComplaintAttachmentList({ complaintId, status }: ComplaintAttachmentListProps) {
  const { t, i18n } = useTranslation();
  const { formatDateTime } = useDateFormatting();
  const rules = useComplaintAttachmentRules();
  const attachments = useComplaintAttachments(complaintId);
  const addAttachment = useAddComplaintAttachment(complaintId);
  const removeAttachment = useRemoveComplaintAttachment(complaintId);
  const showToast = useToast();
  const inputRef = useRef<HTMLInputElement>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [pendingRemoval, setPendingRemoval] = useState<ComplaintAttachmentResponse | null>(null);
  const titleId = `complaint-attachments-title-${complaintId}`;
  const isOpen = status !== ComplaintStatus.CLOSED;
  const count = attachments.data?.length ?? 0;
  const mayAttach = isOpen && rules.data !== undefined && count < rules.data.maximum_attachments;

  function attach(chosen: FileList | null) {
    const file = chosen?.[0];  // read before the input is cleared: the list is the input's own, and clearing empties it
    if (inputRef.current) inputRef.current.value = "";
    if (!file || !rules.data) return;
    const found = attachmentFileProblem(file, rules.data);
    if (found) {
      setProblem(t(`attachments.problem.${found}`, { name: file.name, size: attachmentRulesHint(rules.data, t, i18n.language).size }));
      return;
    }
    setProblem(null);
    addAttachment.mutate(file, { onSuccess: () => showToast(t("attachments.added", { name: file.name })) });
  }

  async function download(attachment: ComplaintAttachmentResponse) {
    setProblem(null);
    try {
      await downloadComplaintAttachment(complaintId, attachment);
    } catch (error) {
      setProblem(t(`apiErrors.${apiErrorCode(error)}`));
    }
  }

  function remove(attachment: ComplaintAttachmentResponse) {
    removeAttachment.mutate(attachment.complaint_attachment_id, {
      onSuccess: () => {
        setPendingRemoval(null);
        showToast(t("attachments.removed", { name: attachment.file_name }));
      },
    });
  }

  const sendingError = addAttachment.error ?? null;

  return (
    <section className={styles.section} aria-labelledby={titleId}>
      <div className={styles.sectionHeader}>
        <h2 id={titleId}>{t("attachments.title")}</h2>
        {mayAttach && (
          <>
            <Button variant="secondary" icon={Paperclip} onClick={() => inputRef.current?.click()} disabled={addAttachment.isPending}>
              {addAttachment.isPending ? t("attachments.sending") : t("attachments.attach")}
            </Button>
            <input
              ref={inputRef}
              className={styles.fileInput}
              type="file"
              accept={rules.data?.allowed_extensions.join(",")}
              onChange={(event) => attach(event.target.files)}
              tabIndex={-1}
              aria-hidden="true"
            />
          </>
        )}
      </div>
      {mayAttach && rules.data && <p className={styles.hint}>{attachmentRulesHint(rules.data, t, i18n.language).text}</p>}
      {problem && <ErrorNotice message={problem} />}
      {sendingError && <ErrorNotice message={t(`apiErrors.${apiErrorCode(sendingError)}`)} />}
      {attachments.isPending ? (
        <LoadingSkeleton shape="lines" rows={2} />
      ) : attachments.isError ? (
        <ErrorNotice message={t(`apiErrors.${apiErrorCode(attachments.error)}`)} />
      ) : count === 0 ? (
        <p className={styles.none}>{t("attachments.none")}</p>
      ) : (
        <ul className={styles.files}>
          {attachments.data.map((attachment) => (
            <li key={attachment.complaint_attachment_id} className={styles.file}>
              <ComplaintAttachmentFileIcon fileType={attachment.file_type} />
              <span className={styles.fileText}>
                <button
                  type="button"
                  className={styles.fileNameButton}
                  title={attachment.file_name}
                  onClick={() => void download(attachment)}
                >
                  {attachment.file_name}
                </button>
                <span className={styles.fileMeta}>
                  {[
                    formatFileSizeByLanguage(attachment.size_in_bytes, i18n.language),
                    formatDateTime(attachment.uploaded_at),
                    attachment.uploaded_by_this_account ? t("attachments.byYou") : attachment.uploaded_by_display_name,
                  ].filter(Boolean).join(" · ")}
                </span>
              </span>
              <span className={styles.fileActions}>
                <IconButton
                  icon={Download}
                  label={t("attachments.download", { name: attachment.file_name })}
                  onClick={() => void download(attachment)}
                />
                {isOpen && attachment.uploaded_by_this_account && (
                  <IconButton
                    icon={Trash2}
                    label={t("attachments.remove", { name: attachment.file_name })}
                    onClick={() => setPendingRemoval(attachment)}
                  />
                )}
              </span>
            </li>
          ))}
        </ul>
      )}

      <ModalDialog isOpen={pendingRemoval !== null} title={t("attachments.removeConfirmTitle")} onClose={() => setPendingRemoval(null)}>
        {pendingRemoval && (
          <>
            <p className={styles.confirmText}>{t("attachments.removeConfirm", { name: pendingRemoval.file_name })}</p>
            {removeAttachment.error && <ErrorNotice message={t(`apiErrors.${apiErrorCode(removeAttachment.error)}`)} />}
            <div className={pageStyles.formActions}>
              <Button variant="secondary" onClick={() => setPendingRemoval(null)}>{t("attachments.cancel")}</Button>
              <Button variant="destructive" icon={Trash2} onClick={() => remove(pendingRemoval)} disabled={removeAttachment.isPending}>
                {t("attachments.removeAction")}
              </Button>
            </div>
          </>
        )}
      </ModalDialog>
    </section>
  );
}
