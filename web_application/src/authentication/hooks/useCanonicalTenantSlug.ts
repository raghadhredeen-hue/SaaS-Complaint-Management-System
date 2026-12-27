import { useLocation } from "react-router-dom";

/**
 * The organization in a login address is read in lower case and without a trailing slash: `/login/North-Telecom/`
 * leads to `/login/north-telecom`. `redirect` is the canonical path when the address is not it.
 */
export function useCanonicalTenantSlug(slugInAddress: string): { tenantSlug: string; redirect: string | null } {
  const { pathname } = useLocation();
  const tenantSlug = slugInAddress.trim().toLowerCase();
  const canonicalPath = pathname.replace(/\/+$/, "").replace(`/login/${slugInAddress}`, `/login/${tenantSlug}`);
  return { tenantSlug, redirect: canonicalPath !== pathname ? canonicalPath : null };
}
