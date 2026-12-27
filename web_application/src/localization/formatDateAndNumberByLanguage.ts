/**
 * Dates and numbers in the interface language (FR-28): Arabic digits and order in Arabic.
 * `timeZone`: the organization's (step 7b) in its own pages; left out, the device's (the platform pages).
 * Pages of an organization use `useDateFormatting()`, which passes it.
 */
export function formatDateTimeByLanguage(isoDateTime: string, language: string, timeZone?: string): string {
  return new Intl.DateTimeFormat(language.startsWith("ar") ? "ar" : "en", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone,
  }).format(new Date(isoDateTime));
}

/** A whole number in the interface language's number format (the same digits as the dates). */
export function formatNumberByLanguage(value: number, language: string): string {
  return new Intl.NumberFormat(language.startsWith("ar") ? "ar" : "en").format(value);
}

/** A day without its time (the cards of the complaints list on phones). */
export function formatDateByLanguage(isoDateTime: string, language: string, timeZone?: string): string {
  return new Intl.DateTimeFormat(language.startsWith("ar") ? "ar" : "en", { dateStyle: "medium", timeZone }).format(
    new Date(isoDateTime),
  );
}

/** A file size in kilobytes or megabytes, in the interface language's digits (FR-30 attachments). */
export function formatFileSizeByLanguage(sizeInBytes: number, language: string): string {
  const locale = language.startsWith("ar") ? "ar" : "en";
  const isMegabytes = sizeInBytes >= 1024 * 1024;
  return new Intl.NumberFormat(locale, {
    style: "unit",
    unit: isMegabytes ? "megabyte" : "kilobyte",
    unitDisplay: "short",
    maximumFractionDigits: isMegabytes ? 1 : 0,
  }).format(isMegabytes ? sizeInBytes / (1024 * 1024) : Math.max(1, Math.round(sizeInBytes / 1024)));
}

/**
 * A length of time in the interface language (the average resolution time of the reports, FR-24): minutes under
 * an hour, hours under two days, days after that; one decimal at most.
 */
export function formatDurationByLanguage(seconds: number, language: string): string {
  const [unit, value] =
    seconds < 3600 ? (["minute", Math.max(1, Math.round(seconds / 60))] as const)
    : seconds < 2 * 86400 ? (["hour", seconds / 3600] as const)
    : (["day", seconds / 86400] as const);
  return new Intl.NumberFormat(language.startsWith("ar") ? "ar" : "en", {
    style: "unit",
    unit,
    unitDisplay: "long",
    maximumFractionDigits: 1,
  }).format(value);
}

/** An average with one decimal at most (a rating out of 5, FR-24). */
export function formatAverageByLanguage(value: number, language: string): string {
  return new Intl.NumberFormat(language.startsWith("ar") ? "ar" : "en", { maximumFractionDigits: 1 }).format(value);
}
