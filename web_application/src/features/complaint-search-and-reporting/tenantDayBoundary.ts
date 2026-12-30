/**
 * Days in the organization's time zone.
 *
 * Sprint 5 (complaint handling): today, the first day a due date may take (FR-34). The midnight of a day, which the
 * date filters of the list use, returns with the search and filters (Sprint 6).
 */

/** Today as "YYYY-MM-DD" in the organization's time zone (the device's until it is known): the first day a due date may take. */
export function tenantToday(timeZone: string | undefined, now: Date = new Date()): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone, year: "numeric", month: "2-digit", day: "2-digit" }).format(now);
}
