import { Building2, LayoutDashboard, Layers } from "lucide-react";
import { useTranslation } from "react-i18next";

import { AreaFrame } from "./AreaFrame";
import { usePlatformAreaIdentity } from "./areaIdentity";
import { NavigationLink } from "./NavigationLink";

/**
 * The super admin's area. Sprint 2 (platform administration and tenant setup): the dashboard first (FR-03), then the
 * organizations (FR-01) and the subscription plans (FR-02). The platform log returns with Sprint 6.
 */
export function PlatformAdministrationLayout() {
  const { t } = useTranslation();
  const identity = usePlatformAreaIdentity();
  return (
    <AreaFrame
      identity={identity}
      navigationLinks={
        <>
          <NavigationLink to="dashboard" icon={LayoutDashboard} label={t("layout.platformDashboard")} />
          <NavigationLink to="tenants" icon={Building2} label={t("platform.tenantsTitle")} />
          <NavigationLink to="subscription-plans" icon={Layers} label={t("layout.subscriptionPlans")} />
        </>
      }
    />
  );
}
