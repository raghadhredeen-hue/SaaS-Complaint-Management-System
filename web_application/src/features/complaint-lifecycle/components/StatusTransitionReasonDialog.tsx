import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { ComplaintStatus } from "../../../api-client/generated";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { Button } from "../../../design-system/Button";
import { ModalDialog } from "../../../design-system/ModalDialog";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TextInput } from "../../../design-system/TextInput";
import { useDomainEnumLabels } from "../../../localization/domainEnumLabels";

/** Asks for the reason of a transition that requires one (reopening, closing a new complaint). Input only. */
interface StatusTransitionReasonDialogProps {
  newStatus: ComplaintStatus | null;
  isSending: boolean;
  onConfirm: (transitionReason: string) => void;
  onCancel: () => void;
}

export function StatusTransitionReasonDialog({ newStatus, isSending, onConfirm, onCancel }: StatusTransitionReasonDialogProps) {
  const { t } = useTranslation();
  const domainEnumLabel = useDomainEnumLabels();
  const [transitionReason, setTransitionReason] = useState("");

  return (
    <ModalDialog
      isOpen={newStatus !== null}
      title={t("statusTransitions.reasonDialogTitle", {
        status: newStatus ? domainEnumLabel("complaint_status", newStatus) : "",
      })}
      onClose={onCancel}
    >
      <TextInput
        label={t("statusTransitions.reasonLabel")}
        hint={t("statusTransitions.reasonRequiredHint")}
        value={transitionReason}
        onChange={setTransitionReason}
        maxLength={fieldLimits.transitionReason}
        multiline
        required
      />
      <div className={pageStyles.formActions}>
        <Button variant="secondary" onClick={onCancel}>{t("statusTransitions.cancel")}</Button>
        <Button
          variant="primary"
          disabled={isSending || transitionReason.trim() === ""}
          onClick={() => onConfirm(transitionReason)}
        >
          {t("statusTransitions.confirm")}
        </Button>
      </div>
    </ModalDialog>
  );
}
