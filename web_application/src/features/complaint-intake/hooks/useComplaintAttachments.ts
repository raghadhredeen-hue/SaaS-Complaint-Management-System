import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { downloadApiFile } from "../../../api-client/apiFileDownload";
import {
  ComplaintAttachmentsService,
  type ComplaintAttachmentResponse,
  type ComplaintAttachmentRulesResponse,
} from "../../../api-client/generated";

/** Data only (SRP): the files attached to a complaint (FR-30). Who sees which file is the server's rule. */
const complaintAttachmentsKey = (complaintId: string) => ["complaints", complaintId, "attachments"] as const;

/** What a file must be to be attached: the server's own limits, which never change while the page is open. */
export function useComplaintAttachmentRules() {
  return useQuery({
    queryKey: ["complaint-attachment-rules"],
    queryFn: () => ComplaintAttachmentsService.getComplaintAttachmentRules(),
    staleTime: Infinity,
  });
}

export function useComplaintAttachments(complaintId: string) {
  return useQuery({
    queryKey: complaintAttachmentsKey(complaintId),
    queryFn: () => ComplaintAttachmentsService.listComplaintAttachments({ complaintId }),
  });
}

export function useAddComplaintAttachment(complaintId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => addComplaintAttachment(complaintId, file),
    onSettled: () => void queryClient.invalidateQueries({ queryKey: complaintAttachmentsKey(complaintId) }),
  });
}

export function useRemoveComplaintAttachment(complaintId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (complaintAttachmentId: string) =>
      ComplaintAttachmentsService.removeComplaintAttachment({ complaintId, complaintAttachmentId }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: complaintAttachmentsKey(complaintId) }),
  });
}

export function addComplaintAttachment(complaintId: string, file: File): Promise<ComplaintAttachmentResponse> {
  // The generated body types a binary field as a string; the generated request sends a File as the file itself.
  return ComplaintAttachmentsService.addComplaintAttachment({ complaintId, formData: { file: file as unknown as string } });
}

export function downloadComplaintAttachment(complaintId: string, attachment: ComplaintAttachmentResponse): Promise<void> {
  return downloadApiFile(
    `/api/v1/complaints/${complaintId}/attachments/${attachment.complaint_attachment_id}`,
    attachment.file_name,
  );
}

/** Why a chosen file cannot be attached, checked before sending it (the server checks again): or null. */
export function attachmentFileProblem(file: File, rules: ComplaintAttachmentRulesResponse): "type" | "size" | null {
  const name = file.name.toLowerCase();
  if (file.size === 0 || !rules.allowed_extensions.some((extension) => name.endsWith(extension))) return "type";
  if (file.size > rules.maximum_size_in_bytes) return "size";
  return null;
}
