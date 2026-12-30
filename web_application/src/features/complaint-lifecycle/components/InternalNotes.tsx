import { ArrowUpFromLine, MessageSquarePlus, Pencil, Trash2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode, apiErrorDetails } from "../../../api-client/apiErrorCode";
import type { ComplaintEscalationResponse, InternalCommentResponse } from "../../../api-client/generated";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { useStoredAuthentication } from "../../../authentication/useStoredAuthentication";
import { Button } from "../../../design-system/Button";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { IconButton } from "../../../design-system/IconButton";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import { ModalDialog } from "../../../design-system/ModalDialog";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TextInput } from "../../../design-system/TextInput";
import { useToast } from "../../../design-system/Toasts";
import { minutesAndSeconds, useSecondsUntil } from "../../../design-system/useSecondsUntil";
import { useDateFormatting } from "../../../localization/useDateFormatting";
import { useComplaintEscalations } from "../hooks/useComplaintEscalations";
import {
  useDeleteInternalComment,
  useInternalComments,
  usePostInternalComment,
  useReviseInternalComment,
} from "../hooks/useInternalComments";
import styles from "./InternalNotes.module.css";

type NoteEntry =
  | { kind: "comment"; at: string; comment: InternalCommentResponse }
  | { kind: "escalation"; at: string; escalation: ComplaintEscalationResponse };

interface InternalNotesProps {
  complaintId: string;
  mayWrite: boolean;
}

/**
 * The staff's side of a complaint (FR-18, FR-39): internal comments and escalations to the tenant admin, oldest
 * first. The customer never receives them (the server refuses). The author edits or deletes a comment in place
 * during the minutes the server allows (`change_window_ends_at`).
 */
export function InternalNotes({ complaintId, mayWrite }: InternalNotesProps) {
  const { t } = useTranslation();
  const comments = useInternalComments(complaintId);
  const escalations = useComplaintEscalations(complaintId);
  const titleId = `internal-notes-title-${complaintId}`;
  const [pendingDeletion, setPendingDeletion] = useState<InternalCommentResponse | null>(null);

  const entries: NoteEntry[] = [
    ...(comments.data ?? []).map((comment) => ({ kind: "comment" as const, at: comment.written_at, comment })),
    ...(escalations.data ?? []).map((escalation) => ({ kind: "escalation" as const, at: escalation.escalated_at, escalation })),
  ].sort((a, b) => Date.parse(a.at) - Date.parse(b.at));
  const loadError = comments.error ?? escalations.error;

  return (
    <section className={styles.section} aria-labelledby={titleId}>
      <div>
        <h2 id={titleId} className={styles.title}>{t("internalNotes.title")}</h2>
        <p className={styles.hint}>{t("internalNotes.hint")}</p>
      </div>
      {comments.isPending || escalations.isPending ? (
        <LoadingSkeleton shape="lines" rows={2} />
      ) : loadError ? (
        <ErrorNotice message={t(`apiErrors.${apiErrorCode(loadError)}`)} />
      ) : entries.length === 0 ? (
        <p className={styles.none}>{t("internalNotes.none")}</p>
      ) : (
        <ol className={styles.notes}>
          {entries.map((entry) =>
            entry.kind === "comment" ? (
              <CommentEntry
                key={entry.comment.internal_comment_id}
                complaintId={complaintId}
                comment={entry.comment}
                onDeleteRequested={() => setPendingDeletion(entry.comment)}
              />
            ) : (
              <EscalationEntry key={entry.escalation.complaint_escalation_id} escalation={entry.escalation} />
            ),
          )}
        </ol>
      )}
      {mayWrite && <CommentComposer complaintId={complaintId} />}
      <DeleteCommentDialog complaintId={complaintId} comment={pendingDeletion} onClose={() => setPendingDeletion(null)} />
    </section>
  );
}

function useMessageOf() {
  const { t } = useTranslation();
  return (error: unknown) => t(`apiErrors.${apiErrorCode(error)}`, apiErrorDetails(error));
}

