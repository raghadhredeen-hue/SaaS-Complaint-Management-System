import { CalendarCheck, CalendarX } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import { Button } from "../../../design-system/Button";
import { DateInput } from "../../../design-system/DateInput";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { ModalDialog } from "../../../design-system/ModalDialog";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { useToast } from "../../../design-system/Toasts";
import { useDateFormatting } from "../../../localization/useDateFormatting";
import { tenantToday } from "../../complaint-search-and-reporting/tenantDayBoundary";
import { useSetComplaintDueDate } from "../hooks/useComplaintDueDate";

interface ComplaintDueDateDialogProps {
  isOpen: boolean;
  complaintId: string;
  referenceNumber: string;
  dueDate: string | null;
  onClose: () => void;
}

/**
 * Setting or clearing a complaint's due date (FR-34), for the tenant admin and the assigned employee who holds
 * the permission. A day from today on, in the organization's calendar; the server checks the same rule.
 */
export function ComplaintDueDateDialog({ isOpen, complaintId, referenceNumber, dueDate, onClose }: ComplaintDueDateDialogProps) {
  const { t } = useTranslation();
  return (
    <ModalDialog isOpen={isOpen} title={t("dueDate.dialogTitle", { reference: referenceNumber })} onClose={onClose}>
      <DueDateForm complaintId={complaintId} referenceNumber={referenceNumber} dueDate={dueDate} onClose={onClose} />
    </ModalDialog>
  );
}

function DueDateForm({ complaintId, referenceNumber, dueDate, onClose }: Omit<ComplaintDueDateDialogProps, "isOpen">) {
  const { t } = useTranslation();
  const { timeZone, formatDay } = useDateFormatting();
  const setDueDate = useSetComplaintDueDate(complaintId);
  const showToast = useToast();
  const today = tenantToday(timeZone);
  const [day, setDay] = useState(dueDate && dueDate >= today ? dueDate : "");

  function save(chosen: string | null) {
    setDueDate.mutate(chosen, {
      onSuccess: () => {
        onClose();
        showToast(chosen
          ? t("dueDate.saved", { reference: referenceNumber, day: formatDay(chosen) })
          : t("dueDate.cleared", { reference: referenceNumber }));
      },
    });
  }

  return (
    <>
      <DateInput label={t("dueDate.day")} value={day} min={today} onChange={setDay} />
      <p className={pageStyles.intro}>{t("dueDate.hint")}</p>
      {setDueDate.error && <ErrorNotice message={t(`apiErrors.${apiErrorCode(setDueDate.error)}`)} />}
      <div className={pageStyles.formActions}>
        {dueDate && (
          <Button variant="secondary" icon={CalendarX} disabled={setDueDate.isPending} onClick={() => save(null)}>
            {t("dueDate.clear")}
          </Button>
        )}
        <Button variant="secondary" onClick={onClose}>{t("dueDate.cancel")}</Button>
        <Button variant="primary" icon={CalendarCheck} disabled={setDueDate.isPending || day === "" || day < today} onClick={() => save(day)}>
          {t("dueDate.save")}
        </Button>
      </div>
    </>
  );
}
