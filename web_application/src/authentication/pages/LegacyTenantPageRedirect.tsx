import { Navigate, useLocation, useSearchParams } from "react-router-dom";

import { tenantSlugFromAddress } from "../tenantSlugFromAddress";

/**
 * The addresses before the organization's login pages had their own links: `/register` and `/password-reset` lead
 * to `/login/{tenant}/register` and `/login/{tenant}/password-reset` when the organization is known (its subdomain,
 * `?tenant=`, or the page that linked here), else to `/login`, which asks for it.
 */
export function LegacyTenantPageRedirect({ page }: { page: "register" | "password-reset" }) {
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const tenantSlug = tenantSlugFromAddress()
    ?? searchParams.get("tenant")
    ?? (location.state as { tenantSlug?: string } | null)?.tenantSlug;
  return <Navigate to={tenantSlug ? `/login/${tenantSlug.trim().toLowerCase()}/${page}` : "/login"} replace />;
}
