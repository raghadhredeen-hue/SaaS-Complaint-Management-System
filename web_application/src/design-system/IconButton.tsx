import type { LucideIcon } from "lucide-react";
import type { ButtonHTMLAttributes } from "react";

import styles from "./Button.module.css";
import { IconSize } from "./iconSize";

interface IconButtonProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children" | "aria-label"> {
  icon: LucideIcon;
  /** Required: the only text of the button, read by screen readers and shown as a tooltip. */
  label: string;
  variant?: "secondary" | "ghost" | "destructive";
}

/** An icon-only action (a row action in a table, a header switch): 32×32, 48×48 on touch screens. */
export function IconButton({ icon: Icon, label, variant = "ghost", type = "button", className, ...props }: IconButtonProps) {
  return (
    <button
      type={type}
      aria-label={label}
      title={label}
      className={[styles.button, styles.iconOnly, styles[variant], className].filter(Boolean).join(" ")}
      {...props}
    >
      <Icon size={IconSize.small} aria-hidden="true" />
    </button>
  );
}
