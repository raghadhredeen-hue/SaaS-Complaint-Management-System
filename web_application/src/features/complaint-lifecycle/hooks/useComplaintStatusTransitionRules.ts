import { useQuery } from "@tanstack/react-query";

import { ComplaintStatusTransitionsService, type ComplaintStatus } from "../../../api-client/generated";

/**
 * The allowed transitions, read from `GET /complaint-status-transition-rules` (ADR-015).
 * The frontend never keeps its own copy of the matrix.
 */
export function useComplaintStatusTransitionRules() {
  const rules = useQuery({
    queryKey: ["complaint-status-transition-rules"],
    queryFn: () => ComplaintStatusTransitionsService.listComplaintStatusTransitionRules(),
    staleTime: Infinity, // the matrix changes only with a deployment
  });

  const transitionsFrom = (currentStatus: ComplaintStatus) =>
    (rules.data ?? []).filter((rule) => rule.previous_status === currentStatus);

  const ruleFor = (currentStatus: ComplaintStatus, newStatus: ComplaintStatus) =>
    rules.data?.find((rule) => rule.previous_status === currentStatus && rule.new_status === newStatus);

  return { ...rules, transitionsFrom, ruleFor };
}
