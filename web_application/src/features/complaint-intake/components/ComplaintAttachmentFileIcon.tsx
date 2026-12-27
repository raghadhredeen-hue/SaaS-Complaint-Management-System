import { FileImage, FileSpreadsheet, FileText } from "lucide-react";

import { ComplaintAttachmentFileType } from "../../../api-client/generated";
import { IconSize } from "../../../design-system/iconSize";
import styles from "./ComplaintAttachments.module.css";

/** One icon per kind of file: images, spreadsheets, documents (PDF and Word). */
export function ComplaintAttachmentFileIcon({ fileType }: { fileType: ComplaintAttachmentFileType | "unknown" }) {
  const Icon =
    fileType === ComplaintAttachmentFileType.JPEG || fileType === ComplaintAttachmentFileType.PNG
      ? FileImage
      : fileType === ComplaintAttachmentFileType.XLSX
        ? FileSpreadsheet
        : FileText;
  return <Icon size={IconSize.medium} className={styles.fileIcon} aria-hidden="true" />;
}

/** The type a chosen file will have on the server, from its extension (before it is sent). */
export function fileTypeOfName(fileName: string): ComplaintAttachmentFileType | "unknown" {
  const name = fileName.toLowerCase();
  if (name.endsWith(".png")) return ComplaintAttachmentFileType.PNG;
  if (name.endsWith(".jpg") || name.endsWith(".jpeg")) return ComplaintAttachmentFileType.JPEG;
  if (name.endsWith(".xlsx")) return ComplaintAttachmentFileType.XLSX;
  if (name.endsWith(".docx")) return ComplaintAttachmentFileType.DOCX;
  if (name.endsWith(".pdf")) return ComplaintAttachmentFileType.PDF;
  return "unknown";
}
