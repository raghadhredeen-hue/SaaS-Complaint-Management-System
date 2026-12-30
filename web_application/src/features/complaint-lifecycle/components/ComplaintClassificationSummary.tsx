import { useTranslation } from "react-i18next";

import type { ComplaintForStaffResponse } from "../../../api-client/generated";
import { useDomainEnumLabels } from "../../../localization/domainEnumLabels";
import { PriorityLevelBadge } from "../../tenant-setup/components/PriorityLevelBadge";
import { useDepartments } from "../../tenant-setup/hooks/useDepartments";
import { usePriorityLevels } from "../../tenant-setup/hooks/usePriorityLevels";
import { localizedName } from "../../tenant-setup/localizedName";

/**
 * The complaint's department and priority level, named from the tenant's own entries,
 * with where each came from (the analysis, a person, or still waiting / under review).
 * `compact` (the phone cards): both on one line, without where they came from.
 */
export function ComplaintClassificationSummary({ complaint, compact = false }: { complaint: ComplaintForStaffResponse; compact?: boolean }) {
  const { t, i18n } = useTranslation();
  const domainEnumLabel = useDomainEnumLabels();
  const departments = useDepartments();
  const priorityLevels = usePriorityLevels();
  const department = departments.data?.find((item) => item.department_id === complaint.department_id);
  const priorityLevel = priorityLevels.data?.find((item) => item.priority_level_id === complaint.priority_level_id);
  const departmentName = department ? localizedName(department, i18n.language) : complaint.department_id ? t("classification.inactiveDepartment") : "—";
  const priorityBadge = priorityLevel ? <PriorityLevelBadge level={priorityLevel} /> : complaint.priority_level_id ? t("classification.inactiveLevel") : "—";

  if (compact) {
    return <span>{departmentName}{" · "}{priorityBadge}</span>;
  }
  return (
    <div>
      <div>
        {departmentName}
        {" · "}
        <small>{domainEnumLabel("department_routing_state", complaint.department_routing_state)}</small>
      </div>
      <div>
        {priorityBadge}
        {" · "}
        <small>{domainEnumLabel("priority_assignment_state", complaint.priority_assignment_state)}</small>
      </div>
    </div>
  );
}
