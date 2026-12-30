import { ArrowUpFromLine } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { Button } from "../../../design-system/Button";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { ModalDialog } from "../../../design-system/ModalDialog";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TextInput } from "../../../design-system/TextInput";
import { useToast } from "../../../design-system/Toasts";
import { useEscalateComplaint } from "../hooks/useComplaintEscalations";

interface ComplaintEscalationDialogProps {
  isOpen: boolean;
  complaintId: string;
  referenceNumber: string;
  onClose: () => void;
}

/** The assigned employee raises the complaint to the tenant admin with a reason (FR-39); its status does not change. */
export function ComplaintEscalationDialog({ isOpen, complaintId, referenceNumber, onClose }: ComplaintEscalationDialogProps) {
  const { t } = useTranslation();
  return (
    <ModalDialog isOpen={isOpen} title={t("escalation.dialogTitle", { reference: referenceNumber })} onClose={onClose}>
      <EscalationForm complaintId={complaintId} referenceNumber={referenceNumber} onClose={onClose} />
    </ModalDialog>
  );
}

function EscalationForm({ complaintId, referenceNumber, onClose }: Omit<ComplaintEscalationDialogProps, "isOpen">) {
  const { t } = useTranslation();
  const escalate = useEscalateComplaint(complaintId);
  const showToast = useToast();
  const [reason, setReason] = useState("");

  function confirm() {
    escalate.mutate(reason, {
      onSuccess: () => {
        onClose();
        showToast(t("escalation.done", { reference: referenceNumber }));
      },
    });
  }

  return (
    <>
      <p className={pageStyles.intro}>{t("escalation.intro")}</p>
      <TextInput
        label={t("escalation.reasonLabel")}
        value={reason}
        onChange={setReason}
        maxLength={fieldLimits.escalationReason}
        multiline
        required
      />
      {escalate.error && <ErrorNotice message={t(`apiErrors.${apiErrorCode(escalate.error)}`)} />}
      <div className={pageStyles.formActions}>
        <Button variant="secondary" onClick={onClose}>{t("escalation.cancel")}</Button>
        <Button variant="primary" icon={ArrowUpFromLine} disabled={escalate.isPending || reason.trim() === ""} onClick={confirm}>
          {t("escalation.confirm")}
        </Button>
      </div>
    </>
  );
}
