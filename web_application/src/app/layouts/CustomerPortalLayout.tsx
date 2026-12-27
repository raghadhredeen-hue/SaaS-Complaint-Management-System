import { ClipboardList, FilePlus } from "lucide-react";
import { useTranslation } from "react-i18next";

import { AreaFrame } from "./AreaFrame";
import { useTenantAreaIdentity } from "./areaIdentity";
import { NavigationLink } from "./NavigationLink";

/** Customer area: their complaints and a new complaint. */
export function CustomerPortalLayout() {
  const { t } = useTranslation();
  const identity = useTenantAreaIdentity();
  return (
    <AreaFrame
      identity={identity}
      navigationLinks={
        <>
          <NavigationLink to="/my-complaints" icon={ClipboardList} label={t("layout.myComplaints")} end />
          <NavigationLink to="/my-complaints/new" icon={FilePlus} label={t("layout.newComplaint")} />
        </>
      }
    />
  );
}
