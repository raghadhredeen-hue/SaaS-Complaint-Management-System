import { PermissionCode } from "../../api-client/generated";

/** The text keys (`roles.permissions.*`) of the permissions a role may hold, in the order they are shown. */
export const ROLE_PERMISSION_TEXT_KEYS: Partial<Record<PermissionCode, string>> = {
  [PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD]: "statusTransitions",
  [PermissionCode.COMPLAINT_RESOLUTION_DOCUMENT]: "resolution",
  [PermissionCode.COMPLAINT_INTERNAL_COMMENTS_WRITE]: "internalComments",
  [PermissionCode.COMPLAINT_DUE_DATE_SET]: "dueDate",
  [PermissionCode.COMPLAINT_ESCALATIONS_RAISE]: "escalations",
};

export const ROLE_PERMISSION_ORDER: PermissionCode[] = [
  PermissionCode.COMPLAINT_STATUS_TRANSITIONS_RECORD,
  PermissionCode.COMPLAINT_RESOLUTION_DOCUMENT,
  PermissionCode.COMPLAINT_INTERNAL_COMMENTS_WRITE,
  PermissionCode.COMPLAINT_DUE_DATE_SET,
  PermissionCode.COMPLAINT_ESCALATIONS_RAISE,
];

/** The permissions the server offers, in the order above (a code without a text is left out). */
export function orderedRolePermissionCodes(offered: readonly PermissionCode[]): PermissionCode[] {
  return ROLE_PERMISSION_ORDER.filter((code) => offered.includes(code));
}
