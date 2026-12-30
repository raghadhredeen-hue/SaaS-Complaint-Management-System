import { useTranslation } from "react-i18next";

import { PermissionCode } from "../../../api-client/generated";
import { useAccountPermissions } from "../../../authentication/useStoredAuthentication";
import { useComplaintTypes } from "../../tenant-setup/hooks/useComplaintTypes";
import { localizedName } from "../../tenant-setup/localizedName";

/**
 * The complaint type the customer chose (D17), in the interface language. The tenant admin reads every type;
 * another employee reads the selectable ones, so a type stopped since reads «نوع موقوف».
 */
export function ComplaintTypeName({ complaintTypeId }: { complaintTypeId: string }) {
  const { t, i18n } = useTranslation();
  const permissions = useAccountPermissions();
  const complaintTypes = useComplaintTypes({ includeInactive: permissions.has(PermissionCode.COMPLAINT_TYPES_MANAGE) });
  const complaintType = complaintTypes.data?.find((item) => item.complaint_type_id === complaintTypeId);
  if (complaintTypes.isPending) return <span>…</span>;
  return <span>{complaintType ? localizedName(complaintType, i18n.language) : t("complaintTypes.inactiveType")}</span>;
}
