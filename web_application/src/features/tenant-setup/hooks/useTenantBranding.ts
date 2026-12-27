import { useMutation, useQueryClient } from "@tanstack/react-query";

import { TenantBrandingService, type TenantBrandingResponse } from "../../../api-client/generated";
import { publicTenantBrandingKey } from "../../../tenant-branding/usePublicTenantBranding";

/**
 * Data only (SRP): the organization's look (FR-04), changed by the tenant admin. What it is now is read from the
 * public branding (`usePublicTenantBranding`), which every screen of the organization already loads; after each
 * change that is read again, so the new colour and logo show at once everywhere.
 */
function useRefreshBranding() {
  const queryClient = useQueryClient();
  return () => void queryClient.invalidateQueries({ queryKey: publicTenantBrandingKey });
}

export function useSetTenantBrandColor() {
  const refreshBranding = useRefreshBranding();
  return useMutation({
    mutationFn: (brandColor: string | null): Promise<TenantBrandingResponse> =>
      TenantBrandingService.setTenantBrandColor({ requestBody: { brand_color: brandColor } }),
    onSuccess: refreshBranding,
  });
}

export function useReplaceTenantLogo() {
  const refreshBranding = useRefreshBranding();
  return useMutation({
    // The generated body types a binary field as a string; the generated request sends a File as the file itself.
    mutationFn: (file: File) => TenantBrandingService.replaceTenantLogo({ formData: { file: file as unknown as string } }),
    onSuccess: refreshBranding,
  });
}

export function useRemoveTenantLogo() {
  const refreshBranding = useRefreshBranding();
  return useMutation({ mutationFn: () => TenantBrandingService.removeTenantLogo(), onSuccess: refreshBranding });
}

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
