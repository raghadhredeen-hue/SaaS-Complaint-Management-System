import type { LucideIcon } from "lucide-react";
import type { ButtonHTMLAttributes } from "react";

import styles from "./Button.module.css";
import { IconSize } from "./iconSize";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  /** primary: the main action of a screen or dialog. secondary: the others. ghost: on the dark header.
   *  destructive: an action that removes something. */
  variant: "primary" | "secondary" | "ghost" | "destructive";
  /** An icon shown before the text. */
  icon?: LucideIcon;
}

export function Button({ variant, icon: Icon, type = "button", className, children, ...props }: ButtonProps) {
  return (
    <button type={type} className={[styles.button, styles[variant], className].filter(Boolean).join(" ")} {...props}>
      {Icon && <Icon size={IconSize.small} aria-hidden="true" />}
      {children}
    </button>
  );
}
