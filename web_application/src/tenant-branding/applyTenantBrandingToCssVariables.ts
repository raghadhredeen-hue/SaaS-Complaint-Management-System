import { useEffect } from "react";

/**
 * The organization's main colour on its screens (FR-04): it sets the `--brand-*` variables that `design_tokens.css`
 * reads for `--primary`, `--primary-hover`, `--primary-foreground`, `--link` and `--ring`, in both themes. Without
 * a colour (or outside the organization's screens: the platform administration) the variables are removed, and the
 * platform's colours come back.
 *
 * - Light theme: the colour itself (Core Service accepted it only if white text is readable on it), a darker hover.
 * - Dark theme: a lighter shade of it, mixed with white until it reads on the dark surfaces (4.5:1), with dark text.
 */
const DARK_SURFACE = "#16191F"; // --card of the dark theme, the lightest dark surface a button or link sits on
const DARK_TEXT = "#0F1115"; // --background of the dark theme
const LIGHT_TEXT = "#FFFFFF";
const MINIMUM_CONTRAST = 4.5;

export const BRAND_VARIABLES = [
  "--brand-primary",
  "--brand-primary-hover",
  "--brand-primary-foreground",
  "--brand-primary-dark",
  "--brand-primary-dark-hover",
  "--brand-primary-dark-foreground",
] as const;

type Rgb = [number, number, number];

function rgbOf(color: string): Rgb {
  const value = Number.parseInt(color.slice(1), 16);
  return [(value >> 16) & 255, (value >> 8) & 255, value & 255];
}

function hexOf([red, green, blue]: Rgb): string {
  return `#${[red, green, blue].map((channel) => Math.round(channel).toString(16).padStart(2, "0")).join("").toUpperCase()}`;
}

function mixed(color: string, other: string, otherShare: number): string {
  const [first, second] = [rgbOf(color), rgbOf(other)];
  return hexOf(first.map((channel, index) => channel + (second[index] - channel) * otherShare) as Rgb);
}

function relativeLuminance(color: string): number {
  const [red, green, blue] = rgbOf(color).map((channel) => {
    const value = channel / 255;
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

/** WCAG 2 contrast between two `#RRGGBB` colours: 1 to 21 (the same formula as `tenant_branding.py`). */
export function contrastRatio(first: string, second: string): number {
  const [lighter, darker] = [relativeLuminance(first), relativeLuminance(second)].sort((a, b) => b - a);
  return (lighter + 0.05) / (darker + 0.05);
}

/** True when white text is readable on the colour: what Core Service accepts as a main colour. */
export function isReadableUnderWhiteText(color: string): boolean {
  return /^#[0-9A-Fa-f]{6}$/.test(color) && contrastRatio(color.toUpperCase(), "#FFFFFF") >= MINIMUM_CONTRAST;
}

export interface BrandShades {
  primary: string;
  hover: string;
  foreground: string;
}

/** The shades each theme uses for one main colour. */
export function brandShadesOf(brandColor: string): { light: BrandShades; dark: BrandShades } {
  const color = brandColor.toUpperCase();
  let share = 0;
  while (share < 1 && contrastRatio(mixed(color, "#FFFFFF", share), DARK_SURFACE) < MINIMUM_CONTRAST) share += 0.05;
  const darkPrimary = mixed(color, "#FFFFFF", Math.min(share, 1));
  return {
    light: { primary: color, hover: mixed(color, "#000000", 0.25), foreground: LIGHT_TEXT },
    dark: { primary: darkPrimary, hover: mixed(darkPrimary, "#FFFFFF", 0.2), foreground: DARK_TEXT },
  };
}

export function applyTenantBrandingToCssVariables(brandColor: string | null | undefined, root: HTMLElement = document.documentElement) {
  if (!brandColor) {
    for (const variable of BRAND_VARIABLES) root.style.removeProperty(variable);
    return;
  }
  const { light, dark } = brandShadesOf(brandColor);
  const values: Record<(typeof BRAND_VARIABLES)[number], string> = {
    "--brand-primary": light.primary,
    "--brand-primary-hover": light.hover,
    "--brand-primary-foreground": light.foreground,
    "--brand-primary-dark": dark.primary,
    "--brand-primary-dark-hover": dark.hover,
    "--brand-primary-dark-foreground": dark.foreground,
  };
  for (const [variable, value] of Object.entries(values)) root.style.setProperty(variable, value);
}

/** The organization's colour while a screen of it is shown; the platform's again when it goes. */
export function useTenantBrandColors(brandColor: string | null | undefined) {
  useEffect(() => {
    applyTenantBrandingToCssVariables(brandColor);
    return () => applyTenantBrandingToCssVariables(null);
  }, [brandColor]);
}
