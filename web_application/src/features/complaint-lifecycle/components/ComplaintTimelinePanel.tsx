import { Building2, Layers } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import {
  PermissionCode,
  type ComplaintForCustomerResponse,
  type ComplaintForStaffResponse,
} from "../../../api-client/generated";
import { useAccountPermissions } from "../../../authentication/useStoredAuthentication";
import { Button } from "../../../design-system/Button";
import { ChoiceDialog } from "../../../design-system/ChoiceDialog";
import { useToast } from "../../../design-system/Toasts";
import { ComplaintAttachmentList } from "../../complaint-intake/components/ComplaintAttachmentList";
import { ComplaintFormAnswerList } from "../../complaint-intake/components/ComplaintFormAnswerList";
import { ComplaintExtractedDetails } from "../../complaint-analysis/components/ComplaintExtractedDetails";
import { PossibleDuplicateOf } from "../../complaint-analysis/components/PossibleDuplicate";
import { SimilarComplaints } from "../../complaint-analysis/components/SimilarComplaints";
import { useComplaintDepartmentRouting } from "../../complaint-analysis/hooks/useComplaintDepartmentRouting";
import { useComplaintPriorityLevelAssignment } from "../../complaint-analysis/hooks/useComplaintPriorityLevelAssignment";
import { useDepartments } from "../../tenant-setup/hooks/useDepartments";
import { usePriorityLevels } from "../../tenant-setup/hooks/usePriorityLevels";
import { localizedName } from "../../tenant-setup/localizedName";
import { isStaffComplaint } from "../isStaffComplaint";
import { ComplaintClassificationSummary } from "./ComplaintClassificationSummary";
import { ComplaintStatusTransitionTimeline } from "./ComplaintStatusTransitionTimeline";
import styles from "./ComplaintTimelinePanel.module.css";
import { ComplaintTypeName } from "./ComplaintTypeName";

type OpenDialog = "priorityLevel" | "department" | null;

/**
 * Everything about one complaint, opened under its row in the list (there is no separate details page):
 * its text and form answers (FR-09), the rating of its resolution (FR-32), the actions this account may take on it,
 * the details found in its text (FR-40) and its possible duplicate, for the staff,
 * its files (FR-30), the staff's internal notes and escalations (FR-18, FR-39) and the similar complaints (FR-35),
 * neither for the customer, and its timeline (FR-16, FR-37).
 * Each action button appears only for the permission it needs; the server checks every call again.
 *
 * Sprint 4 (automatic analysis): the complaint's text, form answers and files for both; for the staff, its
 * classification with the manual routing and priority, its type, the details found in its text, its possible
 * duplicate and the similar complaints; for the customer, its timeline. The staff's timeline, the assignment, status
 * changes, resolution, due date, escalation and notes return with Sprint 5, the rating and the audit log with Sprint 6.
 */
export function ComplaintTimelinePanel({ complaint }: { complaint: ComplaintForStaffResponse | ComplaintForCustomerResponse }) {
  return (
    <div className={styles.panel} id={`complaint-panel-${complaint.complaint_id}`}>
      <p>{complaint.complaint_description}</p>
      <ComplaintFormAnswerList complaintId={complaint.complaint_id} />
      {isStaffComplaint(complaint) && <StaffFactsAndActions complaint={complaint} />}
      <ComplaintAttachmentList complaintId={complaint.complaint_id} status={complaint.status} />
      {isStaffComplaint(complaint) && <SimilarComplaints complaintId={complaint.complaint_id} />}
      {!isStaffComplaint(complaint) && <ComplaintStatusTransitionTimeline complaintId={complaint.complaint_id} />}
    </div>
  );
}

