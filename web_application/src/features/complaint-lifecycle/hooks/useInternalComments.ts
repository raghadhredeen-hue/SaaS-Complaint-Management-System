import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { InternalCommentsService } from "../../../api-client/generated";

/** Data only (SRP): the internal comments of one complaint, for the staff (FR-18), and writing, editing, deleting one. */

export const internalCommentsKey = (complaintId: string) => ["complaints", complaintId, "internal-comments"] as const;

export function useInternalComments(complaintId: string) {
  return useQuery({
    queryKey: internalCommentsKey(complaintId),
    queryFn: () => InternalCommentsService.listInternalComments({ complaintId }),
  });
}

export function usePostInternalComment(complaintId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (commentText: string) =>
      InternalCommentsService.postInternalComment({ complaintId, requestBody: { comment_text: commentText } }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: internalCommentsKey(complaintId) }),
  });
}

export function useReviseInternalComment(complaintId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ internalCommentId, commentText }: { internalCommentId: string; commentText: string }) =>
      InternalCommentsService.reviseInternalComment({ complaintId, internalCommentId, requestBody: { comment_text: commentText } }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: internalCommentsKey(complaintId) }),
  });
}

export function useDeleteInternalComment(complaintId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (internalCommentId: string) => InternalCommentsService.deleteInternalComment({ complaintId, internalCommentId }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: internalCommentsKey(complaintId) }),
  });
}
