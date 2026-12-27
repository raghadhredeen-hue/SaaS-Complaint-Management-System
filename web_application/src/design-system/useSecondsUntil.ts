import { useEffect, useState } from "react";

function secondsUntil(moment: string | undefined): number {
  return moment ? Math.max(0, Math.ceil((Date.parse(moment) - Date.now()) / 1000)) : 0;
}

/** Whole seconds left until the given moment (0 once it has passed), updated every second. */
export function useSecondsUntil(moment: string | undefined): number {
  const [seconds, setSeconds] = useState(() => secondsUntil(moment));
  useEffect(() => {
    setSeconds(secondsUntil(moment));
    if (!moment) return undefined;
    const timer = window.setInterval(() => setSeconds(secondsUntil(moment)), 1000);
    return () => window.clearInterval(timer);
  }, [moment]);
  return seconds;
}

/** 95 -> "1:35". */
export function minutesAndSeconds(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60);
  return `${minutes}:${String(totalSeconds % 60).padStart(2, "0")}`;
}
