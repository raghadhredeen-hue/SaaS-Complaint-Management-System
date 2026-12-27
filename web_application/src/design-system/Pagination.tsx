import { ChevronLeft, ChevronRight } from "lucide-react";
import { useTranslation } from "react-i18next";

import { formatNumberByLanguage } from "../localization/formatDateAndNumberByLanguage";
import { IconSize } from "./iconSize";
import styles from "./Pagination.module.css";

interface PaginationProps {
  pageNumber: number;
  pageSize: number;
  totalCount: number;
  onPageChange: (pageNumber: number) => void;
  /** Phones: previous, "page 1 of 3", next. Wide screens: the range shown and the page numbers. */
  compact?: boolean;
}

/** Page numbers around the current one, the first and the last; `null` marks a gap. */
function visiblePages(current: number, last: number): Array<number | null> {
  const wanted = new Set([1, last, current - 1, current, current + 1].filter((page) => page >= 1 && page <= last));
  const pages = [...wanted].sort((a, b) => a - b);
  return pages.flatMap((page, index) => (index > 0 && page - pages[index - 1] > 1 ? [null, page] : [page]));
}

/** The one page navigation of the app, under a list card. Hidden when everything fits on one page. */
export function Pagination({ pageNumber, pageSize, totalCount, onPageChange, compact = false }: PaginationProps) {
  const { t, i18n } = useTranslation();
  const lastPage = Math.max(1, Math.ceil(totalCount / pageSize));
  if (lastPage === 1) return null;
  const number = (value: number) => formatNumberByLanguage(value, i18n.language);
  const first = (pageNumber - 1) * pageSize + 1;
  const last = Math.min(pageNumber * pageSize, totalCount);
  // In Arabic (RTL) "previous" points right, in English left: the icons follow the reading direction.
  const rightToLeft = i18n.dir() === "rtl";
  const PreviousIcon = rightToLeft ? ChevronRight : ChevronLeft;
  const NextIcon = rightToLeft ? ChevronLeft : ChevronRight;

  return (
    <nav className={styles.pagination} aria-label={t("pagination.label")}>
      {!compact && (
        <span className={styles.range}>{t("pagination.range", { first: number(first), last: number(last), total: number(totalCount) })}</span>
      )}
      <button
        type="button"
        className={styles.pageButton}
        disabled={pageNumber <= 1}
        aria-label={t("pagination.previous")}
        title={t("pagination.previous")}
        onClick={() => onPageChange(pageNumber - 1)}
      >
        <PreviousIcon size={IconSize.small} aria-hidden="true" />
      </button>
      {compact ? (
        <span className={styles.position}>{t("pagination.position", { page: number(pageNumber), pages: number(lastPage) })}</span>
      ) : (
        visiblePages(pageNumber, lastPage).map((page, index) =>
          page === null ? (
            <span key={`gap-${index}`} className={styles.gap} aria-hidden="true">…</span>
          ) : (
            <button
              key={page}
              type="button"
              className={styles.pageButton}
              aria-current={page === pageNumber ? "page" : undefined}
              aria-label={t("pagination.page", { page: number(page) })}
              onClick={() => onPageChange(page)}
            >
              {number(page)}
            </button>
          ),
        )
      )}
      <button
        type="button"
        className={styles.pageButton}
        disabled={pageNumber >= lastPage}
        aria-label={t("pagination.next")}
        title={t("pagination.next")}
        onClick={() => onPageChange(pageNumber + 1)}
      >
        <NextIcon size={IconSize.small} aria-hidden="true" />
      </button>
    </nav>
  );
}
