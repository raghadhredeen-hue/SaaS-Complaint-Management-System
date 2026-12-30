import { ArrowUpFromLine, Building2, Layers, Pencil, UserCheck } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import {
  ComplaintStatus,
  PermissionCode,
  type ComplaintForCustomerResponse,
  type ComplaintForStaffResponse,
} from "../../../api-client/generated";
import { useAccountPermissions, useStoredAuthentication } from "../../../authentication/useStoredAuthentication";
import { Button } from "../../../design-system/Button";
import { ChoiceDialog } from "../../../design-system/ChoiceDialog";
import { IconButton } from "../../../design-system/IconButton";
import { useToast } from "../../../design-system/Toasts";
import { useDateFormatting } from "../../../localization/useDateFormatting";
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
import { useEmployeeAccounts } from "../../user-accounts/hooks/useEmployeeAccounts";
import { useComplaintAssignment } from "../hooks/useComplaintAssignment";
import { isStaffComplaint } from "../isStaffComplaint";
import { ComplaintClassificationSummary } from "./ComplaintClassificationSummary";
import { ComplaintDueDateDialog } from "./ComplaintDueDateDialog";
import { ComplaintEscalationDialog } from "./ComplaintEscalationDialog";
import { ComplaintOverdueBadge } from "./ComplaintOverdueBadge";
import { ComplaintResolutionForm } from "./ComplaintResolutionForm";
import { ComplaintStatusTransitionTimeline } from "./ComplaintStatusTransitionTimeline";
import styles from "./ComplaintTimelinePanel.module.css";
import { ComplaintTypeName } from "./ComplaintTypeName";
import { InternalNotes } from "./InternalNotes";
import { StatusTransitionButtons } from "./StatusTransitionButtons";

type OpenDialog = "assignment" | "priorityLevel" | "department" | "dueDate" | "escalation" | null;

/**
 * Everything about one complaint, opened under its row in the list (there is no separate details page):
 * its text and form answers (FR-09), the rating of its resolution (FR-32), the actions this account may take on it,
 * the details found in its text (FR-40) and its possible duplicate, for the staff,
 * its files (FR-30), the staff's internal notes and escalations (FR-18, FR-39) and the similar complaints (FR-35),
 * neither for the customer, and its timeline (FR-16, FR-37).
 * Each action button appears only for the permission it needs; the server checks every call again.
 *
 * Sprint 5 (complaint handling): everything above except the rating of its resolution (FR-32), which returns with
 * Sprint 6 together with the complaint's audit log (FR-23).
 */
export function ComplaintTimelinePanel({ complaint }: { complaint: ComplaintForStaffResponse | ComplaintForCustomerResponse }) {
  const { t } = useTranslation();
  const permissions = useAccountPermissions();
  const [isResolving, setIsResolving] = useState(false);

  return (
    <div className={styles.panel} id={`complaint-panel-${complaint.complaint_id}`}>
      <p>{complaint.complaint_description}</p>
      <ComplaintFormAnswerList complaintId={complaint.complaint_id} />
      {complaint.resolution_summary && (
        <p><strong>{t("resolution.summary")}: </strong>{complaint.resolution_summary}</p>
      )}
      {isStaffComplaint(complaint) && <StaffFactsAndActions complaint={complaint} onResolutionRequested={() => setIsResolving(true)} />}
      <ComplaintAttachmentList complaintId={complaint.complaint_id} status={complaint.status} />
      {isStaffComplaint(complaint) && (
        <InternalNotes complaintId={complaint.complaint_id} mayWrite={permissions.has(PermissionCode.COMPLAINT_INTERNAL_COMMENTS_WRITE)} />
      )}
      {isStaffComplaint(complaint) && <SimilarComplaints complaintId={complaint.complaint_id} />}
      <ComplaintStatusTransitionTimeline complaintId={complaint.complaint_id} />
      <ComplaintResolutionForm complaintId={complaint.complaint_id} referenceNumber={complaint.reference_number} isOpen={isResolving} onClose={() => setIsResolving(false)} />
    </div>
  );
}

