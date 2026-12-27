/**
 * The tenant from the address: `north-telecom.example.com` → `north-telecom` (ADR-002).
 * On localhost or an IP there is no subdomain; the login form then asks for it,
 * starting from VITE_DEFAULT_TENANT_SLUG.
 */
export function tenantSlugFromAddress(hostname: string = window.location.hostname): string | null {
  const labels = hostname.split(".");
  const isIpAddress = /^\d+(\.\d+){3}$/.test(hostname);
  if (isIpAddress || labels.length < 3) return null;
  return labels[0].toLowerCase();
}
