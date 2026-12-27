/**
 * The organization's logo rules (FR-04), for the logo chosen when an organization is created or registers (FR-01).
 *
 * Sprint 1 (account management): the logo rules only. Changing the colour and the logo of an existing organization
 * (`useSetTenantBrandColor`, `useReplaceTenantLogo`, `useRemoveTenantLogo`) returns with the branding page (FR-04,
 * Sprint 2).
 */

/** The same rules as Core Service (`tenant_branding.py`), checked before sending; the server checks again. */
export const TENANT_LOGO_RULES = {
  maximumSizeInBytes: 1024 * 1024,
  extensions: [".png", ".jpg", ".jpeg", ".webp"],
  accept: "image/png,image/jpeg,image/webp",
} as const;

export function tenantLogoFileProblem(file: File): "type" | "size" | null {
  const name = file.name.toLowerCase();
  if (file.size === 0 || !TENANT_LOGO_RULES.extensions.some((extension) => name.endsWith(extension))) return "type";
  if (file.size > TENANT_LOGO_RULES.maximumSizeInBytes) return "size";
  return null;
}

export async function tenantLogoAsInitialData(file: File): Promise<{ fileName: string; contentBase64: string }> {
  const bytes = await file.arrayBuffer();
  let binary = "";
  for (const byte of new Uint8Array(bytes)) binary += String.fromCharCode(byte);
  return { fileName: file.name, contentBase64: btoa(binary) };
}
