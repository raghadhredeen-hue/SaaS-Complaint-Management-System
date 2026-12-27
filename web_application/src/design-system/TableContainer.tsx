import type { ReactNode } from "react";

import styles from "./DataTable.module.css";

/** The card around every table: border, rounded corners, and horizontal scrolling on narrow screens. */
export function TableContainer({ children }: { children: ReactNode }) {
  return <div className={styles.container}>{children}</div>;
}