function StaffFactsAndActions({ complaint }: { complaint: ComplaintForStaffResponse }) {
  const { t, i18n } = useTranslation();
  const permissions = useAccountPermissions();
  const [openDialog, setOpenDialog] = useState<OpenDialog>(null);
  const departments = useDepartments();
  const priorityLevels = usePriorityLevels();
  const priorityLevelAssignment = useComplaintPriorityLevelAssignment(complaint.complaint_id);
  const departmentRouting = useComplaintDepartmentRouting(complaint.complaint_id);
  const showToast = useToast();
  const close = () => setOpenDialog(null);
  const reference = complaint.reference_number;
  /** Closes the dialog and confirms what was saved. */
  const closeAndConfirm = (message: string) => () => {
    close();
    showToast(message);
  };

  return (
    <>
      <div className={styles.facts}>
        <div>
          <span className={styles.factLabel}>{t("complaints.classification")}</span>
          <ComplaintClassificationSummary complaint={complaint} />
        </div>
        {complaint.complaint_type_id && (
          <div>
            <span className={styles.factLabel}>{t("complaintTypes.label")}</span>
            <ComplaintTypeName complaintTypeId={complaint.complaint_type_id} />
          </div>
        )}
        {complaint.extracted_complaint_details && complaint.extracted_complaint_details.length > 0 && (
          <div>
            <span className={styles.factLabel}>{t("extractedDetails.label")}</span>
            <ComplaintExtractedDetails details={complaint.extracted_complaint_details} />
          </div>
        )}
        {complaint.possible_duplicate_of && (
          <div>
            <span className={styles.factLabel}>{t("possibleDuplicate.label")}</span>
            <PossibleDuplicateOf original={complaint.possible_duplicate_of} />
          </div>
        )}
      </div>

      <div className={styles.actions}>
        {permissions.has(PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN) && (
          <Button variant="secondary" icon={Layers} onClick={() => setOpenDialog("priorityLevel")}>{t("classification.setPriorityLevel")}</Button>
        )}
        {permissions.has(PermissionCode.COMPLAINT_DEPARTMENT_ROUTE) && (
          <Button variant="secondary" icon={Building2} onClick={() => setOpenDialog("department")}>{t("classification.routeToDepartment")}</Button>
        )}
      </div>

      <ChoiceDialog
        isOpen={openDialog === "priorityLevel"}
        title={t("classification.setPriorityLevel")}
        label={t("classification.priorityLevel")}
        placeholder={t("classification.choosePriorityLevel")}
        confirmLabel={t("classification.save")}
        cancelLabel={t("classification.cancel")}
        options={(priorityLevels.data ?? []).map((item) => ({ value: item.priority_level_id, label: localizedName(item, i18n.language) }))}
        initialValue={complaint.priority_level_id ?? ""}
        isSending={priorityLevelAssignment.isPending}
        errorMessage={priorityLevelAssignment.error ? t(`apiErrors.${apiErrorCode(priorityLevelAssignment.error)}`) : undefined}
        onConfirm={(levelId) => {
          const level = priorityLevels.data?.find((item) => item.priority_level_id === levelId);
          priorityLevelAssignment.mutate(levelId, {
            onSuccess: closeAndConfirm(t("toasts.priorityLevelSet", { reference, level: level ? localizedName(level, i18n.language) : "" })),
          });
        }}
        onClose={close}
      />
      <ChoiceDialog
        isOpen={openDialog === "department"}
        title={t("classification.routeToDepartment")}
        label={t("classification.department")}
        placeholder={t("classification.chooseDepartment")}
        confirmLabel={t("classification.save")}
        cancelLabel={t("classification.cancel")}
        options={(departments.data ?? []).map((item) => ({ value: item.department_id, label: localizedName(item, i18n.language) }))}
        initialValue={complaint.department_id ?? ""}
        isSending={departmentRouting.isPending}
        errorMessage={departmentRouting.error ? t(`apiErrors.${apiErrorCode(departmentRouting.error)}`) : undefined}
        onConfirm={(departmentId) => {
          const department = departments.data?.find((item) => item.department_id === departmentId);
          departmentRouting.mutate(departmentId, {
            onSuccess: closeAndConfirm(t("toasts.routed", { reference, department: department ? localizedName(department, i18n.language) : "" })),
          });
        }}
        onClose={close}
      />
    </>
  );
}
