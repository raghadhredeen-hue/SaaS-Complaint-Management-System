import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import styles from "./Button.module.css";
import { IconSize } from "./iconSize";

interface ButtonLinkProps {
  to: string;
  variant: "primary" | "secondary";
  icon?: LucideIcon;
  children: ReactNode;
}

/** A link to another screen that looks like a button (for example "New complaint"). */
export function ButtonLink({ to, variant, icon: Icon, children }: ButtonLinkProps) {
  return (
    <Link to={to} className={`${styles.button} ${styles[variant]} ${styles.link}`}>
      {Icon && <Icon size={IconSize.small} aria-hidden="true" />}
      {children}
    </Link>
  );
}
