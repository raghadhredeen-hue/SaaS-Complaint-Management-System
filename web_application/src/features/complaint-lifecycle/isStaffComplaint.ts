import type { ComplaintForCustomerResponse, ComplaintForStaffResponse } from "../../api-client/generated";

/** The server sends the staff shape only to staff; the customer shape has no classification fields. */
export function isStaffComplaint(
  complaint: ComplaintForStaffResponse | ComplaintForCustomerResponse,
): complaint is ComplaintForStaffResponse {
  return "department_routing_state" in complaint;
}
