import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { ComplaintStatus } from "../../../api-client/generated";
import { useToast } from "../../../design-system/Toasts";
import { useDomainEnumLabels } from "../../../localization/domainEnumLabels";
import { useComplaintStatusTransitionRules } from "./useComplaintStatusTransitionRules";
import { useRecordComplaintStatusTransition } from "./useComplaintStatusTransitions";

/**
 * The flow behind the status transition buttons in the complaint timeline panel.
 *
 * It reads what the transition requires from the rules: a reason opens the
 * reason dialog, a resolution summary hands over to the resolution form (FR-19),
 * and anything else is sent at once. A recorded transition is confirmed with a toast.
 */
export function useStatusTransitionFlow(
  complaintId: string,
  referenceNumber: string,
  currentStatus: ComplaintStatus,
  onResolutionRequested: () => void,
) {
  const { t } = useTranslation();
  const domainEnumLabel = useDomainEnumLabels();
  const showToast = useToast();
  const rules = useComplaintStatusTransitionRules();
  const recordTransition = useRecordComplaintStatusTransition(complaintId);
  const [statusAwaitingReason, setStatusAwaitingReason] = useState<ComplaintStatus | null>(null);

  function confirmRecorded(newStatus: ComplaintStatus) {
    showToast(t("toasts.statusChanged", { reference: referenceNumber, status: domainEnumLabel("complaint_status", newStatus) }));
  }

  /** Returns false when the rules do not allow the transition. */
  function requestTransition(newStatus: ComplaintStatus): boolean {
    const rule = rules.ruleFor(currentStatus, newStatus);
    if (!rule) return false;
    if (rule.required_inputs.includes("resolution_summary")) {
      onResolutionRequested();
    } else if (rule.required_inputs.includes("transition_reason")) {
      setStatusAwaitingReason(newStatus);
    } else {
      recordTransition.mutate({ new_status: newStatus }, { onSuccess: () => confirmRecorded(newStatus) });
    }
    return true;
  }

  function confirmReason(transitionReason: string) {
    if (!statusAwaitingReason) return;
    recordTransition.mutate(
      { new_status: statusAwaitingReason, transition_reason: transitionReason },
      {
        onSuccess: () => {
          confirmRecorded(statusAwaitingReason);
          setStatusAwaitingReason(null);
        },
      },
    );
  }

  return {
    allowedTransitions: rules.transitionsFrom(currentStatus),
    requestTransition,
    statusAwaitingReason,
    confirmReason,
    cancelReason: () => setStatusAwaitingReason(null),
    isRecording: recordTransition.isPending,
    recordingError: recordTransition.error,
  };
}
