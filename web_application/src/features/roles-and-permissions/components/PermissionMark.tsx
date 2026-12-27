import { Check, Minus } from "lucide-react";
import { useTranslation } from "react-i18next";

import { IconSize } from "../../../design-system/iconSize";
import styles from "./PermissionMark.module.css";

/** Whether a role holds a permission: a check or a dash, with "yes" / "no" for screen readers. */
export function PermissionMark({ isHeld }: { isHeld: boolean }) {
  const { t } = useTranslation();
  const Icon = isHeld ? Check : Minus;
  return (
    <span className={isHeld ? styles.held : styles.notHeld} role="img" aria-label={isHeld ? t("roles.yes") : t("roles.no")}>
      <Icon size={IconSize.medium} aria-hidden="true" />
    </span>
  );
}
