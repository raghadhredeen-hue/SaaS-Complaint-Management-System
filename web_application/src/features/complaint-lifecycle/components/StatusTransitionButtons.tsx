import { useTranslation } from "react-i18next";

import { ComplaintStatus } from "../../../api-client/generated";
import { Button } from "../../../design-system/Button";
import { useDomainEnumLabels } from "../../../localization/domainEnumLabels";
import { useStatusTransitionFlow } from "../hooks/useStatusTransitionFlow";
import { StatusTransitionReasonDialog } from "./StatusTransitionReasonDialog";

/**
 * One button per transition the rules allow from the current status. Reopening is one of them (FR-29).
 * The forward step of a complaint's path is the primary button; the others (close a new complaint, reopen) stay
 * secondary. Display only: which transitions are allowed still comes from the rules alone.
 */
const FORWARD_STEP: Record<ComplaintStatus, ComplaintStatus | null> = {
  [ComplaintStatus.NEW]: ComplaintStatus.IN_PROGRESS,
  [ComplaintStatus.IN_PROGRESS]: ComplaintStatus.RESOLVED,
  [ComplaintStatus.RESOLVED]: ComplaintStatus.CLOSED,
  [ComplaintStatus.CLOSED]: null,
};

interface StatusTransitionButtonsProps {
  complaintId: string;
  referenceNumber: string;
  currentStatus: ComplaintStatus;
  onResolutionRequested: () => void;
}

export function StatusTransitionButtons({ complaintId, referenceNumber, currentStatus, onResolutionRequested }: StatusTransitionButtonsProps) {
  const { t } = useTranslation();
  const domainEnumLabel = useDomainEnumLabels();
  const flow = useStatusTransitionFlow(complaintId, referenceNumber, currentStatus, onResolutionRequested);

  return (
    <>
      {flow.allowedTransitions.map((rule) => (
        <Button
          key={rule.new_status}
          variant={rule.new_status === FORWARD_STEP[currentStatus] ? "primary" : "secondary"}
          disabled={flow.isRecording}
          onClick={() => flow.requestTransition(rule.new_status)}
        >
          {t("statusTransitions.moveTo", { status: domainEnumLabel("complaint_status", rule.new_status) })}
        </Button>
      ))}
      <StatusTransitionReasonDialog
        newStatus={flow.statusAwaitingReason}
        isSending={flow.isRecording}
        onConfirm={flow.confirmReason}
        onCancel={flow.cancelReason}
      />
    </>
  );
}
