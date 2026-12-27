import { UserRound } from "lucide-react";
import { useTranslation } from "react-i18next";

import { AreaFrame } from "./AreaFrame";
import { useTenantAreaIdentity } from "./areaIdentity";
import { NavigationLink } from "./NavigationLink";

/** Customer area. Sprint 1 (account management): my profile; their complaints and a new complaint return with Sprints 3 and 5. */
export function CustomerPortalLayout() {
  const { t } = useTranslation();
  const identity = useTenantAreaIdentity();
  return (
    <AreaFrame
      identity={identity}
      navigationLinks={
        <>
          <NavigationLink to="/my-profile" icon={UserRound} label={t("layout.myProfile")} />
        </>
      }
    />
  );
}
