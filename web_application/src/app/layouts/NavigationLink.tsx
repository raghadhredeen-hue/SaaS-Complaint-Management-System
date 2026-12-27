import type { LucideIcon } from "lucide-react";
import { NavLink } from "react-router-dom";

import { IconSize } from "../../design-system/iconSize";
import styles from "./Layouts.module.css";

interface NavigationLinkProps {
  to: string;
  icon: LucideIcon;
  label: string;
  /** Matches only this exact path (not the paths below it). */
  end?: boolean;
}

/**
 * One link of the navigation: icon and text; the current page is marked with the accent color.
 * When the navigation is folded, the text is hidden but still read by screen readers, and `data-label` shows it as a tooltip.
 */
export function NavigationLink({ to, icon: Icon, label, end }: NavigationLinkProps) {
  return (
    <NavLink to={to} end={end} className={styles.navigationLink} data-label={label}>
      <Icon size={IconSize.medium} aria-hidden="true" />
      <span className={styles.navigationLabel}>{label}</span>
    </NavLink>
  );
}
