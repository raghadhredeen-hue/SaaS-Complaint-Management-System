import { CircleAlert } from "lucide-react";
import type { ReactNode } from "react";

import { IconSize } from "./iconSize";
import styles from "./Notice.module.css";

/** A refusal or failure, announced to screen readers. The icon matches the information notice; the text says it all.
 *  `action`, when given, follows the text: the way out of the refusal (a link to the right page). */
export function ErrorNotice({ message, action }: { message: string; action?: ReactNode }) {
  return (
    <p role="alert" className={styles.error}>
      <CircleAlert size={IconSize.small} aria-hidden="true" />
      <span>{message}{action && <>{" "}{action}</>}</span>
    </p>
  );
}
