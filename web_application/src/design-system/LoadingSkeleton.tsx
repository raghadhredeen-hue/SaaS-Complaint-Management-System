import { useTranslation } from "react-i18next";

import styles from "./LoadingSkeleton.module.css";

interface LoadingSkeletonProps {
  /** table: a list card with rows. form: labels and fields. lines: a few lines of text (a timeline). */
  shape: "table" | "form" | "lines";
  rows?: number;
}

const LINE_WIDTHS = ["70%", "52%", "84%", "61%", "76%", "58%"];

/**
 * The one loading state: grey shapes where the content will appear, so the page keeps its layout.
 * The text is for screen readers; the shimmer stops when motion is reduced.
 */
export function LoadingSkeleton({ shape, rows = 5 }: LoadingSkeletonProps) {
  const { t } = useTranslation();
  const indexes = Array.from({ length: rows }, (_, index) => index);
  return (
    <div role="status" className={styles[shape]}>
      <span className="visually-hidden">{t("layout.loading")}</span>
      {shape === "table" && (
        <>
          <div className={styles.tableHeader} aria-hidden="true">
            {[0, 1, 2, 3].map((column) => <span key={column} className={styles.bar} style={{ width: "4.5rem" }} />)}
          </div>
          {indexes.map((row) => (
            <div key={row} className={styles.tableRow} aria-hidden="true">
              <span className={styles.bar} style={{ width: "4.5rem" }} />
              <span className={styles.bar} style={{ width: LINE_WIDTHS[row % LINE_WIDTHS.length] }} />
              <span className={styles.pill} />
              <span className={styles.bar} style={{ width: "7rem" }} />
            </div>
          ))}
        </>
      )}
      {shape === "form" &&
        indexes.map((row) => (
          <div key={row} className={styles.formField} aria-hidden="true">
            <span className={styles.bar} style={{ width: "8rem" }} />
            <span className={styles.field} />
          </div>
        ))}
      {shape === "lines" &&
        indexes.map((row) => (
          <span key={row} className={styles.bar} style={{ width: LINE_WIDTHS[row % LINE_WIDTHS.length] }} aria-hidden="true" />
        ))}
    </div>
  );
}