function CommentEntry({
  complaintId, comment, onDeleteRequested,
}: { complaintId: string; comment: InternalCommentResponse; onDeleteRequested: () => void }) {
  const { t } = useTranslation();
  const { formatDateTime } = useDateFormatting();
  const messageOf = useMessageOf();
  const authentication = useStoredAuthentication();
  const isMine = comment.written_by_account_id === authentication?.account.account_id;
  const secondsLeft = useSecondsUntil(isMine ? comment.change_window_ends_at : undefined);
  const mayChange = isMine && secondsLeft > 0;
  const revise = useReviseInternalComment(complaintId);
  const showToast = useToast();
  const [draft, setDraft] = useState<string | null>(null);

  function save() {
    if (draft === null) return;
    revise.mutate(
      { internalCommentId: comment.internal_comment_id, commentText: draft },
      { onSuccess: () => { setDraft(null); showToast(t("internalNotes.saved")); } },
    );
  }

  return (
    <li className={styles.note}>
      <div className={styles.noteHeader}>
        <p className={styles.meta}>
          <strong className={styles.author}>{isMine ? t("internalNotes.you") : comment.written_by_display_name}</strong>
          {" · "}
          <time dateTime={comment.written_at}>{formatDateTime(comment.written_at)}</time>
          {comment.edited_at && <> · {t("internalNotes.edited")}</>}
        </p>
        {mayChange && draft === null && (
          <span className={styles.noteActions}>
            <IconButton icon={Pencil} label={t("internalNotes.edit")} onClick={() => setDraft(comment.comment_text)} />
            <IconButton icon={Trash2} label={t("internalNotes.delete")} onClick={onDeleteRequested} />
          </span>
        )}
      </div>
      {draft === null ? (
        <p className={styles.text}>{comment.comment_text}</p>
      ) : (
        <div className={styles.editor}>
          <TextInput label={t("internalNotes.editLabel")} value={draft} onChange={setDraft} maxLength={fieldLimits.internalComment} multiline required />
          {revise.error && <ErrorNotice message={messageOf(revise.error)} />}
          <div className={pageStyles.formActions}>
            <Button variant="secondary" onClick={() => { setDraft(null); revise.reset(); }}>{t("internalNotes.cancel")}</Button>
            <Button variant="primary" disabled={revise.isPending || draft.trim() === ""} onClick={save}>{t("internalNotes.save")}</Button>
          </div>
        </div>
      )}
      {mayChange && (
        <p className={styles.window}>{t("internalNotes.changeWindow", { time: minutesAndSeconds(secondsLeft) })}</p>
      )}
    </li>
  );
}

function EscalationEntry({ escalation }: { escalation: ComplaintEscalationResponse }) {
  const { t } = useTranslation();
  const { formatDateTime } = useDateFormatting();
  return (
    <li className={`${styles.note} ${styles.escalation}`}>
      <p className={styles.escalationTitle}>
        <ArrowUpFromLine size={16} aria-hidden="true" />
        {t("internalNotes.escalatedBy", { name: escalation.escalated_by_display_name })}
      </p>
      <p className={styles.meta}><time dateTime={escalation.escalated_at}>{formatDateTime(escalation.escalated_at)}</time></p>
      <p className={styles.text}>
        <span className={styles.reasonLabel}>{t("internalNotes.reason")}</span>
        {escalation.escalation_reason}
      </p>
    </li>
  );
}

function CommentComposer({ complaintId }: { complaintId: string }) {
  const { t } = useTranslation();
  const messageOf = useMessageOf();
  const post = usePostInternalComment(complaintId);
  const showToast = useToast();
  const [text, setText] = useState("");

  function add() {
    post.mutate(text, { onSuccess: () => { setText(""); showToast(t("internalNotes.added")); } });
  }

  return (
    <div className={styles.composer}>
      <TextInput label={t("internalNotes.newLabel")} value={text} onChange={setText} maxLength={fieldLimits.internalComment} multiline />
      {post.error && <ErrorNotice message={messageOf(post.error)} />}
      <div className={styles.composerActions}>
        <Button variant="secondary" icon={MessageSquarePlus} disabled={post.isPending || text.trim() === ""} onClick={add}>
          {post.isPending ? t("internalNotes.adding") : t("internalNotes.add")}
        </Button>
      </div>
    </div>
  );
}

function DeleteCommentDialog({
  complaintId, comment, onClose,
}: { complaintId: string; comment: InternalCommentResponse | null; onClose: () => void }) {
  const { t } = useTranslation();
  const messageOf = useMessageOf();
  const remove = useDeleteInternalComment(complaintId);
  const showToast = useToast();
  const excerpt = comment && comment.comment_text.length > 60 ? `${comment.comment_text.slice(0, 60)}…` : comment?.comment_text;

  function close() {
    remove.reset();
    onClose();
  }

  return (
    <ModalDialog isOpen={comment !== null} title={t("internalNotes.deleteConfirmTitle")} onClose={close}>
      {comment && (
        <>
          <p className={styles.confirmText}>{t("internalNotes.deleteConfirm", { excerpt })}</p>
          {remove.error && <ErrorNotice message={messageOf(remove.error)} />}
          <div className={pageStyles.formActions}>
            <Button variant="secondary" onClick={close}>{t("internalNotes.cancel")}</Button>
            <Button
              variant="destructive"
              icon={Trash2}
              disabled={remove.isPending}
              onClick={() => remove.mutate(comment.internal_comment_id, { onSuccess: () => { close(); showToast(t("internalNotes.deleted")); } })}
            >
              {t("internalNotes.deleteAction")}
            </Button>
          </div>
        </>
      )}
    </ModalDialog>
  );
}
