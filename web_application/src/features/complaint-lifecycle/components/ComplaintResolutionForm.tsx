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
import { useComplaintResolution } from "../hooks/useComplaintResolution";

interface ComplaintResolutionFormProps {
  complaintId: string;
  referenceNumber: string;
  isOpen: boolean;
  onClose: () => void;
}

/** The resolution summary is required before a complaint becomes `resolved` (FR-19). */
export function ComplaintResolutionForm({ complaintId, referenceNumber, isOpen, onClose }: ComplaintResolutionFormProps) {
  const { t } = useTranslation();
  const showToast = useToast();
  const resolution = useComplaintResolution(complaintId);
  const [resolutionSummary, setResolutionSummary] = useState("");

  return (
    <ModalDialog isOpen={isOpen} title={t("resolution.title")} onClose={onClose}>
      {resolution.error && <ErrorNotice message={t(`apiErrors.${apiErrorCode(resolution.error)}`)} />}
      <TextInput
        label={t("resolution.summary")}
        hint={t("resolution.summaryHint")}
        value={resolutionSummary}
        onChange={setResolutionSummary}
        maxLength={fieldLimits.resolutionSummary}
        multiline
        required
      />
      <div className={pageStyles.formActions}>
        <Button variant="secondary" onClick={onClose}>{t("resolution.cancel")}</Button>
        <Button
          variant="primary"
          disabled={resolution.isPending || resolutionSummary.trim() === ""}
          onClick={() =>
            resolution.mutate(resolutionSummary, {
              onSuccess: () => {
                onClose();
                showToast(t("toasts.resolved", { reference: referenceNumber }));
              },
            })
          }
        >
          {t("resolution.confirm")}
        </Button>
      </div>
    </ModalDialog>
  );
}
