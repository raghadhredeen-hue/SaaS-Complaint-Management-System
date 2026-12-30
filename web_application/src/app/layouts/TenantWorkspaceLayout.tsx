import { Building2, ClipboardList, FileText, Landmark, Layers, Palette, ShieldCheck, SlidersHorizontal, Tags, UserCheck, Users } from "lucide-react";
import { useTranslation } from "react-i18next";

import { PermissionCode } from "../../api-client/generated";
import { useAccountPermissions } from "../../authentication/useStoredAuthentication";
import { AreaFrame } from "./AreaFrame";
import { useTenantAreaIdentity } from "./areaIdentity";
import styles from "./Layouts.module.css";
import { NavigationLink } from "./NavigationLink";

/**
 * Tenant admin and employee area. Settings links appear only for the permissions the account holds.
 *
 * Sprint 4 (automatic analysis): the complaints and the settings of Sprints 1 to 4. The reports and the audit log
 * return with their pages (Sprint 6).
 */
export function TenantWorkspaceLayout() {
  const { t } = useTranslation();
  const identity = useTenantAreaIdentity();
  const permissions = useAccountPermissions();
  const settingsLinks = [
    { to: "settings/profile", icon: Landmark, label: t("layout.tenantProfile"), permission: PermissionCode.TENANT_PROFILE_MANAGE },
    { to: "settings/branding", icon: Palette, label: t("layout.tenantBranding"), permission: PermissionCode.TENANT_BRANDING_MANAGE },
    { to: "settings/departments", icon: Building2, label: t("layout.departments"), permission: PermissionCode.DEPARTMENTS_MANAGE },
    { to: "settings/complaint-types", icon: Tags, label: t("layout.complaintTypes"), permission: PermissionCode.COMPLAINT_TYPES_MANAGE },
    { to: "settings/employees", icon: Users, label: t("layout.employees"), permission: PermissionCode.EMPLOYEE_ACCOUNTS_MANAGE },
    { to: "settings/roles", icon: ShieldCheck, label: t("layout.roles"), permission: PermissionCode.ROLES_MANAGE },
    { to: "settings/complaint-form", icon: FileText, label: t("layout.complaintForm"), permission: PermissionCode.COMPLAINT_FORM_MANAGE },
    { to: "settings/priority-levels", icon: Layers, label: t("layout.priorityLevels"), permission: PermissionCode.PRIORITY_LEVELS_MANAGE },
    { to: "settings/ai-analysis", icon: SlidersHorizontal, label: t("layout.aiAnalysisSettings"), permission: PermissionCode.AI_ANALYSIS_SETTINGS_MANAGE },
    { to: "settings/permission-delegations", icon: UserCheck, label: t("layout.permissionDelegations"), permission: PermissionCode.PERMISSION_DELEGATIONS_MANAGE },
  ] as const;
  const visibleSettingsLinks = settingsLinks.filter((link) => permissions.has(link.permission));

  return (
    <AreaFrame
      identity={identity}
      navigationLinks={
        <>
          <NavigationLink to="complaints" icon={ClipboardList} label={t("layout.complaints")} end />
          {visibleSettingsLinks.length > 0 && <span className={styles.navigationGroup}>{t("layout.settings")}</span>}
          {visibleSettingsLinks.map((link) => (
            <NavigationLink key={link.to} to={link.to} icon={link.icon} label={link.label} />
          ))}
        </>
      }
    />
  );
}
