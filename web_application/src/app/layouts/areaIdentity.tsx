import { createContext, useContext } from "react";
import { useTranslation } from "react-i18next";

import { useStoredAuthentication } from "../../authentication/useStoredAuthentication";
import { usePlatformSession } from "../../features/platform-administration/platformSessionStore";
import { useDomainEnumLabels } from "../../localization/domainEnumLabels";
import { useTenantBrandColors } from "../../tenant-branding/applyTenantBrandingToCssVariables";
import {
  useSignedInOrganizationBranding,
  useSignedInOrganizationName,
} from "../../tenant-branding/usePublicTenantBranding";
import { useAccountActions, usePlatformAccountActions, type AccountAction } from "./useAccountActions";

/**
 * Who is signed in to an area, as the frame shows it: the area's name next to the platform's (the organization,
 * or "Platform administration"), the account's name and role, and the account actions. Each layout gives it to
 * `AreaFrame`; the header, the account menu and the phone drawer read it, whatever the area.
 */
export interface AreaIdentity {
  areaName: string | undefined;
  /** The organization's logo (FR-04), beside its name in the header and the drawer; none for the platform. */
  areaLogoUrl?: string | null;
  accountName: string;
  accountRole: string;
  actions: AccountAction[];
}

const AreaIdentityContext = createContext<AreaIdentity | null>(null);

export const AreaIdentityProvider = AreaIdentityContext.Provider;

export function useAreaIdentity(): AreaIdentity | null {
  return useContext(AreaIdentityContext);
}

/**
 * The tenant workspace and the customer portal: the organization and the signed-in account. Its screens also take
 * the organization's main colour (FR-04) while they are shown.
 */
export function useTenantAreaIdentity(): AreaIdentity {
  const enumLabel = useDomainEnumLabels();
  const account = useStoredAuthentication()?.account;
  const branding = useSignedInOrganizationBranding();
  useTenantBrandColors(branding?.brand_color);
  return {
    areaName: useSignedInOrganizationName(),
    areaLogoUrl: branding?.logo_url,
    accountName: account?.display_name ?? "",
    accountRole: account ? enumLabel("account_type", account.account_type) : "",
    actions: useAccountActions(),
  };
}

/** The platform administration (FR-01): the super admin. */
export function usePlatformAreaIdentity(): AreaIdentity {
  const { t } = useTranslation();
  const session = usePlatformSession();
  return {
    areaName: t("platform.areaName"),
    accountName: session?.displayName ?? "",
    accountRole: t("platform.superAdmin"),
    actions: usePlatformAccountActions(),
  };
}
