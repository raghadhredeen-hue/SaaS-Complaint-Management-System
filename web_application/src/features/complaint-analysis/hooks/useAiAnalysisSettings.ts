import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { AiAnalysisSettingsService, type AiAnalysisSettingsRevisionRequest } from "../../../api-client/generated";

/** Data only (SRP): the tenant's classification threshold (FR-36). */
const aiAnalysisSettingsKey = ["ai-analysis-settings"] as const;

export function useAiAnalysisSettings() {
  return useQuery({ queryKey: aiAnalysisSettingsKey, queryFn: () => AiAnalysisSettingsService.getAiAnalysisSettings() });
}

export function useReviseAiAnalysisSettings() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (requestBody: AiAnalysisSettingsRevisionRequest) => AiAnalysisSettingsService.reviseAiAnalysisSettings({ requestBody }),
    onSuccess: (saved) => queryClient.setQueryData(aiAnalysisSettingsKey, saved),
  });
}
