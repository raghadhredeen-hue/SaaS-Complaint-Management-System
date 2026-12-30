import type { TFunction } from "i18next";
import { Paperclip, X } from "lucide-react";
import { useId, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import type { ComplaintAttachmentRulesResponse } from "../../../api-client/generated";
import { Button } from "../../../design-system/Button";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { IconButton } from "../../../design-system/IconButton";
import { formatFileSizeByLanguage } from "../../../localization/formatDateAndNumberByLanguage";
import { attachmentFileProblem } from "../hooks/useComplaintAttachments";
import { ComplaintAttachmentFileIcon, fileTypeOfName } from "./ComplaintAttachmentFileIcon";
import styles from "./ComplaintAttachments.module.css";

interface ComplaintAttachmentsUploaderProps {
  rules: ComplaintAttachmentRulesResponse;
  files: File[];
  onChange: (files: File[]) => void;
  disabled?: boolean;
}

/**
 * The files chosen in the submission form (FR-30). They are sent right after the complaint is saved.
 * A file of another type, or too large, or beyond the limit, is not added; the reason is shown.
 */
export function ComplaintAttachmentsUploader({ rules, files, onChange, disabled }: ComplaintAttachmentsUploaderProps) {
  const { t, i18n } = useTranslation();
  const inputRef = useRef<HTMLInputElement>(null);
  const labelId = useId();
  const hintId = useId();
  const [problems, setProblems] = useState<string[]>([]);
  const hint = attachmentRulesHint(rules, t, i18n.language);

  function add(chosen: FileList | null) {
    const accepted = [...files];
    const found: string[] = [];
    for (const file of chosen ?? []) {
      const problem = attachmentFileProblem(file, rules);
      if (problem) found.push(t(`attachments.problem.${problem}`, { name: file.name, size: hint.size }));
      else if (accepted.length >= rules.maximum_attachments) found.push(t("attachments.problem.count", { name: file.name, count: rules.maximum_attachments }));
      else accepted.push(file);
    }
    setProblems(found);
    onChange(accepted);
    if (inputRef.current) inputRef.current.value = "";
  }

  return (
    <div className={styles.field} role="group" aria-labelledby={labelId} aria-describedby={hintId}>
      <span id={labelId} className={styles.label}>
        {t("attachments.title")} <span className={styles.hint}>{t("textInput.optional")}</span>
      </span>
      <p id={hintId} className={styles.hint}>{hint.text}</p>
      <div className={styles.pickerRow}>
        <Button
          variant="secondary"
          icon={Paperclip}
          onClick={() => inputRef.current?.click()}
          disabled={disabled || files.length >= rules.maximum_attachments}
        >
          {t("attachments.choose")}
        </Button>
        <input
          ref={inputRef}
          className={styles.fileInput}
          type="file"
          multiple
          accept={rules.allowed_extensions.join(",")}
          onChange={(event) => add(event.target.files)}
          tabIndex={-1}
          aria-hidden="true"
        />
      </div>
      {problems.length > 0 && <ErrorNotice message={problems.join(" ")} />}
      {files.length > 0 && (
        <ul className={styles.files}>
          {files.map((file, index) => (
            <li key={`${file.name}-${index}`} className={styles.file}>
              <ComplaintAttachmentFileIcon fileType={fileTypeOfName(file.name)} />
              <span className={styles.fileText}>
                <span className={styles.fileName} title={file.name}>{file.name}</span>
                <span className={styles.fileMeta}>{formatFileSizeByLanguage(file.size, i18n.language)}</span>
              </span>
              <span className={styles.fileActions}>
                <IconButton
                  icon={X}
                  label={t("attachments.unselect", { name: file.name })}
                  onClick={() => onChange(files.filter((_, other) => other !== index))}
                  disabled={disabled}
                />
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** "JPG, PNG, PDF, Word or Excel; up to 5 files of 10 MB each", from the server's rules. */
export function attachmentRulesHint(
  rules: ComplaintAttachmentRulesResponse,
  t: TFunction,
  language: string,
): { text: string; size: string } {
  const size = formatFileSizeByLanguage(rules.maximum_size_in_bytes, language);
  return { text: t("attachments.hint", { count: rules.maximum_attachments, size }), size };
}
