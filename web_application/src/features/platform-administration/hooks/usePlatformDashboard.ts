import { useQuery } from "@tanstack/react-query";

import { PlatformDashboardService } from "../../../api-client/generated";

/**
 * Data only (SRP): the platform dashboard (FR-03): registered and active organizations, and the active ones'
 * complaints. Read again each time the page opens (`staleTime: 0`, not the app's 30 seconds): customers add
 * complaints in other browsers, so nothing here could tell the cache it is out of date.
 */
export function usePlatformDashboard() {
  return useQuery({ queryKey: ["platform-dashboard"], queryFn: () => PlatformDashboardService.getPlatformDashboard(), staleTime: 0 });
}