function StaffFactsAndActions({ complaint, onResolutionRequested }: { complaint: ComplaintForStaffResponse; onResolutionRequested: () => void }) {
  const { t, i18n } = useTranslation();
  const permissions = useAccountPermissions();
  const authentication = useStoredAuthentication();
  const [openDialog, setOpenDialog] = useState<OpenDialog>(null);
  const mayAssign = permissions.has(PermissionCode.COMPLAINT_ASSIGNMENT_MANAGE);
  // With the deactivated ones: a closed complaint still names who handled it (FR-06); the picker lists the active only.
  const employees = useEmployeeAccounts({ enabled: mayAssign, includeInactive: true });
  const departments = useDepartments();
  const priorityLevels = usePriorityLevels();
  const assignment = useComplaintAssignment(complaint.complaint_id);
  const priorityLevelAssignment = useComplaintPriorityLevelAssignment(complaint.complaint_id);
  const departmentRouting = useComplaintDepartmentRouting(complaint.complaint_id);
  const showToast = useToast();
  const { formatDay } = useDateFormatting();
  const close = () => setOpenDialog(null);
  const reference = complaint.reference_number;
  /** Closes the dialog and confirms what was saved. */
  const closeAndConfirm = (message: string) => () => {
    close();
    showToast(message);
  };

  const isAssignedToMe = complaint.assigned_employee_account_id === authentication?.account.account_id;
  const mayEscalate =
    permissions.has(PermissionCode.COMPLAINT_ESCALATIONS_RAISE) && isAssignedToMe && complaint.status !== ComplaintStatus.CLOSED;
  const assignedName = isAssignedToMe
      ? t("assignment.you")
      : employees.data?.find((item) => item.account_id === complaint.assigned_employee_account_id)?.display_name;
  // Employees of the complaint's department come first in the list the admin picks from.
  const employeeOptions = (employees.data ?? []).filter((item) => item.is_active)
    .sort((a, b) => Number(b.department_id === complaint.department_id) - Number(a.department_id === complaint.department_id))
    .map((item) => ({ value: item.account_id, label: item.display_name }));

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
        <div>
          <span className={styles.factLabel}>{t("assignment.assignedEmployee")}</span>
          {complaint.assigned_employee_account_id ? (assignedName ?? "—") : t("assignment.unassigned")}
        </div>
        <div>
          <span className={styles.factLabel}>{t("dueDate.label")}</span>
          <span className={styles.dueDate}>
            {complaint.due_date ? formatDay(complaint.due_date) : t("dueDate.none")}
            {complaint.is_overdue && <ComplaintOverdueBadge />}
            {permissions.has(PermissionCode.COMPLAINT_DUE_DATE_SET) && (
              <IconButton icon={Pencil} label={t("dueDate.edit")} onClick={() => setOpenDialog("dueDate")} />
            )}
          </span>
        </div>
      </div>

      <div className={styles.actions}>
        {permissions.has(PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD) && (
          <StatusTransitionButtons complaintId={complaint.complaint_id} referenceNumber={complaint.reference_number} currentStatus={complaint.status} onResolutionRequested={onResolutionRequested} />
        )}
        {mayAssign && (
          <Button variant="secondary" icon={UserCheck} onClick={() => setOpenDialog("assignment")}>{t("assignment.assign")}</Button>
        )}
        {permissions.has(PermissionCode.COMPLAINT_PRIORITY_LEVEL_ASSIGN) && (
          <Button variant="secondary" icon={Layers} onClick={() => setOpenDialog("priorityLevel")}>{t("classification.setPriorityLevel")}</Button>
        )}
        {permissions.has(PermissionCode.COMPLAINT_DEPARTMENT_ROUTE) && (
          <Button variant="secondary" icon={Building2} onClick={() => setOpenDialog("department")}>{t("classification.routeToDepartment")}</Button>
        )}
        {mayEscalate && (
          <Button variant="secondary" icon={ArrowUpFromLine} onClick={() => setOpenDialog("escalation")}>{t("escalation.escalate")}</Button>
        )}
      </div>

      <ComplaintDueDateDialog
        isOpen={openDialog === "dueDate"}
        complaintId={complaint.complaint_id}
        referenceNumber={reference}
        dueDate={complaint.due_date}
        onClose={close}
      />
      <ComplaintEscalationDialog isOpen={openDialog === "escalation"} complaintId={complaint.complaint_id} referenceNumber={reference} onClose={close} />

      <ChoiceDialog
        isOpen={openDialog === "assignment"}
        title={t("assignment.assign")}
        label={t("assignment.assignedEmployee")}
        placeholder={t("assignment.chooseEmployee")}
        confirmLabel={t("classification.save")}
        cancelLabel={t("classification.cancel")}
        options={employeeOptions}
        initialValue={complaint.assigned_employee_account_id ?? ""}
        isSending={assignment.isPending}
        errorMessage={assignment.error ? t(`apiErrors.${apiErrorCode(assignment.error)}`) : undefined}
        onConfirm={(employeeId) =>
          assignment.mutate(employeeId, {
            onSuccess: closeAndConfirm(t("toasts.assigned", { reference, name: employeeOptions.find((item) => item.value === employeeId)?.label ?? "" })),
          })
        }
        onClose={close}
      />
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
