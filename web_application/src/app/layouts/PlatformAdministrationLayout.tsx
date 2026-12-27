import { Building2 } from "lucide-react";
import { useTranslation } from "react-i18next";

import { AreaFrame } from "./AreaFrame";
import { usePlatformAreaIdentity } from "./areaIdentity";
import { NavigationLink } from "./NavigationLink";

/**
 * The super admin's area. Sprint 1 (account management): the organizations (FR-01). The dashboard (FR-03), the
 * subscription plans (FR-02) and the platform log return with Sprints 2 and 6.
 */
export function PlatformAdministrationLayout() {
  const { t } = useTranslation();
  const identity = usePlatformAreaIdentity();
  return (
    <AreaFrame
      identity={identity}
      navigationLinks={
        <>
          <NavigationLink to="tenants" icon={Building2} label={t("platform.tenantsTitle")} />
        </>
      }
    />
  );
}
