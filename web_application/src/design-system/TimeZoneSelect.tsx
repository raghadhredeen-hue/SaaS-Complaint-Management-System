import { useMemo } from "react";

import { SelectInput } from "./SelectInput";

/** The organization's time zone before one is chosen (step 7b). */
export const DEFAULT_TIME_ZONE = "Asia/Damascus";

/** "+03:00" for a zone now; "+00:00" when the browser cannot say. */
function currentOffsetOf(timeZone: string): string {
  try {
    const name = new Intl.DateTimeFormat("en", { timeZone, timeZoneName: "longOffset" })
      .formatToParts(new Date())
      .find((part) => part.type === "timeZoneName")?.value;
    return name === "GMT" || !name ? "+00:00" : name.replace("GMT", "");
  } catch {
    return "+00:00";
  }
}

function knownTimeZones(): string[] {
  const supported = (Intl as unknown as { supportedValuesOf?: (key: string) => string[] }).supportedValuesOf?.("timeZone");
  const zones = supported?.length ? [...supported] : [DEFAULT_TIME_ZONE, "UTC"];
  return zones.includes(DEFAULT_TIME_ZONE) ? zones : [DEFAULT_TIME_ZONE, ...zones];
}

interface TimeZoneSelectProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  hint?: string;
}

/**
 * Every IANA time zone the browser knows, each with its offset now: "Asia/Damascus (UTC+03:00)".
 * The server checks the name again (`tenant_time_zone_unknown`). Used where an organization is created,
 * registers itself, or edits its profile.
 */
export function TimeZoneSelect({ label, value, onChange, hint }: TimeZoneSelectProps) {
  const options = useMemo(
    () => knownTimeZones().map((zone) => ({ value: zone, label: `${zone} (UTC${currentOffsetOf(zone)})` })),
    [],
  );
  const withCurrent = options.some((option) => option.value === value) ? options : [{ value, label: value }, ...options];
  return <SelectInput label={label} value={value} onChange={onChange} options={withCurrent} hint={hint} />;
}
