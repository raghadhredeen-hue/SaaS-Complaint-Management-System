import { Info } from "lucide-react";

import { IconSize } from "./iconSize";
import styles from "./Notice.module.css";

/** Something to know before acting (for example what saving a new password does). Not an error. */
export function InfoNotice({ message }: { message: string }) {
  return (
    <p className={styles.info}>
      <Info size={IconSize.small} aria-hidden="true" />
      <span>{message}</span>
    </p>
  );
}
